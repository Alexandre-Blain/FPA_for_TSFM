"""Decisive B1 offline gate. Reads immutable complete H2 snapshots only.

No pretrained model imports, observed futures, downloads or Git mutations.
Writes a new atomic analysis directory; refuses existing destinations.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from chronos_incremental import (EVENT_NAMES, future_events,
    first_token_partition, first_deviation_partition, stratified_estimate)
from chronos_b1_mechanism import (binary_components, cost_potential,
    shared_reference_delta_variance)
from chronos_methodological import choose_cost_endpoint
from benchmark_chronos_methodological import (complete_snapshot, load, save, digest, csv)
from results_io import publish_directory


METHODS = {'first_token': ['first_token_proportional'],
           'first_deviation': ['first_deviation_proportional', 'first_deviation_uniform']}


def summarize_observed(rows):
    frame = pd.DataFrame(rows)
    sources = frame.groupby(['window_id','dataset_id','method','event'], as_index=False).agg(
        MSE=('squared_error','mean'), MC_MSE=('MC_squared_error','mean'),
        seconds=('seconds','mean'), MC_seconds=('MC_seconds','mean'),
        reference_variance=('reference_variance','mean'),
        delta_reference_variance=('delta_reference_variance','mean'),
        repetitions=('rep','nunique'))
    summaries = []
    for (method,event), part in sources.groupby(['method','event']):
        for dataset, group in [('ALL',part),*list(part.groupby('dataset_id'))]:
            a,b = group.MSE.mean(), group.MC_MSE.mean()
            summaries.append(dict(method=method,event=event,dataset_id=dataset,windows=len(group),
                RMSE=np.sqrt(a), MC_RMSE=np.sqrt(b), RMSE_ratio=np.sqrt(a/b) if b else np.nan,
                delta_MSE=a-b, seconds=group.seconds.mean(), MC_seconds=group.MC_seconds.mean()))
    return sources, pd.DataFrame(summaries)


def run(args):
    started=time.perf_counter(); cpu=time.process_time()
    run=Path(args.run); destination=Path(args.output)
    if destination.exists(): raise FileExistsError(destination)
    pending=destination.with_name(destination.name+'.pending')
    pending.mkdir(parents=True,exist_ok=False)
    rng=np.random.default_rng(2026120307); draws=args.draws
    tables=[]; strata_rows=[]; observed=[]; checks=[]; allocation_rows=[]
    posteriors={}; receipts={}; all_seeds=set(); all_objects=[]; total_paths=0
    replay=load(Path(args.sprint)/'offline_v1/H2_replay_allocations.json')
    replay_index={(r['window_id'],r['rep']):r for r in replay if r.get('selected_object_ids')}
    cohort=load(run/'cohort.json')['windows']
    windows=[w for w in cohort if w['study']=='H2' and (run/'H2'/w['window_id']/'complete.json').exists()]
    for wi,w in enumerate(windows):
        wid=w['window_id']; directory=run/'H2'/wid
        print(f'Reading finalized raw H2 {wi+1}/{len(windows)}: {w["dataset_id"]} {w["series_id"]}',flush=True)
        marker,records=complete_snapshot(directory)
        receipts[wid]={'marker_sha256':digest(directory/'complete.json'),'snapshot_id':marker['snapshot_id'],
                       'objects':len(records),'paths':marker['paths']}
        plan=load(directory/'allocation_plan.json'); old=load(directory/'event_estimates.json')
        forks=load(directory/'forks.json')
        if plan['partitions']['first_token'] != first_token_partition(forks) or plan['partitions']['first_deviation'] != first_deviation_partition(forks):
            raise ValueError('Saved q50 partition mismatch')
        events={}; by_label={}; by_id={}
        for m,a in records:
            seed=int(m['metadata']['rng']['seed']) % 2**32
            if seed in all_seeds: raise ValueError('Effective CPU RNG alias')
            all_seeds.add(seed); all_objects.append(m['task_id']);total_paths+=len(a['values'])
            e=future_events(a['values'],a['context'],a['greedy_values'])
            events[m['task_id']]=e;by_label[m['identity']['label']]=m;by_id[m['task_id']]=m
            prefix=m['identity']['prefix'];support=m['identity']['first_token_support']
            if prefix: np.testing.assert_array_equal(a['tokens'][:,:len(prefix)],np.tile(prefix,(len(e),1)))
            if support and not np.isin(a['tokens'][:,len(prefix)],support).all(): raise ValueError('Conditional support mismatch')
        refs=sorted([(m,events[m['task_id']]) for m,a in records if m['identity']['role']=='h2_reference'],key=lambda x:x[0]['identity']['block'])
        assert [len(e) for m,e in refs]==[1000,1000]
        ref=np.concatenate([e for m,e in refs]); pr=ref.mean(0); vr=ref.var(0,ddof=1)/len(ref)
        np.testing.assert_allclose(pr,old['reference']['probability'],atol=1e-14)
        raw_natural=[(m,events[m['task_id']]) for m,a in records if m['identity']['role']=='h2_natural']
        natural_cost=sum(m['metadata']['generation_seconds'] for m,e in raw_natural)/sum(len(e) for m,e in raw_natural)
        setup=float(marker['setup_seconds'])
        for partition,methods in METHODS.items():
            groups=plan['partitions'][partition];weights=np.array([g['weight'] for g in groups]);gi={g['name']:j for j,g in enumerate(groups)}
            pools=[[] for g in groups]; timings=np.zeros(len(groups)); counts=np.zeros(len(groups),int)
            for m,a in records:
                match=re.fullmatch(r'(.+)_rep(\d+)_anchor(\d+)_(.+)',m['identity']['label'])
                if match and match[1] in methods and int(match[3])<=480:
                    j=gi[match[4]]; e=events[m['task_id']]
                    pools[j].append(e);timings[j]+=m['metadata']['generation_seconds'];counts[j]+=len(e)
            pool=[np.concatenate(x) for x in pools]; successes=np.stack([e.sum(0) for e in pool]);costs=timings/counts
            primary=methods[0]
            original=[r for r in old['rows'] if r['method']==primary and r['anchor']==480 and r['feasible']]
            budget=np.mean([r['variable_seconds']+r['aggregation_seconds'] for r in original])+setup
            for j,g in enumerate(groups):
                for ei,event in enumerate(EVENT_NAMES):
                    strata_rows.append(dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],partition=partition,event=event,
                        name=g['name'],weight=weights[j],N=int(counts[j]),successes=int(successes[j,ei]),p_hat=successes[j,ei]/counts[j],
                        measured_seconds=timings[j],seconds_per_path=costs[j],pool_methods=';'.join(methods)))
            for ei,event in enumerate(EVENT_NAMES):
                comp=binary_components(successes[:,ei],counts,weights)
                # Conditional likelihood sensitivity, not new independent model draws.
                ps=rng.beta(successes[:,ei]+.5,counts-successes[:,ei]+.5,size=(draws,len(groups)))
                posterior=cost_potential(ps,weights,costs,natural_cost,budget,setup,0)
                optimistic=cost_potential(ps,weights,costs,natural_cost,budget,0,0)
                point=cost_potential(comp['conditional_probability'],weights,costs,natural_cost,budget,setup,0)
                symmetric=cost_potential(comp['conditional_probability'],weights,costs,natural_cost,budget,setup,setup)
                posteriors[(wid,partition,event)]={k:posterior[k] for k in ['mc_variance','proportional_variance','oracle_variance']}
                posteriors[(wid,partition,event)]['optimistic_variance']=optimistic['proportional_variance']
                row=dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],partition=partition,event=event,
                    weights=json.dumps(weights.tolist()),counts=json.dumps(counts.tolist()),probabilities=json.dumps(comp['conditional_probability'].tolist()),
                    within=comp['within'],between=comp['between'],between_plugin=comp['between_plugin'],between_bias=comp['between_bias'],total=comp['total'],p_hat=comp['p'],
                    ideal_corrected_RMSE_ratio=np.sqrt(comp['within']/comp['total']) if comp['total']>0 else np.nan,
                    cost_RMSE_ratio=point['proportional_RMSE_ratio'],oracle_RMSE_ratio=point['oracle_RMSE_ratio'],symmetric_setup_RMSE_ratio=symmetric['proportional_RMSE_ratio'],
                    natural_seconds_per_path=natural_cost,weighted_stratum_seconds_per_path=weights@costs,setup_seconds=setup,budget_seconds=budget,
                    mc_variance=point['mc_variance'],proportional_variance=point['proportional_variance'],oracle_variance=point['oracle_variance'],
                    reference_probability=pr[ei],reference_variance=vr[ei],residual_weight=weights[-1] if partition=='first_token' else weights[1],
                    zero_or_all_success_strata=int(np.sum((successes[:,ei]==0)|(successes[:,ei]==counts))))
                for name,values in [('cost_ratio',posterior['proportional_RMSE_ratio']),('optimistic_ratio',optimistic['proportional_RMSE_ratio']),
                                    ('oracle_ratio',posterior['oracle_RMSE_ratio']),('between',posterior['between'])]:
                    for suffix,value in zip(['low','median','high'],np.quantile(values,[.025,.5,.975])):row[name+'_'+suffix]=value
                row['posterior_prob_10pct_gain']=np.mean(posterior['proportional_RMSE_ratio']<=.9)
                tables.append(row)
        for rep in range(plan['repetitions']):
            mc=sorted([(int(m['identity']['label'].rsplit('throughN',1)[1]),m,e) for m,e in raw_natural if m['identity']['block']==rep])
            ns=np.array([n for n,m,e in mc]); ts=np.cumsum([m['metadata']['generation_seconds'] for n,m,e in mc])
            rows=[r for r in old['rows'] if r['rep']==rep and r['anchor']==480 and r['feasible'] and r['method'] not in ['matched_MC','MC']]
            candidates=[]
            for r in rows:
                method=r['method'];groups=plan['partitions']['first_token' if method.startswith('first_token') else 'first_deviation']
                es=[];seconds=0
                for g in groups:
                    selected=[m for label,m in by_label.items() if re.fullmatch(re.escape(method)+f'_rep{rep}_anchor(60|120|240|480)_'+re.escape(g['name']),label)]
                    es.append(np.concatenate([events[m['task_id']] for m in selected]) if selected else np.empty((0,4),bool))
                    seconds+=sum(m['metadata']['generation_seconds'] for m in selected)
                weights=np.array([g['weight'] for g in groups])
                if method=='stratum_mixture_IS':
                    proposal=np.array(plan['importance_proposal']); prob=sum(wt/pj*e.sum(0) for wt,pj,e in zip(weights,proposal,es))/sum(map(len,es))
                else:prob=stratified_estimate(es,weights)['probability']
                np.testing.assert_allclose(prob,r['probability'],atol=1e-14)
                np.testing.assert_allclose(seconds+r['pilot_seconds_charged'],r['variable_seconds'],atol=1e-8)
                candidates.append((method,prob,r['variable_seconds'],r))
                for ei,event in enumerate(EVENT_NAMES):
                    allocation_rows.append(dict(window_id=wid,dataset_id=w['dataset_id'],method=method,rep=rep,event=event,
                        probability=prob[ei],estimated_variance=r['variance'][ei],seconds=r['variable_seconds'],pilot_seconds=r['pilot_seconds_charged'],counts=json.dumps(r['counts']),setup_seconds=setup,aggregation_seconds=r['aggregation_seconds']))
            if (wid,rep) in replay_index:
                rr=replay_index[wid,rep]; groups=plan['partitions']['first_deviation']; weights=[g['weight'] for g in groups]
                es=[np.concatenate([events[oid] for oid in ids]) for ids in rr['selected_object_ids']]
                prob=stratified_estimate(es,weights)['probability']
                seconds=sum(by_id[oid]['metadata']['generation_seconds'] for ids in rr['selected_object_ids'] for oid in ids)+rr['pilot_seconds']
                np.testing.assert_allclose(seconds,rr['variable_seconds'],atol=1e-8)
                candidates.append(('task_E3_batch_replay',prob,seconds,{}))
            for method,prob,seconds,r in candidates:
                endpoint=choose_cost_endpoint(ns,ts,seconds)
                if endpoint is None:continue
                natural=np.concatenate([e for n,m,e in mc[:endpoint+1]]).mean(0)
                for ei,event in enumerate(EVENT_NAMES):
                    observed.append(dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],rep=rep,method=method,event=event,
                        probability=prob[ei],MC_probability=natural[ei],reference=pr[ei],reference_block0=refs[0][1][:,ei].mean(),reference_block1=refs[1][1][:,ei].mean(),
                        squared_error=(prob[ei]-pr[ei])**2,MC_squared_error=(natural[ei]-pr[ei])**2,reference_variance=vr[ei],
                        delta_reference_variance=shared_reference_delta_variance(prob[ei],natural[ei],vr[ei]),seconds=seconds,MC_seconds=ts[endpoint],MC_N=ns[endpoint]))
        checks.append(dict(window_id=wid,objects=len(records),paths=marker['paths'],replications=plan['repetitions'],partition_reconstruction=True,event_probability_reconstruction=True,reference_reconstruction=True))
        save(pending/'window_checkpoints'/f'{wid}.json',dict(status='complete',receipt=receipts[wid],
            mechanism=[r for r in tables if r['window_id']==wid],strata=[r for r in strata_rows if r['window_id']==wid],
            observed=[r for r in observed if r['window_id']==wid],allocations=[r for r in allocation_rows if r['window_id']==wid]))
        print(f'Validated raw H2 {wi+1}/{len(windows)}: {w["dataset_id"]} {w["series_id"]}',flush=True)
    source,summary=summarize_observed(observed)
    mechanism=pd.DataFrame(tables)
    lookup=source.set_index(['window_id','method','event'])
    for i,r in mechanism.iterrows():
        method=METHODS[r.partition][0];o=lookup.loc[(r.window_id,method,r.event)]
        mechanism.loc[i,'observed_RMSE_ratio']=np.sqrt(o.MSE/o.MC_MSE) if o.MC_MSE else np.nan
        mechanism.loc[i,'observed_delta_MSE']=o.MSE-o.MC_MSE
    aggregate=[]
    for (partition,event),part in mechanism.groupby(['partition','event']):
        for dataset,group in [('ALL',part),*list(part.groupby('dataset_id'))]:
            keys=[(wid,partition,event) for wid in group.window_id]
            pool={name:np.mean([posteriors[key][name] for key in keys],axis=0) for name in ['mc_variance','proportional_variance','oracle_variance','optimistic_variance']}
            r=dict(partition=partition,event=event,dataset_id=dataset,windows=len(group),
                point_RMSE_ratio=np.sqrt(group.proportional_variance.mean()/group.mc_variance.mean()) if group.mc_variance.mean()>0 else np.nan,
                within_mean=group.within.mean(),between_mean=group.between.mean(),natural_cost=group.natural_seconds_per_path.mean(),conditional_cost=group.weighted_stratum_seconds_per_path.mean(),
                source_probability_gain_20pct=int((group.posterior_prob_10pct_gain>=.2).sum()))
            for name in ['proportional','oracle','optimistic']:
                ratios=np.sqrt(pool[name+'_variance']/pool['mc_variance'])
                for suffix,val in zip(['low','median','high'],np.quantile(ratios,[.025,.5,.975])): r[name+'_'+suffix]=val
                r[name+'_prob_10pct_gain']=np.mean(ratios<=.9)
            aggregate.append(r)
    aggregate=pd.DataFrame(aggregate)
    csv(pending/'mechanism_sources.csv',mechanism);csv(pending/'strata.csv',strata_rows)
    csv(pending/'potential_by_dataset.csv',aggregate);csv(pending/'observed_repetitions.csv',observed)
    csv(pending/'observed_sources.csv',source);csv(pending/'observed_summary.csv',summary);csv(pending/'measured_allocations.csv',allocation_rows)
    save(pending/'raw_checks.json',checks);save(pending/'raw_receipts.json',receipts)
    save(pending/'manifest.json',dict(status='complete',utc=datetime.now(timezone.utc).isoformat(),wall_seconds=time.perf_counter()-started,cpu_seconds=time.process_time()-cpu,
        windows=len(windows),objects=len(all_objects),paths=total_paths,effective_rng_seeds=len(all_seeds),posterior_draws=draws,observed_futures_read=False,
        source_hashes={str(p.relative_to(ROOT)):digest(p) for p in [Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_b1_mechanism.py']},
        input_hashes={str(p):digest(p) for p in [run/'cohort.json',run/'frozen_config.json',Path(args.sprint)/'offline_v1/H2_replay_allocations.json']},
        notes='Conditional binomial Jeffreys sensitivity; no population inference. P2 pools independent uniform and proportional production, pilots excluded. Cost linearization ignores unknown overhead optimistically; setup charged full to conditional main diagnostic.'))
    save(pending/'complete.json',dict(status='complete',files={p.relative_to(pending).as_posix():digest(p) for p in pending.rglob('*') if p.is_file()}))
    publish_directory(pending,destination)
    print(aggregate[(aggregate.partition=='first_token')&(aggregate.event=='late_mean_downside')].to_string(index=False),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default='result/incremental_campaign_20261126T132759Z')
    parser.add_argument('--sprint',default='result/methodological_sprint_20261203')
    parser.add_argument('--output',required=True);parser.add_argument('--draws',type=int,default=20000)
    run(parser.parse_args())
