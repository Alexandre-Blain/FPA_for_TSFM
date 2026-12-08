"""Read-only fixed-path SGA policy replay; never samples or reads targets."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
import sys,time,uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
import torch
from chronos_discovery import sga_author_code
from chronos_exploratory import CachedDecoder,policy_probabilities
from chronos_io import load_chronos_t5_raw
from ensemble_store import read_object
from results_io import publish_directory,save_json


def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def utc(): return datetime.now(timezone.utc).isoformat()


def sources(run,window):
    d=run/'test_acquisition/test'/window['window_id'];marker=load(d/'complete.json')
    if marker['status']!='complete': raise ValueError('Historical checkpoint is not complete')
    if sha(d/'result.json')!=marker['result_sha256']: raise ValueError('Historical result changed')
    if sha(d/'forecast_sga.npz')!=marker['metadata_sha256']['forecast_sga.npz']:
        raise ValueError('Historical entropy changed')
    selected=[]
    for oid in marker['object_ids']:
        p=d/'ensembles'/oid/'manifest.json'
        if sha(p)!=marker['manifest_sha256'][oid]: raise ValueError('Historical manifest changed')
        if load(p)['identity'].get('label')=='common_forecast_N60': selected.append(p.parent)
    if len(selected)!=1: raise ValueError('Exactly one genuine N60 forecast object required')
    manifest,arrays=read_object(selected[0])
    context=arrays['context'].copy()
    if sha_bytes(context)!=window['context_sha256']: raise ValueError('Historical context changed')
    if arrays['tokens'].shape!=(60,32): raise ValueError('Expected fixed original N60/H32')
    with np.load(d/'forecast_sga.npz') as data: entropy=data['top20_entropy'].copy()
    if entropy.shape!=(60,32): raise ValueError('Historical entropy alignment changed')
    return arrays,entropy,load(d/'result.json'),dict(marker_sha256=sha(d/'complete.json'),
        object_id=manifest['task_id'],manifest_sha256=sha(selected[0]/'manifest.json'),
        entropy_sha256=sha(d/'forecast_sga.npz'))


def sha_bytes(a): return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def one_window(out,index,window,arrays,saved_entropy,old_result,provenance,bundle):
    started=time.perf_counter();model,tokenizer,config=bundle
    context=torch.from_numpy(arrays['context'])[None]
    ids,mask,scale=tokenizer.context_input_transform(context)
    np.testing.assert_array_equal(scale.numpy(),arrays['tokenizer_scale'])
    engine=CachedDecoder(model,config,ids,mask)
    paths=torch.from_numpy(arrays['tokens'])
    pieces={k:[] for k in ['top20_entropy','pad_top50','eos_top50','support_diff','pad_rank','eos_rank']}
    for begin in range(0,60,8):
        logits,_=engine.replay(paths[begin:begin+8])
        q=policy_probabilities(logits,config)
        threshold=torch.topk(logits,50,dim=-1).values[:,:,-1:]
        raw_support=logits>=threshold
        top=torch.topk(q,20,dim=-1).values.double().clamp(1e-12,1.)
        top=top/top.sum(-1,keepdim=True)
        pieces['top20_entropy'].append((-(top*top.log()).sum(-1)).numpy())
        pieces['pad_top50'].append(raw_support[:,:,0].numpy())
        pieces['eos_top50'].append(raw_support[:,:,1].numpy())
        pieces['support_diff'].append(torch.any(raw_support!=(q>0),dim=-1).numpy())
        pieces['pad_rank'].append((1+(logits>logits[:,:,0:1]).sum(-1)).numpy())
        pieces['eos_rank'].append((1+(logits>logits[:,:,1:2]).sum(-1)).numpy())
    replay={k:np.concatenate(v) for k,v in pieces.items()}
    delta=np.abs(replay['top20_entropy']-saved_entropy)
    close=np.isclose(replay['top20_entropy'],saved_entropy,rtol=1e-5,atol=1e-6)
    replay['saved_top20_entropy']=saved_entropy
    replay['entropy_abs_error']=delta
    # Numerical values and path order are exactly the saved paths, not regenerated.
    scores=[sga_author_code(arrays['values'][i:i+20],replay['top20_entropy'][i:i+20],
        window['seasonal_scale'])['sga_author_code'] for i in (0,20,40)]
    replay_score=float(np.mean(scores));saved_score=float(old_result['features']['sga'])
    record=dict(window_id=window['window_id'],dataset_id=window['dataset_id'],series_id=window['series_id'],index=index,
        paths=60,horizon=32,path_steps=1920,pad_in_raw_top50=int(replay['pad_top50'].sum()),
        eos_in_raw_top50=int(replay['eos_top50'].sum()),support_difference_cells=int(replay['support_diff'].sum()),
        maximum_entropy_absolute_error=float(delta.max()),mean_entropy_absolute_error=float(delta.mean()),
        entropy_outside_tolerance=int((~close).sum()),entropy_atol=1e-6,entropy_rtol=1e-5,
        saved_SGA=saved_score,replayed_SGA=replay_score,SGA_absolute_error=abs(saved_score-replay_score),
        elapsed_seconds=time.perf_counter()-started,provenance=provenance,created_utc=utc(),
        new_model_draws=0,observed_targets_read=False)
    dest=out/'windows'/f'{index:02d}'
    if dest.exists(): raise FileExistsError('Refusing to overwrite replay checkpoint')
    pending=dest.parent/(dest.name+'.pending_'+uuid.uuid4().hex[:8]);pending.mkdir(parents=True)
    with (pending/'replay.npz').open('xb') as stream: np.savez_compressed(stream,**replay)
    save_json(pending/'result.json',record)
    save_json(pending/'complete.json',dict(status='complete',files={p.name:sha(p) for p in pending.iterdir()},created_utc=utc()))
    publish_directory(pending,dest)
    rows=[]
    for t in range(32):
        rows.append(dict(window_id=window['window_id'],dataset_id=window['dataset_id'],series_id=window['series_id'],position=t,
            paths=60,pad_in_raw_top50=int(replay['pad_top50'][:,t].sum()),eos_in_raw_top50=int(replay['eos_top50'][:,t].sum()),
            support_difference_cells=int(replay['support_diff'][:,t].sum()),minimum_pad_rank=int(replay['pad_rank'][:,t].min()),
            minimum_eos_rank=int(replay['eos_rank'][:,t].min()),maximum_entropy_absolute_error=float(delta[:,t].max())))
    print('SGA_REPLAY_WINDOW_COMPLETE',index,window['dataset_id'],window['series_id'],round(record['elapsed_seconds'],3),
          'support_differences='+str(record['support_difference_cells']),flush=True)
    return record,rows


def main(args):
    started=time.perf_counter();bridge=Path(args.bridge_root).resolve();out=Path(args.out).resolve()
    if not out.is_relative_to(ROOT/'result/sga_paper_audit_20261208T103409Z/code_consult/replay_support'):
        raise ValueError('Dedicated replay output required')
    if (out/'complete.json').exists() or (out/'partial.json').exists(): raise RuntimeError('Replay output is finalized')
    if (bridge.parent/'complete.json').exists(): raise RuntimeError('Parent audit is closed')
    receipts=[load(p) for p in (bridge/'attempts').glob('model_native_fp32_full_*.json')]
    if len(receipts)!=1 or receipts[0]['status']!='complete':
        raise RuntimeError('Full native FP32 job must finish successfully before replay')
    if load(bridge/'full_collection_complete.json')['status']!='complete': raise RuntimeError('Full native bridge checkpoint incomplete')
    deadline=datetime.fromisoformat('2026-12-08T12:14:09+00:00')
    if datetime.now(timezone.utc)>=deadline: raise RuntimeError('Replay science deadline reached')
    if not 0<args.cap_seconds<=165: raise ValueError('Replay internal process ceiling is at most 165s')
    run=Path(args.source_run).resolve();cohort=load(run/'test_cohort.json')['windows']
    if len(cohort)!=64: raise ValueError('Frozen ordered test cohort64 required')
    out.mkdir(parents=True,exist_ok=True)
    plan=dict(created_utc=utc(),source_run=str(run),source_cohort_sha256=sha(run/'test_cohort.json'),
        native_full_job_receipt=receipts[0],source_sha256=sha(Path(__file__)),new_draws=0,
        model_revision='bd6a4fde8403b8469acd0abd52852b29dbe61c7b',dtype='float32',threads=4,replay_batch=8,
        windows=64,path_steps=122880,order='unchanged test_cohort order; no selection by observed support/entropy',
        cap_seconds=args.cap_seconds,global_stop_utc=deadline.isoformat(),entropy_atol=1e-6,entropy_rtol=1e-5)
    save_json(out/'plan.json',plan)
    cache=load(ROOT/'result/incremental_campaign_20261126T132759Z/model_cache.json')
    for name,item in cache['files'].items():
        if sha(Path(cache['snapshot'])/name)!=item['sha256']: raise ValueError('Pinned checkpoint changed')
    torch.set_num_threads(4);torch.set_num_interop_threads(1)
    load_start=time.perf_counter()
    bundle=load_chronos_t5_raw('amazon/chronos-t5-mini',device='cpu',dtype='float32',
        revision=plan['model_revision'],local_files_only=True,attn_implementation='eager')
    model_load_seconds=time.perf_counter()-load_start
    records=[];positions=[];costs=[]
    with torch.inference_mode():
        for i,window in enumerate(cohort):
            remaining=min(args.cap_seconds-(time.perf_counter()-started),(deadline-datetime.now(timezone.utc)).total_seconds())
            if remaining<max(2.,1.5*max(costs[-4:],default=1.)): break
            arrays,entropy,result,provenance=sources(run,window)
            record,rows=one_window(out,i,window,arrays,entropy,result,provenance,bundle)
            records.append(record);positions.extend(rows);costs.append(record['elapsed_seconds'])
            if len(records)==4:
                print('SGA_REPLAY_FIRST4_COST',json.dumps(dict(elapsed_seconds=time.perf_counter()-started,
                    model_load_seconds=model_load_seconds,per_window_seconds=costs,
                    projected_all64_seconds=model_load_seconds+64*float(np.mean(costs)))),flush=True)
    pd.DataFrame([{k:v for k,v in r.items() if k!='provenance'} for r in records]).to_csv(out/'per_window.csv',index=False)
    pd.DataFrame(positions).to_csv(out/'per_position.csv',index=False)
    summary=dict(status='complete' if len(records)==64 else 'partial',created_utc=utc(),windows=len(records),planned_windows=64,
        paths=60*len(records),path_steps=1920*len(records),new_draws=0,model_load_seconds=model_load_seconds,
        process_seconds=time.perf_counter()-started,pad_in_raw_top50=sum(r['pad_in_raw_top50'] for r in records),
        eos_in_raw_top50=sum(r['eos_in_raw_top50'] for r in records),
        support_difference_cells=sum(r['support_difference_cells'] for r in records),
        entropy_outside_tolerance=sum(r['entropy_outside_tolerance'] for r in records),
        maximum_entropy_absolute_error=max((r['maximum_entropy_absolute_error'] for r in records),default=None),
        maximum_SGA_absolute_error=max((r['SGA_absolute_error'] for r in records),default=None),
        window_order='unchanged historical test_cohort order',claim_scope='Only these saved paths and logits; no global sampler equivalence claim',
        source_sha256=sha(Path(__file__)),outputs={name:sha(out/name) for name in ['plan.json','per_window.csv','per_position.csv']})
    save_json(out/('complete.json' if len(records)==64 else 'partial.json'),summary)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-run',required=True)
    parser.add_argument('--bridge-root',required=True)
    parser.add_argument('--out',required=True)
    parser.add_argument('--cap-seconds',type=float,default=165.)
    main(parser.parse_args())
