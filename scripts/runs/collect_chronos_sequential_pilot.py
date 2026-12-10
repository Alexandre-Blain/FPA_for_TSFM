"""One local-model worker for the approved natural D0:8 pilot.

Each prefix/suffix ensemble and each completed outer pair is atomically
published. Only finalized pairs enter analysis; interrupted draws are not used.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
PROCESS_START=time.perf_counter()
REPO=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(REPO/'code/chronos_fpa'),str(REPO/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import torch
from chronos_io import load_chronos_t5_raw
from chronos_sequential_sampler import SequentialSampler,q50_details
from ensemble_store import EnsembleStore,task_id,read_object
from scientific_batch_store import atomic_json,sha256
from results_io import publish_directory
from run_chronos_sequential_pilot import stream_seed,verify

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def now():return datetime.now(timezone.utc)
def layout(n):return [(block,arm,j) for block in range(2) for arm in range(2) for j in range(n)]
def pair_identity(scope,r,stage):return {**scope,'unit':int(r),'stage':stage}

def read_pair(root,r):
    directory=Path(root)/'units'/f'unit{r:04d}'
    if not directory.exists():return None
    marker=load(directory/'complete.json')
    if marker['unit']!=r or sha256(directory/'result.json')!=marker['result_sha256']:
        raise ValueError('Finalized pair changed')
    result=load(directory/'result.json')
    for stage,item in result['ensembles'].items():
        path=Path(root)/'ensembles'/item['task_id']
        if sha256(path/'manifest.json')!=item['manifest_sha256']:raise ValueError('Finalized ensemble manifest changed')
        read_object(path)
    return result

def publish_pair(root,r,result):
    parent=Path(root)/'units';parent.mkdir(exist_ok=True)
    dest=parent/f'unit{r:04d}'
    if dest.exists():raise FileExistsError('Refusing to overwrite finalized outer pair')
    pending=Path(tempfile.mkdtemp(prefix=f'.pending-unit{r:04d}-',dir=parent))
    atomic_json(pending/'result.json',result)
    atomic_json(pending/'complete.json',dict(status='complete',unit=r,result_sha256=sha256(pending/'result.json'),utc=now().isoformat()))
    publish_directory(pending,dest)
    return read_pair(root,r)

def losses(arrays,forecast,denominator,n=4,split=8):
    values=np.asarray(arrays['values'],float)
    if values.shape!=(4*n,32) or not np.isfinite(values).all():raise ValueError('Invalid complete suffix trajectories')
    per_coordinate=abs(values-np.asarray(forecast,float))/(32*denominator)
    prefix=per_coordinate[:,:split].sum(1).reshape(2,2,n)
    suffix=per_coordinate[:,split:].sum(1).reshape(2,2,n)
    z=per_coordinate.sum(1).reshape(2,2,n)
    if not np.allclose(prefix,prefix[:1,:,:1],atol=2e-12,rtol=2e-12):raise ValueError('Prefix loss changed across conditional continuations')
    np.testing.assert_allclose(z,prefix+suffix,atol=2e-12,rtol=2e-12)
    return dict(z=z.tolist(),prefix=prefix.tolist(),suffix=suffix.tolist())

@torch.no_grad()
def replay_check(sampler,prefix_arrays,suffix_arrays,config):
    tokens=torch.as_tensor(suffix_arrays['tokens'],dtype=torch.long,device=sampler.device)
    n,h=tokens.shape
    start=torch.full((n,1),sampler.start_id,dtype=torch.long,device=sampler.device)
    from transformers.modeling_outputs import BaseModelOutput
    sampler._check();began=time.perf_counter()
    out=sampler.model(encoder_outputs=BaseModelOutput(last_hidden_state=sampler.encoder.last_hidden_state.expand(n,-1,-1)),
        attention_mask=sampler.attention_mask.expand(n,-1),decoder_input_ids=torch.cat((start,tokens[:,:-1]),1),
        use_cache=False,return_dict=True)
    sampler.model_seconds+=time.perf_counter()-began;sampler.decoder_calls+=1
    detail=q50_details(out.logits.reshape(n*h,-1),sampler.config)
    rows=torch.arange(n*h,device=sampler.device);tok=tokens.reshape(-1)
    actual={'p_sel':detail['p'][rows,tok].double().cpu().numpy().reshape(n,h),
            'q_sel':detail['q'][rows,tok].cpu().numpy().reshape(n,h),
            'q50_support_count':detail['q50_support_count'].cpu().numpy().reshape(n,h)}
    row_arm=np.asarray([arm for _,arm,_ in layout(config['inner_per_arm_block'])])
    records={}
    for key in actual:
        expected=np.concatenate([prefix_arrays[key][row_arm],suffix_arrays[key]],axis=1)
        if key=='q50_support_count':
            np.testing.assert_array_equal(actual[key],expected)
            records[key+'_exact']=True
        else:
            np.testing.assert_allclose(actual[key],expected,atol=config['parity_atol'],rtol=config['parity_rtol'])
            records[key+'_max_abs']=float(np.max(abs(actual[key]-expected)))
    return dict(status='pass',paths=n,teacher_forced_positions=n*h,new_random_draws=0,
        full_history=True,decoder_cache=False,comparisons=records,
        scope='Actual sampled paths replayed by a single full-history teacher-forced decoder call.')

def collect(root,seconds):
    verify(root);mission=load(root/'mission.json');config=mission['config'];selection=load(root/'selection.json')['selected']
    if (root/'collection_complete.json').exists():raise RuntimeError('Completed collection is immutable')
    deadline=datetime.fromisoformat(mission['inference_work_deadline_utc'])
    def guard():
        if time.perf_counter()-PROCESS_START>=seconds or now()>=deadline:
            raise InterruptedError('Authorized worker time exhausted; finalized pairs preserved')
        return True
    torch.set_num_threads(config['torch_threads'])
    with np.load(root/'inputs.npz',allow_pickle=False) as a:context=a['context'].copy();forecast=a['forecast'].copy()
    bundle=load_chronos_t5_raw(config['model_id'],revision=config['model_revision'],device='cpu',dtype=config['dtype'],
        local_files_only=True,attn_implementation=config['attention_implementation'])
    model,tokenizer,mc=bundle
    ids,mask,scale=tokenizer.context_input_transform(torch.from_numpy(context)[None])
    sampler=SequentialSampler(model,mc,tokenizer,ids,mask,scale,should_continue=guard)
    scope=dict(model_revision=config['model_revision'],window_id=selection['source']['window_id'],
        context_sha256=selection['context_sha256'],forecast_sha256=selection['forecast_sha256'],
        policy=config['policy'],protocol_sha256=sha256(root/'frozen.json'),master_seed=config['master_seed'])
    store=EnsembleStore(root/'ensembles',scope=scope)
    parity=[]
    parity.append(sampler.validate_encoder_cache([[],[]],atol=config['parity_atol'],rtol=config['parity_rtol']))
    startup=dict(utc=now().isoformat(),revision=getattr(model.config,'_commit_hash',None),
        dtype=str(next(model.parameters()).dtype),device=str(next(model.parameters()).device),
        attention_implementation=getattr(model.config,'_attn_implementation',None),
        tokenizer_scale=scale.tolist(),encoded_context_shape=list(ids.shape),model_training=model.training,
        full_logits_retained=False,activations_retained=False)
    startup_dir=root/'worker_startups';startup_dir.mkdir(exist_ok=True)
    atomic_json(startup_dir/(now().strftime('%Y%m%dT%H%M%S%fZ')+'.json'),startup)
    if not (root/'model_loaded.json').exists():atomic_json(root/'model_loaded.json',startup)
    n=config['inner_per_arm_block'];pairs=layout(n);total=config['outer_units'];collected=0
    for r in range(total):
        guard()
        previous=read_pair(root,r)
        if previous is not None:collected+=1;continue
        began=time.perf_counter();records={}
        identity=pair_identity(scope,r,'natural_prefix8')
        old=store.get(identity)
        if old is None:
            seeds=[stream_seed(config,r,'prefix',arm) for arm in range(2)]
            batch=sampler.sample([[],[]],8,seeds=seeds)
            records['prefix']=store.put(identity,batch.arrays(),batch.metadata)
        else:records['prefix']=old
        prefix_arrays=records['prefix'][1]
        prefixes=[prefix_arrays['tokens'][arm].tolist() for _,arm,_ in pairs]
        if 16 not in sampler.validated_batch_sizes:
            parity.append(sampler.validate_encoder_cache(prefix_arrays['tokens'][:,:7].tolist(),atol=config['parity_atol'],rtol=config['parity_rtol']))
            parity.append(sampler.validate_encoder_cache(prefixes,atol=config['parity_atol'],rtol=config['parity_rtol']))
        identity=pair_identity(scope,r,'independent_suffix24')
        old=store.get(identity)
        if old is None:
            seeds=[stream_seed(config,r,'suffix',block,arm,path) for block,arm,path in pairs]
            batch=sampler.sample(prefixes,24,seeds=seeds)
            records['suffix']=store.put(identity,batch.arrays(),batch.metadata)
        else:records['suffix']=old
        suffix_arrays=records['suffix'][1]
        expected=np.asarray(prefixes,dtype=np.int64)
        np.testing.assert_array_equal(suffix_arrays['tokens'][:,:8],expected)
        for arrays in [prefix_arrays,suffix_arrays]:
            if not np.isfinite(arrays['values']).all() or not (arrays['q_sel']>0).all() or not (arrays['p_sel']>0).all():
                raise ValueError('Invalid selected probability or decoded value')
        if r==0:
            parity.append(sampler.validate_encoder_cache(suffix_arrays['tokens'][:,:31].tolist(),atol=config['parity_atol'],rtol=config['parity_rtol']))
            replay=replay_check(sampler,prefix_arrays,suffix_arrays,config)
            receipt=dict(status='pass',encoder_reuse=parity,teacher_forced_replay=replay,
                no_random_stream_used_for_validation=True)
            if (root/'actual_model_parity.json').exists():
                if load(root/'actual_model_parity.json')!=receipt:raise ValueError('Refusing to overwrite an existing parity receipt')
            else:atomic_json(root/'actual_model_parity.json',receipt)
        result=dict(status='complete',unit=r,losses=losses(suffix_arrays,forecast,selection['seasonal_scale'],n),
            ensembles={stage:dict(task_id=m['task_id'],manifest_sha256=sha256(root/'ensembles'/m['task_id']/'manifest.json')) for stage,(m,a) in records.items()},
            elapsed_seconds=time.perf_counter()-began,generated_prefix_paths=2,generated_suffix_paths=16,
            generated_positions=400,layout=[dict(block=b,arm=a,path=j) for b,a,j in pairs])
        publish_pair(root,r,result);collected+=1
        atomic_json(root/'progress.json',dict(completed_outer_pairs=collected,total_outer_pairs=total,
            generated_positions_on_completed_pairs_including_prior_attempts=collected*400,worker_seconds=time.perf_counter()-PROCESS_START,
            utc=now().isoformat(),analysis_reads_only='atomically finalized unit directories'))
        print(f'PAIR {collected}/{total} | process {time.perf_counter()-PROCESS_START:.3f}s | pair {result["elapsed_seconds"]:.3f}s',flush=True)
    if not (root/'actual_model_parity.json').exists():raise ValueError('Actual model parity receipt missing')
    completed=[read_pair(root,r) for r in range(total)]
    atomic_json(root/'collection_complete.json',dict(status='complete',units=len(completed),prefix_paths=2*total,suffix_paths=4*n*total,
        generated_positions=(16+96*n)*total,worker_process_seconds=time.perf_counter()-PROCESS_START,
        sampler_encoder_calls=sampler.encoder_calls,sampler_decoder_calls=sampler.decoder_calls,
        sampler_model_forward_seconds=sampler.model_seconds,sampler_encoder_seconds=sampler.encoder_seconds,
        unit_completion_sha256={f'unit{r:04d}':sha256(root/'units'/f'unit{r:04d}'/'complete.json') for r in range(total)},
        utc=now().isoformat(),full_logits_retained=False,activations_retained=False,
        counter_scope='Sampler calls/times are this worker only; cumulative model process wall is in supervisor attempt receipts.'))
    print('COLLECTION_COMPLETE',total,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('--seconds',required=True,type=float)
    a=p.parse_args();collect(a.root.resolve(),a.seconds)
