"""One authorized deterministic eight-source layer replay; zero sampling."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa: E402,F401
import numpy as np
from benchmark_chronos_methodological import load,save,digest
from chronos_layer_geometry import BlockCapture,parity
from results_io import publish_directory


def main(args):
    begin=time.perf_counter();root=Path(args.root).resolve();plan=load(root/'sprint_plan.json')
    freeze=load(root/'pre_model_freeze.json')
    for rel,value in freeze['sources_sha256'].items():assert digest(ROOT/rel)==value,rel
    assert digest(root/'sprint_plan.json')==freeze['plan_sha256']
    pre=root/'preflight';complete=load(pre/'complete.json');assert complete['status']=='complete'
    for name,value in complete['files_sha256'].items():assert digest(pre/name)==value,name
    cache=load(pre/'model_cache.json')
    for name,item in cache['files'].items():assert digest(Path(cache['snapshot'])/name)==item['sha256']
    config=load(Path(cache['snapshot'])/'config.json')
    import torch
    from chronos_io import load_chronos_t5_raw
    from chronos_exploratory import CachedDecoder,fork_cache,policy_probabilities
    from chronos_decoding import _mask_to_chronos_value_tokens
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    torch.manual_seed(2026120408)
    started=time.perf_counter()
    model,tokenizer,mc=load_chronos_t5_raw(plan['model'],device='cpu',dtype='float32',
          revision=plan['revision'],local_files_only=True,attn_implementation='eager')
    model.eval();loading=time.perf_counter()-started
    assert len(model.decoder.block)==4 and config['d_model']==384
    out=root/'capture';out.mkdir(exist_ok=False)
    queries=load(pre/'queries.json');sources=load(pre/'sources.json');receipts=[]
    prior=ROOT/'result/methodological_sprint_20261203/whitebox_v1'
    oldmarker=load(prior/'complete.json')
    assert digest(prior/'local_states_and_logits.npz')==oldmarker['files_sha256']['local_states_and_logits.npz']
    old=np.load(prior/'local_states_and_logits.npz')
    packet=np.load(pre/'contexts.npz')
    with torch.inference_mode():
        for w in sources:
            wid=w['window_id'];pending=out/(wid+'.pending');pending.mkdir()
            c=packet[wid+'_context'];context=torch.from_numpy(c)[None]
            observed_encoder_calls=[0]
            def encoder_observer(module,inputs,output):observed_encoder_calls[0]+=1
            encoder_handle=model.get_encoder().register_forward_hook(encoder_observer)
            started=time.perf_counter();ids,mask,scale=tokenizer.context_input_transform(context)
            engine=CachedDecoder(model,mc,ids,mask);setup=time.perf_counter()-started
            tensors={'context':c,'encoder_input_ids':ids.numpy(),'encoder_attention_mask':mask.numpy(),
                     'saved_greedy_tokens':packet[wid+'_greedy']}
            checks=[];timings=[];prefix_records=[];calls=0
            for f in [q for q in queries if q['window_id']==wid]:
                b=f['b'];prefix=list(map(int,f['prefix']));started=time.perf_counter()
                parent=engine.prefix_state(prefix)
                prefix_seconds=time.perf_counter()-started
                actual=policy_probabilities(parent.logits,mc).cpu().numpy()[0]
                expected=np.zeros(mc.n_tokens)
                for token,p in f['probabilities'].items():expected[int(token)]=p
                np.testing.assert_array_equal(actual>0,expected>0)
                checks.append(parity(actual,expected,f'b{b}: root q50'))
                assert int(_mask_to_chronos_value_tokens(parent.logits,mc).argmax(-1))==f['greedy']
                psel=torch.softmax(_mask_to_chronos_value_tokens(parent.logits,mc),dim=-1).cpu().numpy()[0]
                checks.append(parity(psel[f['selected_tokens']],[f['p_sel_selected'][str(t)] for t in f['selected_tokens']],f'b{b}: p_sel'))
                tensors[f'b{b}_root_logits']=parent.logits[0].cpu().numpy().copy()
                for token in f['selected_tokens']:
                    key=f'b{b}_t{token}';decoder_ids=torch.tensor([[engine.start_id,*prefix,int(token)]])
                    started=time.perf_counter()
                    with BlockCapture(model.decoder.block) as capture:
                        full=model(encoder_outputs=engine.encoder,attention_mask=engine.attention_mask,
                            decoder_input_ids=decoder_ids,use_cache=False,output_hidden_states=True,return_dict=True)
                    blocks=capture.array(b+2,384)
                    hidden=full.decoder_hidden_states
                    assert len(hidden)==5 and hidden[-1].shape==(1,b+2,384)
                    for l in range(3):np.testing.assert_array_equal(blocks[l],hidden[l+1][0].cpu().numpy())
                    final=hidden[-1][0].cpu().numpy().copy();embedding=hidden[0][0].cpu().numpy().copy()
                    np.testing.assert_array_equal(final,model.decoder.final_layer_norm(torch.from_numpy(blocks[-1])) .cpu().numpy())
                    logits=full.logits[0,-1].cpu().numpy().copy()
                    capture_seconds=time.perf_counter()-started
                    started=time.perf_counter()
                    plain=model(encoder_outputs=engine.encoder,attention_mask=engine.attention_mask,
                        decoder_input_ids=decoder_ids,use_cache=False,output_hidden_states=False,return_dict=True)
                    checks.append(parity(logits,plain.logits[0,-1].cpu().numpy(),key+': capture on/off'))
                    with BlockCapture(model.decoder.block) as cached_capture:
                        cached=model(encoder_outputs=engine.encoder,attention_mask=engine.attention_mask,
                            decoder_input_ids=torch.tensor([[int(token)]]),past_key_values=fork_cache(parent.cache),
                            use_cache=True,output_hidden_states=True,return_dict=True)
                    cached_blocks=cached_capture.array(1,384)
                    checks.append(parity(blocks[:,-1],cached_blocks[:,0],key+': cached/full all blocks'))
                    checks.append(parity(final[-1],cached.decoder_hidden_states[-1][0,-1].cpu().numpy(),key+': cached/full final'))
                    checks.append(parity(logits,cached.logits[0,-1].cpu().numpy(),key+': cached/full logits'))
                    q1=policy_probabilities(full.logits[:,-1],mc).cpu().numpy()
                    q2=policy_probabilities(cached.logits[:,-1],mc).cpu().numpy()
                    np.testing.assert_array_equal(q1>0,q2>0);checks.append(parity(q1,q2,key+': post-token q50'))
                    oldkey=f'{wid}_b{b}_t{token}'
                    checks.append(parity(final[-1],old[oldkey+'_hidden'],key+': old final hidden'))
                    checks.append(parity(logits,old[oldkey+'_logits'],key+': old logits'))
                    parity_seconds=time.perf_counter()-started
                    tensors[key+'_blocks']=blocks;tensors[key+'_embedding']=embedding
                    tensors[key+'_final']=final;tensors[key+'_logits']=logits
                    tensors[key+'_decoder_ids']=decoder_ids.numpy()[0]
                    prefix_records.append(dict(b=b,token=token,decoder_input_ids=decoder_ids.numpy()[0].tolist(),
                        original_prefix=prefix,measured_position='after forced token, predicts b+1'))
                    timings.append(dict(b=b,token=token,capture_seconds=capture_seconds,parity_seconds=parity_seconds,
                        shared_prefix_seconds=prefix_seconds if token==f['selected_tokens'][0] else 0.))
                    calls+=3
            assert calls==45 and engine.encoder_calls==observed_encoder_calls[0]==1
            encoder_handle.remove()
            np.savez_compressed(pending/'hidden_states.npz',**tensors)
            save(pending/'checks.json',checks);save(pending/'prefixes.json',prefix_records)
            receipt=dict(**w,loading_seconds=loading,encoder_and_tokenization_seconds=setup,
                encoder_calls=engine.encoder_calls,candidate_model_calls=calls,cached_prefix_decoder_calls=engine.decoder_calls,
                query_count=len(timings),timings=timings,zero_new_sampled_paths=True,
                encoder_output_sha256=__import__('hashlib').sha256(engine.encoder.last_hidden_state.cpu().numpy().tobytes()).hexdigest(),
                largest_parity_abs_error=max(x['max_abs_error'] for x in checks),full_hidden_capture='four full-sequence block outputs, input embeddings and final normalized states; no attention/Jacobian capture')
            save(pending/'manifest.json',receipt)
            save(pending/'complete.json',dict(status='complete',files_sha256={p.name:digest(p) for p in pending.iterdir() if p.is_file()}))
            publish_directory(pending,out/wid);receipts.append(receipt)
            print('CAPTURED',w['dataset_id'],w['series_id'],'queries',len(timings),flush=True)
    packet.close();old.close()
    save(out/'manifest.json',dict(status='complete',utc=datetime.now(timezone.utc).isoformat(),
        worker_seconds=time.perf_counter()-begin,loading_seconds=loading,sources=receipts,query_count=sum(x['query_count'] for x in receipts),
        policy=plan['policy'],layers=plan['layers'],new_sampled_paths=0,model_revision=plan['revision']))
    save(out/'complete.json',dict(status='complete',files_sha256={'manifest.json':digest(out/'manifest.json')},
           window_markers={w['window_id']:digest(out/w['window_id']/'complete.json') for w in sources}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
