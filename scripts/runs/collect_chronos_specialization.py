"""Local pinned Chronos group-mixture benchmark; run under the existing supervisor."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
import sys,time
PROCESS_STARTED=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import torch
import collect_chronos_replication as base
from chronos_decoding import decode_token_samples_to_values
from chronos_io import load_chronos_t5_raw
from chronos_numerical_partitions import partition
from chronos_grouped_sampling import group_tokens,group_distribution,frozen_counts,BudgetCoverageError
from chronos_replication import natural_estimators,forced_estimate
from ensemble_store import read_snapshot
from results_io import save_json


def seed(rank,rep,method,block):return 3100000000+rank*100000+rep*1000+method*100+block


def decoded_values(c):
    return decode_token_samples_to_values(c.tokenizer,torch.tensor(c.tokens[:,None]),c.scale).numpy()[:,0].astype(float)


def method(c,rep,name,protocol,startup_share):
    path=c.directory/f'rep{rep}_{name}.json'
    if path.exists():return base.load(path)
    methods=protocol['benchmark_methods'];mi=methods.index(name);rank=c.window['balanced_rank'];started=time.perf_counter()
    c.reset_engine();q=c.probabilities;tokens=c.tokens;v=decoded_values(c)
    policies=protocol['evaluated_partitions'];labs={p:partition(p,tokens,q,v,9,greedy=c.greedy,seed=2026120609) for p in policies}
    group_labels=np.arange(len(q)) if name=='uniform_full' else labs.get(name)
    group_mass=q if group_labels is None else group_distribution(q,group_labels)
    setup=time.perf_counter()-started
    pilot=c.draw(f'rep{rep}_{name}_pilot',32,seed=seed(rank,rep,mi,2))
    pilot_cost=base.load(c.directory/'draw_costs'/f'{pilot[0]["task_id"]}.json')['collection_seconds']
    allocation_path=c.directory/f'rep{rep}_{name}_allocation.json'
    if allocation_path.exists():allocation=base.load(allocation_path);n=np.array(allocation['counts'],int)
    else:
        unit=pilot[0]['metadata']['generation_seconds']/32*protocol['timing_factor'][name]
        remaining=protocol['target_seconds']-setup-pilot_cost-startup_share-protocol['estimator_reserve_seconds']
        n,fallback=frozen_counts(remaining,unit,1 if name=='natural' else len(group_mass),protocol['target_seconds'])
        allocation=dict(status='frozen_before_final_draws',counts=n.tolist(),minimum_partial_batch=fallback,
            target_seconds=protocol['target_seconds'],remaining_seconds=remaining,seconds_per_path=unit,
            pilot_id=pilot[0]['task_id'],setup_seconds=setup,pilot_collection_seconds=pilot_cost,
            partition_labels=None if group_labels is None else group_labels.tolist(),group_mass=group_mass.tolist(),
            token_rng_seeds=[seed(rank,rep,mi,b+4) for b in (0,1)],suffix_rng_seeds=[seed(rank,rep,mi,b) for b in (0,1)],
            exact_group_mixture='For each allocated group: independently sample actual token q_i/q_g; then exact q50 suffix conditioned on its own full prefix; no centroid approximation')
        save_json(allocation_path,allocation)
    records=[]
    for block in (0,1):
        if name=='natural':forced=None;count=int(n.sum())
        else:
            forced,gl=group_tokens(tokens,q,group_labels,n,np.random.default_rng(seed(rank,rep,mi,block+4)));count=len(forced)
        records.append(c.draw(f'rep{rep}_{name}_block{block}',count,forced,seed(rank,rep,mi,block)))
    a,b=records[0][1],records[1][1];x,y=c.normalized(a),c.normalized(b);la,lb=c.labels(a),c.labels(b);estimate_start=time.perf_counter()
    if name=='natural':
        estimates={'full':natural_estimators(x,la,y,lb,q,c.normalized(pilot[1]))}
        for policy,lab in labs.items():estimates[policy]=natural_estimators(x,lab[la],y,lab[lb],group_distribution(q,lab),c.normalized(pilot[1]))
    else:
        estimates={'full' if name=='uniform_full' else name:{'forced':forced_estimate(x,group_labels[la],y,group_labels[lb],group_mass)}}
    estimate_seconds=time.perf_counter()-estimate_start;costs=[base.load(c.directory/'draw_costs'/f'{m["task_id"]}.json') for m,_ in [pilot]+records]
    result=dict(status='complete',window=c.window,rep=rep,method=name,estimates=estimates,
        total_seconds=time.perf_counter()-started+startup_share,setup_seconds=setup,pilot_seconds=pilot_cost,
        estimation_seconds=estimate_seconds,collection_seconds=sum(x['collection_seconds'] for x in costs),
        startup_amortized_seconds=startup_share,paths=sum(len(a['tokens']) for _,a in [pilot]+records),
        production_counts0=np.bincount(la,minlength=len(q)).tolist(),production_counts1=np.bincount(lb,minlength=len(q)).tolist(),
        object_ids=[m['task_id'] for m,_ in [pilot]+records],allocation=allocation,
        accounting='Fresh encoder/q, numerical decoding/grouping, independent charged pilot, rounding/token selection, mixed batching, generation/dequantization/validation/atomic raw publication, all same-target natural estimators, common startup share. Natural raw draws reused across partitions with standalone full cost per deployed method.',
        target_seconds=protocol['target_seconds'])
    save_json(path,result);return result


def main(args):
    run=Path(args.root).resolve()
    if (run/'complete.json').exists():raise RuntimeError('Mission closed')
    cache=base.load(ROOT/'result/incremental_campaign_20261126T132759Z/model_cache.json')
    for name,row in cache['files'].items():
        if base.sha(Path(cache['snapshot'])/name)!=row['sha256']:raise ValueError('Pinned local checkpoint changed')
    if args.mode!='calibration':
        freeze=base.load(run/'production_freeze.json')
        for name,digest in freeze['sources'].items():
            if base.sha(ROOT/name)!=digest:raise ValueError('Frozen collection source changed: '+name)
        for name,digest in freeze['inputs'].items():
            if base.sha(run/name)!=digest:raise ValueError('Frozen protocol/input changed')
    torch.set_num_threads(4);torch.set_num_interop_threads(1);started=time.perf_counter()
    bundle=load_chronos_t5_raw('amazon/chronos-t5-mini',device='cpu',dtype='float32',revision='bd6a4fde8403b8469acd0abd52852b29dbe61c7b',local_files_only=True,attn_implementation='eager');bundle[0].eval()
    load_seconds=time.perf_counter()-started;startup=time.perf_counter()-PROCESS_STARTED
    (run/'runtime_starts').mkdir(exist_ok=True);save_json(run/'runtime_starts'/f'{args.mode}_{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")}.json',dict(model_load_seconds=load_seconds,common_startup_seconds=startup,mode=args.mode))
    protocol=base.load(run/('calibration_protocol.json' if args.mode=='calibration' else 'protocol.json'))
    with torch.inference_mode():
        if args.mode=='calibration':
            windows=protocol['windows'];phase='calibration';reps=protocol['benchmark_repetitions'];freeze_id='historical_calibration_no_scientific_evaluation'
        else:
            windows=protocol['windows'] if args.mode=='reference' else protocol['benchmark_windows'];phase=args.mode;reps=protocol['benchmark_repetitions'];freeze_id=freeze['source_id']
        total_tasks=max(1,len(windows)*reps*len(protocol['benchmark_methods']));results=[];unavailable=[]
        for w in windows:
            d=run/phase/w['window_id']
            if (d/'complete.json').exists():continue
            c=base.Collector(run,w,bundle,phase,freeze_id)
            if len(c.tokens)>protocol['maximum_support_size']:
                missing=dict(status='technical_unavailable',window=w['window_id'],reason='Complete tied support exceeds frozen safe capacity;no token truncation',actual_support=len(c.tokens));unavailable.append(missing)
                save_json(d/'technical_unavailable_support.json',missing);print('UNAVAILABLE SUPPORT',w['series_id'],len(c.tokens),flush=True);continue
            if args.mode=='reference':
                n=protocol['reference_per_block_token'];forced=np.repeat(c.tokens,n)
                for block in (0,1):
                    c.draw(f'reference_block{block}',len(forced),forced,seed(w['balanced_rank'],9,7,block));print('REFERENCE',w['dataset_id'],w['series_id'],block,len(forced),flush=True)
                parity=c.parity(read_snapshot(c.store.directory)['records'][0][1]);c.finish(dict(window=w,N_per_block_token=n,blocks=2,parity=parity,support_tokens=c.tokens.tolist()))
            else:
                for rep in range(reps):
                    methods=protocol['benchmark_methods'];shift=(rep+w['balanced_rank'])%len(methods);order=methods[shift:]+methods[:shift]
                    for name in order:
                        try:row=method(c,rep,name,protocol,startup/total_tasks)
                        except BudgetCoverageError as exc:
                            missing=dict(status='technical_unavailable',window=w['window_id'],rep=rep,method=name,reason=str(exc),no_scientific_outcome_stopping=True);unavailable.append(missing)
                            save_json(d/f'technical_unavailable_rep{rep}_{name}.json',missing);print('UNAVAILABLE',w['series_id'],rep,name,str(exc),flush=True);continue
                        results.append(row);print('TIMED',w['dataset_id'],w['series_id'],rep,name,row['total_seconds'],row['paths'],flush=True)
                if not any(x['window']==w['window_id'] for x in unavailable):c.finish(dict(window=w,repetitions=reps))
        save_json(run/(args.mode+'_collection_complete.json'),dict(status='partial' if unavailable else 'complete',windows=[w['window_id'] for w in windows],results=results,technical_unavailable=unavailable,model_load_seconds=startup))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--mode',choices=['calibration','reference','benchmark'],required=True);main(p.parse_args())
