"""Eight-window deterministic local-state feasibility pilot; never samples.

Run only after the offline sprint has completed. Local pinned weights, CPU,
fixed validation cohort and a Windows Job Object with a five-minute hard stop.
No observed futures or independent H2 references are inputs to this pilot.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from results_io import publish_directory,save_json
from benchmark_chronos_methodological import load,save,digest,complete_snapshot
from chronos_incremental import future_events
from chronos_distances import empirical_w1_by_horizon
from chronos_methodological import hidden_state_selector
from chronos_methodological_features import grouped_records


def query_ids(start, prefix, token):
    """The last query predicts b+1, after seeing exactly prefix[:b] and token."""
    prefix=list(prefix)
    if any(int(t)!=t or t<0 for t in [start,*prefix,token]):raise ValueError('Nonnegative token IDs required')
    return [int(start),*map(int,prefix),int(token)]


def freeze_plan(run,offline,output):
    if not (offline/'complete.json').exists() or load(offline/'complete.json')['status']!='complete':
        raise ValueError('Complete offline phase required first')
    windows=load(run/'cohort.json')['windows'];selected=[]
    for dataset in sorted({w['dataset_id'] for w in windows if w['study']=='H1' and w['split']=='validation'}):
        cohort=sorted([w for w in windows if w['study']=='H1' and w['split']=='validation' and w['dataset_id']==dataset],key=lambda w:w['window_id'])[:2]
        selected.extend([{k:w[k] for k in ('window_id','dataset_id','series_id','split','context_sha256')} for w in cohort])
    if len(selected)!=8:raise ValueError('Expected two validation windows in four datasets')
    return {'version':'local-state-feasibility-2026-12-03-v1','cohort':selected,'selection':'two lexicographically first window hashes per dataset, H1 validation only',
        'run':str(run),'offline':str(offline),'offline_complete_sha256':digest(offline/'complete.json'),
        'positions':[0,4,9],'candidates':'saved explicitly selected non-greedy tokens; residual excluded',
        'policies':['probability','entropy','mass_jump','random','whitebox'],
        'whitebox_proxy':'greedy_prefix_mass * q50(token) * L2(final_decoder_state(prefix+token)-final_decoder_state(prefix+greedy))',
        'query_index':'b+1, after consuming forced token, no continuation token included',
        'evaluation':'saved block1 N20 strict-post-fork W1_full and E3; no real future labels',
        'seed':2026120302,'wall_limit_seconds':300,'new_trajectories':0,'device':'cpu','cpu_threads':1,
        'source_sha256':digest(Path(__file__)),'output':str(output),'model_cache_sha256':digest(run/'model_cache.json')}


def worker(plan_path):
    import torch
    from chronos_io import load_chronos_t5_raw
    from chronos_exploratory import CachedDecoder,policy_probabilities
    plan=load(plan_path);run=Path(plan['run']);destination=Path(plan['output'])
    if digest(__file__)!=plan['source_sha256']:raise ValueError('Probe source changed')
    if digest(run/'model_cache.json')!=plan['model_cache_sha256']:raise ValueError('Pinned cache manifest changed')
    cache=load(run/'model_cache.json')
    for name,item in cache['files'].items():
        if digest(Path(cache['snapshot'])/name)!=item['sha256']:raise ValueError('Local model bytes changed')
    if destination.exists():raise ValueError('Output exists')
    pending=Path(tempfile.mkdtemp(prefix='.pending-whitebox-',dir=destination.parent))
    started=time.perf_counter();cpu=time.process_time();torch.set_num_threads(1);torch.set_num_interop_threads(1)
    torch.manual_seed(plan['seed'])
    config=load(run/'frozen_config.json');begin=time.perf_counter()
    bundle=load_chronos_t5_raw(config['model_id'],device='cpu',dtype='float32',revision=config['model_revision'],local_files_only=True,attn_implementation='eager')
    loading=time.perf_counter()-begin;model,tokenizer,mc=bundle
    rows=[];choices=[];vectors={};sources=[]
    with torch.inference_mode():
        for w in plan['cohort']:
            wid=w['window_id'];marker,records=complete_snapshot(run/'H1'/wid)
            source=next(a for m,a in records if m['identity']['role']=='natural')
            context=source['context'];greedy=source['greedy_tokens'];numeric_greedy=source['greedy_values']
            ids,mask,scale=tokenizer.context_input_transform(torch.from_numpy(context)[None]);begin=time.perf_counter()
            engine=CachedDecoder(model,mc,ids,mask);encoder_seconds=time.perf_counter()-begin
            fork_rows=[];query_seconds=0.;parity_seconds=0.;window_rows=[]
            for f in [f for f in load(run/'H1'/wid/'forks.json') if f['b'] in plan['positions']]:
                b=f['b'];prefix=greedy[:b].tolist();states={};logits={};times={}
                for token in f['selected_tokens']:
                    # Measure the local state query separately from parity work.
                    dids=torch.tensor([query_ids(engine.start_id,prefix,token)],dtype=torch.long)
                    begin=time.perf_counter()
                    result=model(encoder_outputs=engine.encoder,attention_mask=engine.attention_mask,
                        decoder_input_ids=dids,use_cache=False,output_hidden_states=True,return_dict=True)
                    times[token]=time.perf_counter()-begin;query_seconds+=times[token]
                    states[token]=result.decoder_hidden_states[-1][0,-1].cpu().numpy().copy()
                    logits[token]=result.logits[0,-1].cpu().numpy().copy()
                    vectors[f'{wid}_b{b}_t{token}_hidden']=states[token]
                    vectors[f'{wid}_b{b}_t{token}_logits']=logits[token]
                    begin=time.perf_counter()
                    cached=engine.prefix_state(prefix+[token]).logits
                    plain=model(encoder_outputs=engine.encoder,attention_mask=engine.attention_mask,
                        decoder_input_ids=dids,use_cache=False,output_hidden_states=False,return_dict=True).logits[:,-1]
                    np.testing.assert_allclose(result.logits[:,-1].cpu(),cached.cpu(),atol=3e-5,rtol=3e-5)
                    np.testing.assert_allclose(result.logits[:,-1].cpu(),plain.cpu(),atol=3e-5,rtol=3e-5)
                    q1=policy_probabilities(result.logits[:,-1],mc);q2=policy_probabilities(cached,mc)
                    np.testing.assert_array_equal((q1>0).cpu(),(q2>0).cpu())
                    np.testing.assert_allclose(q1.cpu(),q2.cpu(),atol=3e-5,rtol=3e-5)
                    parity_seconds+=time.perf_counter()-begin
                tokens,weights,groups=grouped_records(records,f);gi=tokens.index(f['greedy'])
                ref=groups[gi][1][1]['values'];ref_events=future_events(ref,context,numeric_greedy)[:,2].mean()
                iqr=float(np.subtract(*np.percentile(context,[75,25])))
                alternatives=[t for t in f['selected_tokens'] if t!=f['greedy']]
                proxy=hidden_state_selector(states[f['greedy']],np.array([states[t] for t in alternatives]))['local_state_displacement']
                for t,d in zip(alternatives,proxy):
                    j=tokens.index(t);m,a=groups[j][1];branch=a['values'];mass=f['greedy_prefix_mass']*f['probabilities'][str(t)]
                    jump=abs(f['candidate_values'][str(t)]-f['candidate_values'][str(f['greedy'])])/iqr
                    window_rows.append({'window_id':wid,'dataset_id':w['dataset_id'],'series_id':w['series_id'],'b':b,'token':t,
                        'prefix':prefix,'q50':f['probabilities'][str(t)],'prefix_mass':f['greedy_prefix_mass'],'entropy':f['entropy_q50'],
                        'J_IQR':jump,'hidden_displacement':float(d),'gray_mass_jump':mass*jump,'whitebox_score':mass*float(d),
                        'probability_score':mass,'heldout_W1_full_IQR':float(empirical_w1_by_horizon(ref[:,b+1:],branch[:,b+1:]).mean()/iqr),
                        'heldout_E3_gap':float(abs(future_events(branch,context,numeric_greedy)[:,2].mean()-ref_events)),
                        'conditional_block1_seconds':m['metadata']['generation_seconds']+groups[gi][1][0]['metadata']['generation_seconds'],
                        'local_query_seconds':times[t],'source_reference':groups[gi][1][0]['task_id'],'source_alternative':m['task_id']})
            rng=np.random.default_rng(plan['seed']+int(wid[:8],16));random_index=int(rng.integers(len(window_rows)))
            for policy in plan['policies']:
                if policy=='random':chosen=random_index
                elif policy=='entropy':chosen=max(range(len(window_rows)),key=lambda i:(window_rows[i]['entropy'],window_rows[i]['q50'],-window_rows[i]['b'],-window_rows[i]['token']))
                else:
                    key={'whitebox':'whitebox_score','mass_jump':'gray_mass_jump','probability':'probability_score'}[policy]
                    chosen=max(range(len(window_rows)),key=lambda i:(window_rows[i][key],-window_rows[i]['b'],-window_rows[i]['token']))
                r=window_rows[chosen];overhead=encoder_seconds+query_seconds if policy=='whitebox' else 0.
                choices.append({**r,'policy':policy,'selector_incremental_seconds':overhead,
                    'composed_selected_branch_seconds':r['conditional_block1_seconds']+overhead,
                    'total_pilot_window_validation_overhead_seconds':parity_seconds,
                    'common_historical_setup_seconds':marker['setup_seconds'],'amortized_model_load_seconds':loading/len(plan['cohort'])})
            rows.extend(window_rows);sources.append({'window_id':wid,'source_snapshot_id':marker['snapshot_id'],'queries':len(window_rows)+3,
                'encoder_seconds':encoder_seconds,'all_candidate_query_seconds':query_seconds,'parity_seconds':parity_seconds})
            print('WHITEBOX',w['dataset_id'],w['series_id'],flush=True)
    pd.DataFrame([{k:v for k,v in r.items() if k!='prefix'} for r in rows]).to_csv(pending/'candidates.csv',index=False)
    pd.DataFrame([{k:v for k,v in r.items() if k!='prefix'} for r in choices]).to_csv(pending/'choices.csv',index=False)
    np.savez_compressed(pending/'local_states_and_logits.npz',**vectors)
    save(pending/'candidate_prefixes.json',rows)
    save(pending/'manifest.json',{'status':'complete','plan':plan,'new_trajectories':0,'sampling_calls':0,
        'wall_seconds':time.perf_counter()-started,'cpu_seconds':time.process_time()-cpu,'model_loading_seconds':loading,
        'sources':sources,'checks':'full-prefix and cached q50/logit parity, hidden capture on/off parity',
        'limitation':'eight previously observed validation windows; state proxy and saved block1 consequences, no reliability or calibration validation'})
    save(pending/'complete.json',{'status':'complete','files_sha256':{p.name:digest(p) for p in pending.iterdir() if p.is_file()}})
    publish_directory(pending,destination)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',default='result/incremental_campaign_20261126T132759Z')
    parser.add_argument('--offline',required=True);parser.add_argument('--output',required=True);parser.add_argument('--worker-plan')
    args=parser.parse_args()
    if args.worker_plan:return worker(Path(args.worker_plan))
    if os.name!='nt':raise RuntimeError('This bounded pilot requires the tested Windows process-tree controller')
    run=Path(args.run).resolve();offline=Path(args.offline).resolve();out=Path(args.output).resolve()
    if out.exists() or not out.is_relative_to(ROOT/'result') or out.is_relative_to(run):raise ValueError('New isolated output required')
    plan_path=out.parent/(out.name+'_plan.json');receipt=out.parent/(out.name+'_controller.json')
    if plan_path.exists() or receipt.exists():raise ValueError('Attempt already recorded; choose a fresh name')
    plan=freeze_plan(run,offline,out);save(plan_path,plan)
    from windows_job import WindowsJobProcess
    env={**os.environ,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_DATASETS_OFFLINE':'1',
         'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
    command=[sys.executable,str(Path(__file__).resolve()),'--offline',str(offline),'--output',str(out),'--worker-plan',str(plan_path)]
    start=time.perf_counter();code=None;timeout=False
    with (out.parent/(out.name+'.log')).open('x',encoding='utf-8') as log:
        job=WindowsJobProcess(command,ROOT,env,log)
        try:
            while (code:=job.poll()) is None:
                if time.perf_counter()-start>=plan['wall_limit_seconds']:
                    timeout=True;job.kill();code=job.wait();break
                time.sleep(.05)
        finally:
            elapsed=time.perf_counter()-start;save(receipt,{'status':'hard_timeout' if timeout else 'complete' if code==0 else 'failed',
                'exit_code':code,'elapsed_seconds':elapsed,'model_process_wall_upper_bound_seconds':elapsed,
                'wall_limit_seconds':plan['wall_limit_seconds'],'new_trajectories':0,'process_tree_controller':'Windows Job Object',
                'plan_sha256':digest(plan_path)});job.close()
    if timeout or code!=0:raise SystemExit('Probe failed; see retained log and controller receipt')
    print(receipt.read_text())


if __name__=='__main__':main()
