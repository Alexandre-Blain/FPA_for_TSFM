"""Frozen local Traffic SGA bridge; no target access, downloads or installs.

This is an explicitly bounded replication bridge, not a reconstruction of the
paper's unpublished environment. Parent supervision supplies the wall budget.
"""
from __future__ import annotations

import argparse
import ast
from abc import ABC, abstractmethod
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import shutil
import sys
import time
import types
from typing import Dict, List
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import networkx as nx
import numpy as np
import torch
from chronos_discovery import dtw_distance
from chronos_io import load_chronos_t5_raw
from results_io import publish_directory, save_json


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def array_sha(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def author_scorer(source):
    """Use actual pinned class/function bodies; DTW validated independently."""
    namespace=dict(np=np,nx=nx,ABC=ABC,abstractmethod=abstractmethod,List=List,Dict=Dict,
                   dtw=types.SimpleNamespace(distance=lambda a,b,**kw:dtw_distance(a,b)))
    for relative,names in [
        ('src/utils/process_prob_info.py',{'standard_probinfo_weight'}),
        ('src/estimators/estimator.py',{'Estimator'}),
        ('src/estimators/sga.py',{'SGA'}),
        ('src/stat_calculators/graph_construct.py',{'GraphConstructor'}),
    ]:
        path=source/relative
        tree=ast.parse(path.read_text(encoding='utf-8'))
        definitions=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
        if {n.name for n in definitions}!=names:
            raise ValueError('Pinned author definitions unavailable: '+relative)
        exec(compile(ast.Module(body=definitions,type_ignores=[]),str(path),'exec'),namespace)

    def score(values,entropy,seasonal_scale):
        constructor=namespace['GraphConstructor']()
        constructor.scale_normalization='seasonal_error'
        responses=[{'predicted series':a.tolist(),'prob_info':{'neg entropy':(-e).tolist()}}
                   for a,e in zip(values,entropy)]
        graph,_=constructor._construct(responses,seasonal_error=float(seasonal_scale))
        value=namespace['SGA']()._graph_complexity(graph)
        return dict(score=float(value),graph_nodes=graph.number_of_nodes(),graph_edges=graph.number_of_edges())
    return score


def seed_author(seed):
    """The intentional same seed per original series is an author convention."""
    random.seed(int(seed));np.random.seed(int(seed)&0xffffffff);torch.manual_seed(int(seed))


def native_generate(model,tokenizer,context,seed,strict,horizon=24,num_samples=20):
    """Direct HF sampling, retaining processed probabilities of actual paths."""
    context=torch.as_tensor(context,dtype=torch.float32)[None]
    token_ids,attention_mask,scale=tokenizer.context_input_transform(context)
    kwargs=dict(input_ids=token_ids,attention_mask=attention_mask,max_new_tokens=int(horizon),
                num_return_sequences=int(num_samples),do_sample=True,temperature=1.,top_k=50,
                top_p=1.,output_scores=True,return_dict_in_generate=True)
    if strict: kwargs['min_new_tokens']=int(horizon)
    seed_author(seed)
    start=time.perf_counter()
    with torch.inference_mode(): output=model.generate(**kwargs)
    generation_seconds=time.perf_counter()-start
    steps=len(output.scores)
    if steps<1: raise ValueError('Native generation returned no scores')
    # Keep the actual generated suffix. Never mistake a decoder-start token for
    # a value when all rows stop before H, as blindly taking [-H:] could do.
    generated=output.sequences[:,1:]
    if generated.shape[1]!=steps:
        raise ValueError('Native generated sequence/score length mismatch')
    logits=torch.stack(output.scores,dim=1).detach().cpu()
    probabilities=torch.softmax(logits,dim=-1)
    top_probabilities,top_ids=torch.topk(probabilities,20,dim=-1)
    # Author build_token_entropy first converts float32 top probabilities to
    # float64, clips, and renormalizes the top20 subset.
    top=top_probabilities.float().double().clamp(1e-12,1.)
    top=top/top.sum(-1,keepdim=True)
    entropy=-(top*top.log()).sum(-1)
    values=tokenizer.output_transform(generated.detach().cpu().reshape(1,num_samples,steps),scale)[0]
    # Match the original quantile output's float32 forecast convention.
    median=torch.quantile(values.float(),.5,dim=0)
    mean=values.float().mean(0)
    selected_prob=probabilities.gather(-1,generated.detach().cpu()[...,None]).squeeze(-1)
    special_support=torch.isfinite(logits[:,:,:2])
    arrays=dict(tokens=generated.detach().cpu().numpy().astype(np.int64),
                values=values.float().cpu().numpy(),top20_entropy=entropy.numpy(),
                top20_probabilities=top_probabilities.float().numpy(),top20_token_ids=top_ids.numpy().astype(np.int32),
                selected_token_probability=selected_prob.float().numpy(),
                special_token_finite_score=special_support.numpy(),
                root_processed_logits=logits[0,0].float().numpy(),
                tokenizer_scale=scale.float().numpy(),forecast_median20=median.numpy(),forecast_mean20=mean.numpy())
    record=dict(seed=int(seed),effective32=int(seed)&0xffffffff,generation_seconds=generation_seconds,
                steps=int(steps),requested_horizon=int(horizon),num_samples=int(num_samples),strict_min_new_tokens=bool(strict),
                scores_dtype=str(logits.dtype),eos_admissible_cells=int(special_support[:,:,1].sum()),
                pad_admissible_cells=int(special_support[:,:,0].sum()),
                generated_special_tokens=int((generated<2).sum()),generated_tokens=int(generated.numel()),
                full_logits_saved=False,processed_top20_and_root_logits_saved=True,
                complete_prefix_conditioning='native HF generate; every output score belongs to the actual sampled row/history')
    # If EOS was never in top50, removing EOS with min_new_tokens cannot alter
    # any conditional sampling distribution along these realized paths.
    record['strict_reuse_eligible']=bool(steps==horizon and record['eos_admissible_cells']==0
                                         and record['generated_special_tokens']==0)
    return arrays,record


def _write_npz(path,arrays):
    with path.open('xb') as f: np.savez_compressed(f,**arrays)


def read_final(directory,manifest_sha):
    marker=load(directory/'complete.json')
    if marker['manifest_sha256']!=manifest_sha: raise ValueError('Existing bridge has another frozen manifest')
    for name,digest in marker['files'].items():
        if sha(directory/name)!=digest: raise ValueError('Completed bridge output changed: '+name)
    return load(directory/'result.json')


def reuse_pilot(run,window,manifest_sha):
    """Publish a verified copy, preserving original costs and draw provenance."""
    source=run/'pilot'/str(window['series_id'])
    if not (source/'complete.json').exists(): return None
    original=read_final(source,manifest_sha)
    destination=run/'full'/str(window['series_id'])
    if (destination/'complete.json').exists():
        return dict(read_final(destination,manifest_sha),current_process_new_paths=0,
                    current_process_generation_seconds=0.)
    if destination.exists(): raise RuntimeError('Unfinalized full destination preserved: '+str(destination))
    started=time.perf_counter()
    pending=destination.parent/(destination.name+'.pending_'+uuid.uuid4().hex[:8]);pending.mkdir(parents=True)
    old_marker=load(source/'complete.json')
    for name,digest in old_marker['files'].items():
        if name=='result.json': continue
        shutil.copyfile(source/name,pending/name)
        if sha(pending/name)!=digest: raise ValueError('Pilot copy verification failed: '+name)
    record=dict(original,reused_from_pilot=True,pilot_source_directory=source.relative_to(run).as_posix(),
                pilot_complete_sha256=sha(source/'complete.json'),current_process_new_paths=0,
                current_process_generation_seconds=0.,provenance_copy_seconds=time.perf_counter()-started,
                reused_at_utc=utc())
    save_json(pending/'result.json',record)
    save_json(pending/'complete.json',dict(status='finalized',scientific_status=record['status'],
        manifest_sha256=manifest_sha,files={p.name:sha(p) for p in pending.iterdir() if p.is_file()},
        created_utc=utc(),pilot_complete_sha256=sha(source/'complete.json')))
    publish_directory(pending,destination)
    print('BRIDGE_PILOT_REUSED',window['series_id'],flush=True)
    return record


def collect_window(run,mode,index,window,context,seasonal_scale,manifest,manifest_sha,bundle,scorer,reuse_allowed):
    directory=run/mode/str(window['series_id'])
    if (directory/'complete.json').exists():
        return dict(read_final(directory,manifest_sha),current_process_new_paths=0,
                    current_process_generation_seconds=0.)
    if mode=='full':
        reused=reuse_pilot(run,window,manifest_sha)
        if reused is not None: return reused
    if directory.exists(): raise RuntimeError('Unfinalized destination preserved, refusing redraw: '+str(directory))
    pending=directory.parent/(directory.name+'.pending_'+uuid.uuid4().hex[:8]);pending.mkdir(parents=True)
    model,tokenizer,_=bundle
    start=time.perf_counter()
    multiple,multiple_record=native_generate(model,tokenizer,context,manifest['seed'],False,
                                            manifest['horizon'],manifest['num_samples'])
    reuse=bool(mode=='full' and reuse_allowed and multiple_record['strict_reuse_eligible'])
    if reuse:
        once,once_record=multiple,dict(multiple_record,reused_native_multiple=True,
            justification='Pilot exact token parity and no EOS admitted anywhere on this native realized path set')
    else:
        once,once_record=native_generate(model,tokenizer,context,manifest['seed'],True,
                                       manifest['horizon'],manifest['num_samples'])
    parity=bool(np.array_equal(multiple['tokens'],once['tokens']))
    _write_npz(pending/'multiple.npz',dict(context=np.asarray(context,dtype=np.float32),**multiple))
    if not reuse: _write_npz(pending/'once.npz',once)
    valid=multiple_record['steps']==manifest['horizon'] and once_record['steps']==manifest['horizon']
    score_start=time.perf_counter()
    sga=scorer(multiple['values'],multiple['top20_entropy'],seasonal_scale) if valid else None
    graph_seconds=time.perf_counter()-score_start
    record=dict(status='complete' if valid else 'native_short_generation',series_id=str(window['series_id']),index=int(index),
                context_sha256=array_sha(context),seasonal_scale=float(seasonal_scale),source_window=window,
                multiple=multiple_record,once=once_record,once_reused=reuse,pilot_exact_tokens_equal=parity,
                sga=sga,graph_seconds=graph_seconds,forecast_source='multiple.npz' if reuse else 'once.npz',
                new_paths=manifest['num_samples']*(1 if reuse else 2),
                current_process_new_paths=manifest['num_samples']*(1 if reuse else 2),
                current_process_generation_seconds=multiple_record['generation_seconds']+(0. if reuse else once_record['generation_seconds']),
                wall_seconds=time.perf_counter()-start,observed_targets_read=False,
                policy='Native HF generate T1/topk50/topp1; direct multiple EOS allowed, strict once min_new_tokens=H; no valid-token mask',
                source_manifest_sha256=manifest_sha,created_utc=utc())
    save_json(pending/'result.json',record)
    files={p.name:sha(p) for p in pending.iterdir() if p.is_file()}
    save_json(pending/'complete.json',dict(status='finalized',scientific_status=record['status'],
        manifest_sha256=manifest_sha,files=files,created_utc=utc()))
    publish_directory(pending,directory)
    print('BRIDGE_WINDOW_COMPLETE',mode,index,window['series_id'],record['status'],
          'reuse='+str(reuse),'seconds='+str(round(record['wall_seconds'],3)),flush=True)
    return record


def validate(run):
    manifest_path=run/'manifest.json';manifest=load(manifest_path)
    if manifest.get('schema')!='sga_traffic_native_bridge_v1': raise ValueError('Unknown bridge manifest')
    if manifest['horizon']!=24 or manifest['num_samples']!=20 or manifest['context_length']!=512:
        raise ValueError('Only the frozen C512/H24/N20 bridge is implemented')
    if manifest['dtype'] not in ['bfloat16','float32']:
        raise ValueError('Frozen local bridge dtype must be bfloat16 or float32')
    for key,name in [('inputs_sha256','inputs.npz'),('cohort_sha256','cohort.json')]:
        if sha(run/name)!=manifest[key]: raise ValueError('Frozen input changed: '+name)
    for relative,digest in manifest.get('sources',{}).items():
        if sha(ROOT/relative)!=digest: raise ValueError('Frozen source changed: '+relative)
    cache=manifest['model_cache']
    for name,description in cache['files'].items():
        if sha(Path(cache['snapshot'])/name)!=description['sha256']: raise ValueError('Local checkpoint changed: '+name)
    with np.load(run/'inputs.npz',allow_pickle=False) as data:
        if set(data.files)!={'contexts','series_ids','seasonal_scale'}:
            raise ValueError('Collector input must contain contexts, series_ids, seasonal_scale only; no targets')
        contexts=data['contexts'].copy();ids=data['series_ids'].astype(str);scales=data['seasonal_scale'].copy()
    cohort=load(run/'cohort.json')['windows']
    if len(cohort)!=len(contexts) or contexts.shape!=(len(cohort),512) or contexts.dtype!=np.float32:
        raise ValueError('Frozen context shape/dtype mismatch')
    if len(ids)!=len(set(ids)) or ids.tolist()!=[str(w['series_id']) for w in cohort]:
        raise ValueError('Source ID alignment mismatch')
    if scales.shape!=(len(cohort),) or not np.isfinite(contexts).all() or not np.isfinite(scales).all() or (scales<=0).any():
        raise ValueError('Invalid target-free inputs')
    for i,w in enumerate(cohort):
        if w['context_sha256']!=array_sha(contexts[i]): raise ValueError('Frozen context checksum mismatch')
    return manifest,sha(manifest_path),cohort,contexts,scales


def check_open(run,manifest):
    if (run.parent/'complete.json').exists(): raise RuntimeError('Parent audit is finalized; bridge closed')
    if 'stop_utc' in manifest and datetime.now(timezone.utc)>=datetime.fromisoformat(manifest['stop_utc']):
        raise RuntimeError('Frozen global bridge deadline reached')


def main(args):
    process_start=time.perf_counter();run=Path(args.root).resolve()
    manifest,manifest_sha,cohort,contexts,scales=validate(run)
    if args.validate_only:
        print(json.dumps(dict(status='inputs_validated_no_model_loaded',sources=len(cohort),manifest_sha256=manifest_sha)),flush=True)
        return
    check_open(run,manifest)
    if args.cap_seconds<=0: raise ValueError('Positive process cap required')
    if (run/'full_collection_complete.json').exists(): raise RuntimeError('Full bridge already finalized')
    pilot_count=int(manifest.get('pilot_count',4))
    if args.mode=='full':
        pilot=load(run/'pilot_collection_complete.json')
        if pilot['status']!='complete' or pilot['manifest_sha256']!=manifest_sha:
            raise ValueError('Full bridge requires finalized matching pilot')
        reuse_allowed=bool(pilot['unique_generation_eligible'])
        indices=list(range(len(cohort)))
    else:
        if (run/'pilot_collection_complete.json').exists(): raise RuntimeError('Pilot already finalized')
        indices=list(range(min(pilot_count,len(cohort))));reuse_allowed=False
    torch.set_num_threads(int(manifest.get('threads',4)));torch.set_num_interop_threads(1)
    scorer=author_scorer(ROOT/manifest['author_source'])
    load_start=time.perf_counter()
    bundle=load_chronos_t5_raw(manifest['model_id'],device='cpu',dtype=manifest['dtype'],
        revision=manifest['model_revision'],local_files_only=True,attn_implementation='eager')
    bundle[0].eval()
    load_seconds=time.perf_counter()-load_start
    attempt=uuid.uuid4().hex[:12]
    save_json(run/'attempts'/f'{args.mode}_{attempt}_startup.json',dict(created_utc=utc(),load_seconds=load_seconds,
        elapsed_seconds=time.perf_counter()-process_start,manifest_sha256=manifest_sha,mode=args.mode,
        device='cpu',dtype=manifest['dtype'],per_series_seed=manifest['seed'],batch_size=1))
    records=[]
    for i in indices:
        if time.perf_counter()-process_start>=args.cap_seconds: break
        if 'stop_utc' in manifest and datetime.now(timezone.utc)>=datetime.fromisoformat(manifest['stop_utc']): break
        records.append(collect_window(run,args.mode,i,cohort[i],contexts[i],scales[i],manifest,manifest_sha,
                                      bundle,scorer,reuse_allowed))
    summary=dict(status='complete' if len(records)==len(indices) else 'partial',mode=args.mode,created_utc=utc(),
                 manifest_sha256=manifest_sha,windows=len(records),planned_windows=len(indices),
                 valid_windows=sum(r['status']=='complete' for r in records),
                 new_paths=sum(r['current_process_new_paths'] for r in records),
                 total_paths_in_finalized_sources=sum(r['new_paths'] for r in records),
                 generation_seconds=sum(r['current_process_generation_seconds'] for r in records),
                 original_component_generation_seconds=sum(r['multiple']['generation_seconds']+(0 if r['once_reused'] else r['once']['generation_seconds']) for r in records),
                 process_seconds=time.perf_counter()-process_start,model_load_seconds=load_seconds,
                 once_reused=sum(r['once_reused'] for r in records),
                 unique_generation_eligible=bool(records and all(r['status']=='complete' and r['pilot_exact_tokens_equal']
                     and r['multiple']['strict_reuse_eligible'] for r in records)))
    save_json(run/'attempts'/f'{args.mode}_{attempt}_summary.json',summary)
    if summary['status']=='complete': save_json(run/f'{args.mode}_collection_complete.json',summary)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True)
    parser.add_argument('--mode',choices=['pilot','full'],required=True)
    parser.add_argument('--cap-seconds',type=float,required=True)
    parser.add_argument('--validate-only',action='store_true')
    main(parser.parse_args())
