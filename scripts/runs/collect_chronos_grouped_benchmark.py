"""Outcome-blind per-deployment cost amendment for the frozen grouped benchmark.

Reuses the frozen Collector/sampler/count/seed/policy interfaces. Raw natural
draws are shared across target calculations, but each standalone deployment is
charged only its own grouping/estimation plus ALL common sampling costs.
Research cost retains every computation and every repetition.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import collect_chronos_specialization as original
from chronos_numerical_partitions import partition
from chronos_grouped_sampling import group_tokens,group_distribution,frozen_counts
from chronos_replication import natural_estimators,forced_estimate
from results_io import save_json


def method(c,rep,name,protocol,startup_share):
    path=c.directory/f'rep{rep}_{name}.json'
    if path.exists():return original.base.load(path)
    mi=protocol['benchmark_methods'].index(name);rank=c.window['balanced_rank'];started=time.perf_counter();c.reset_engine();q=c.probabilities;tokens=c.tokens
    policies=protocol['evaluated_partitions'];labs={};grouping_times={};v=None
    if name!='uniform_full':
        value_start=time.perf_counter();v=original.decoded_values(c);value_seconds=time.perf_counter()-value_start
        for policy in policies if name=='natural' else [name]:
            s=time.perf_counter();labs[policy]=partition(policy,tokens,q,v,9,greedy=c.greedy,seed=2026120609);grouping_times[policy]=time.perf_counter()-s
    else:value_seconds=0.
    labels=np.arange(len(q)) if name=='uniform_full' else labs.get(name);mass=q if labels is None else group_distribution(q,labels)
    setup_research=time.perf_counter()-started
    # One shared natural collection count: max standalone grouping setup, not
    # reference outcomes or a final-error-dependent sample size.
    unused_grouping=sum(grouping_times.values())-max(grouping_times.values(),default=0.) if name=='natural' else 0.
    setup_for_count=setup_research-unused_grouping
    pilot=c.draw(f'rep{rep}_{name}_pilot',32,seed=original.seed(rank,rep,mi,2));pilot_cost=original.base.load(c.directory/'draw_costs'/f'{pilot[0]["task_id"]}.json')['collection_seconds']
    allocation_path=c.directory/f'rep{rep}_{name}_allocation.json'
    if allocation_path.exists():allocation=original.base.load(allocation_path);n=np.array(allocation['counts'],int)
    else:
        unit=pilot[0]['metadata']['generation_seconds']/32*protocol['timing_factor'][name];remaining=protocol['target_seconds']-setup_for_count-pilot_cost-startup_share-protocol['estimator_reserve_seconds']
        n,fallback=frozen_counts(remaining,unit,1 if name=='natural' else len(mass),protocol['target_seconds'])
        allocation=dict(status='frozen_before_final_draws',counts=n.tolist(),minimum_partial_batch=fallback,target_seconds=protocol['target_seconds'],remaining_seconds=remaining,seconds_per_path=unit,pilot_id=pilot[0]['task_id'],setup_seconds=setup_for_count,pilot_collection_seconds=pilot_cost,
            partition_labels=None if labels is None else labels.tolist(),group_mass=mass.tolist(),token_rng_seeds=[original.seed(rank,rep,mi,b+4) for b in (0,1)],suffix_rng_seeds=[original.seed(rank,rep,mi,b) for b in (0,1)],exact_group_mixture='Actual token sampled q_i/q_g independently in each fixed allocated group,then exact fully conditioned suffix q50',cost_amendment='benchmark_cost_amendment.json')
        save_json(allocation_path,allocation)
    records=[]
    for block in (0,1):
        if name=='natural':forced=None;count=int(n.sum())
        else:forced,_=group_tokens(tokens,q,labels,n,np.random.default_rng(original.seed(rank,rep,mi,block+4)));count=len(forced)
        records.append(c.draw(f'rep{rep}_{name}_block{block}',count,forced,original.seed(rank,rep,mi,block)))
    a,b=records[0][1],records[1][1];x,y=c.normalized(a),c.normalized(b);la,lb=c.labels(a),c.labels(b);estimates={};estimation_times={}
    if name=='natural':
        for target in ['full']+policies:
            s=time.perf_counter();lab=None if target=='full' else labs[target]
            estimates[target]=natural_estimators(x,la if lab is None else lab[la],y,lb if lab is None else lab[lb],q if lab is None else group_distribution(q,lab),c.normalized(pilot[1]));estimation_times[target]=time.perf_counter()-s
    else:
        s=time.perf_counter();target='full' if name=='uniform_full' else name
        estimates[target]={'forced':forced_estimate(x,labels[la],y,labels[lb],mass)};estimation_times[target]=time.perf_counter()-s
    research=time.perf_counter()-started+startup_share
    if name=='natural':
        common=research-sum(grouping_times.values())-sum(estimation_times.values())-value_seconds
        deployed={target:common+estimation_times[target]+(value_seconds+grouping_times[target] if target!='full' else 0.) for target in estimates}
    else:deployed={target:research}
    costs=[original.base.load(c.directory/'draw_costs'/f'{m["task_id"]}.json') for m,_ in [pilot]+records]
    result=dict(status='complete',window=c.window,rep=rep,method=name,estimates=estimates,total_seconds=deployed['full'] if name=='natural' else research,total_seconds_by_target=deployed,research_total_seconds=research,
        setup_seconds=setup_for_count,pilot_seconds=pilot_cost,estimation_seconds=sum(estimation_times.values()),estimation_seconds_by_target=estimation_times,grouping_seconds_by_target=grouping_times,decoded_mapping_seconds=value_seconds,
        collection_seconds=sum(v['collection_seconds'] for v in costs),startup_amortized_seconds=startup_share,paths=sum(len(v['tokens']) for _,v in [pilot]+records),
        production_counts0=np.bincount(la,minlength=len(q)).tolist(),production_counts1=np.bincount(lb,minlength=len(q)).tolist(),object_ids=[m['task_id'] for m,_ in [pilot]+records],allocation=allocation,target_seconds=protocol['target_seconds'],
        accounting='Every sampling/setup/pilot/publication/runtime retained. Shared natural draws counted once per standalone target;only explicitly timed calculations for other deployment targets are excluded from that target cost. All calculations included in research_total_seconds and model-process budget. No slow repetition exclusion.')
    save_json(path,result);return result


def main(args):
    run=Path(args.root).resolve();amend=original.base.load(run/'benchmark_source_freeze.json')
    for name,digest in amend['sources'].items():
        if original.base.sha(ROOT/name)!=digest:raise ValueError('Benchmark amendment source changed')
    original.method=method
    original.main(argparse.Namespace(root=args.root,mode='benchmark'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
