"""Outcome-blind minimum-coverage admission repair; frozen estimators unchanged.

Original pilot/objects/seeds/costs are reused. Only the minimum-coverage rounding
guard changes, within the original target's already-frozen upper cost band.
"""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import torch
import collect_chronos_replication as base
from chronos_replication import allocation_weights,integer_allocation,natural_estimators,forced_estimate
from chronos_io import load_chronos_t5_raw
from results_io import save_json


class BudgetCoverageError(RuntimeError):pass


def coverage_count(remaining,unit,k,method,maximum=512,target=16.):
    n=min(int(np.floor(remaining/(2*unit*32)))*32,maximum)
    minimum=2*k if method!='natural' else 32
    fallback=False
    if n<minimum:
        # Spending more for precision is disallowed. This fallback only supplies
        # the mathematically required minimum, with a possibly partial batch.
        if 2*minimum*unit<=remaining+.25*target:
            n=minimum;fallback=True
        else:raise BudgetCoverageError('Even exact minimum exceeds frozen upper cost band')
    return n,fallback


def method(c,rep,name,design,rank,amendment,extra):
    path=c.directory/f'rep{rep}_{name}.json'
    if path.exists():return base.load(path)
    mi=['natural','uniform','adaptive'].index(name);q=c.probabilities;k=len(q)
    c.reset_engine();setup=c.setup_seconds
    if name=='adaptive':
        forced=np.repeat(c.tokens,design['adaptive_pilot_per_token'])
        p=c.draw(f'rep{rep}_{name}_pilot',len(forced),forced,base.seed_for(rank,rep,mi,2))
    else:
        p=c.draw(f'rep{rep}_{name}_pilot',design['natural_pilot'],seed=base.seed_for(rank,rep,mi,2))
    pilot_cost=base.load(c.directory/'draw_costs'/f'{p[0]["task_id"]}.json')['collection_seconds']
    count_file=c.directory/f'rep{rep}_{name}_allocation.json'
    if count_file.exists():
        allocation=base.load(count_file);n=np.array(allocation['counts'],int)
        allocation_seconds=allocation['allocation_seconds'];setup+=allocation['setup_seconds']
    else:
        setup+=extra
        started=time.perf_counter()
        proportions=allocation_weights(c.normalized(p[1]),c.labels(p[1]),q) if name=='adaptive' else np.ones(k)/k
        allocation_seconds=time.perf_counter()-started
        unit=p[0]['metadata']['generation_seconds']/len(p[1]['tokens'])*design['unit_cost_factors'][name]
        remaining=design['target_seconds']-setup-pilot_cost-allocation_seconds-design['estimator_reserve_seconds']
        total,fallback=coverage_count(remaining,unit,k,name,design['maximum_per_block'],design['target_seconds'])
        n=integer_allocation(total,proportions,2) if name!='natural' else np.array([total])
        allocation=dict(status='frozen_before_final_draws',counts=n.tolist(),pilot_object_id=p[0]['task_id'],
            pilot_collection_seconds=pilot_cost,predicted_seconds_per_final_path=unit,
            setup_seconds=setup,allocation_seconds=allocation_seconds,target_seconds=design['target_seconds'],
            unused_predicted_seconds=remaining-2*total*unit,minimum_coverage_fallback=fallback,
            original_failure_extra_charged_seconds=extra,technical_amendment_sha256=amendment,
            final_counts_depend_only_on='Independent immutable pilot, unchanged rule,predeclared original upper cost band and explicit minimum-coverage repair; never final outcomes/runtimes')
        save_json(count_file,allocation)
    records=[p]
    for block in (0,1):
        forced=None if name=='natural' else np.repeat(c.tokens,n)
        count=int(n[0]) if name=='natural' else len(forced)
        records.append(c.draw(f'rep{rep}_{name}_block{block}',count,forced,base.seed_for(rank,rep,mi,block)))
    a,b=records[-2][1],records[-1][1];started=time.perf_counter()
    left,right=c.normalized(a),c.normalized(b);la,lb=c.labels(a),c.labels(b)
    estimates=natural_estimators(left,la,right,lb,q,c.normalized(p[1])) if name=='natural' else {
        name:forced_estimate(left,la,right,lb,q)}
    estimator=time.perf_counter()-started
    collection=sum(base.load(c.directory/'draw_costs'/f'{m["task_id"]}.json')['collection_seconds'] for m,_ in records)
    result=dict(status='complete',window=c.window,rep=rep,method=name,estimates=estimates,
        setup_seconds=setup,collection_seconds=collection,generation_seconds=sum(m['metadata']['generation_seconds'] for m,_ in records),
        estimator_seconds=estimator,allocation_seconds=allocation_seconds,
        total_seconds=setup+collection+estimator+allocation_seconds,target_seconds=design['target_seconds'],
        paths=sum(len(v['tokens']) for _,v in records),pilot_paths=len(p[1]['tokens']),
        production_counts0=np.bincount(la,minlength=k).tolist(),production_counts1=np.bincount(lb,minlength=k).tolist(),
        object_ids=[m['task_id'] for m,_ in records],allocation=allocation,technical_amendment_sha256=amendment,
        includes='All original components plus conservatively charged original failed-call overhead; completed objects/pilots never redrawn.')
    save_json(path,result);return result


def main(args):
    run=Path(args.root).resolve()
    if (run/'collection_complete.json').exists() or (run/'complete.json').exists():raise RuntimeError('Collection closed')
    freeze=base.load(run/'production_freeze.json');amend=base.load(run/'technical_coverage_amendment.json')
    for name,digest in freeze['sources'].items():
        if base.sha(ROOT/name)!=digest or base.sha(run/'source_frozen'/name)!=digest:raise ValueError('Original frozen source changed')
    for name,digest in freeze['inputs'].items():
        if base.sha(run/name)!=digest:raise ValueError('Original frozen input changed')
    if base.sha(Path(__file__))!=amend['continuation_source_sha256']:raise ValueError('Continuation source changed')
    cache=base.load(ROOT/'result/incremental_campaign_20261126T132759Z/model_cache.json')
    for name,row in cache['files'].items():
        if base.sha(Path(cache['snapshot'])/name)!=row['sha256']:raise ValueError('Pinned checkpoint changed')
    torch.set_num_threads(4);torch.set_num_interop_threads(1);started=time.perf_counter()
    bundle=load_chronos_t5_raw('amazon/chronos-t5-mini',device='cpu',dtype='float32',
        revision='bd6a4fde8403b8469acd0abd52852b29dbe61c7b',local_files_only=True,attn_implementation='eager')
    bundle[0].eval();ready=datetime.now(timezone.utc)
    save_json(run/'runtime_starts'/f'benchmark_{ready.strftime("%Y%m%dT%H%M%S%fZ")}.json',
        dict(mode='benchmark',ready_utc=ready.isoformat(),model_load_seconds=time.perf_counter()-started,
             technical_amendment_sha256=base.sha(run/'technical_coverage_amendment.json')))
    protocol=base.load(run/'protocol.json');completed=[];unavailable=[]
    with torch.inference_mode():
        for w in protocol['benchmark_windows']:
            d=run/'benchmark'/w['window_id']
            if (d/'complete.json').exists():completed.append(w['window_id']);continue
            c=base.Collector(run,w,bundle,'benchmark',freeze['source_id']);missing=[]
            for rep in range(protocol['benchmark_repetitions']):
                order=['natural','uniform','adaptive'];shift=(rep+w['balanced_rank'])%3;order=order[shift:]+order[:shift]
                for name in order:
                    key=f'{w["window_id"]}/rep{rep}_{name}'
                    extra=amend['failed_call_extra_seconds'].get(key,0.)
                    try:
                        result=method(c,rep,name,protocol['benchmark_design'],w['balanced_rank'],
                                      base.sha(run/'technical_coverage_amendment.json'),extra)
                    except BudgetCoverageError as exc:
                        row=dict(window=w,rep=rep,method=name,reason=str(exc),scientific_outcomes_used=False)
                        save_json(c.directory/f'technical_unavailable_rep{rep}_{name}.json',row)
                        missing.append(row);print('TECHNICALLY UNAVAILABLE',w['dataset_id'],w['series_id'],rep,name,flush=True)
                        continue
                    print('BENCHMARK',w['dataset_id'],w['series_id'],rep,name,'seconds',result['total_seconds'],
                          'paths',result['paths'],'minimum_fallback',result.get('allocation',{}).get('minimum_coverage_fallback',False),flush=True)
            if not missing:
                c.finish(dict(window=w,repetitions=protocol['benchmark_repetitions'],
                    technical_amendment_sha256=base.sha(run/'technical_coverage_amendment.json')))
                completed.append(w['window_id'])
            else:unavailable.extend(missing)
    save_json(run/'benchmark_continuation_complete.json',dict(status='complete',completed_windows=completed,
        technically_unavailable=unavailable,amendment_sha256=base.sha(run/'technical_coverage_amendment.json')))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True)
    p.add_argument('--mode',choices=['benchmark'],default='benchmark');main(p.parse_args())
