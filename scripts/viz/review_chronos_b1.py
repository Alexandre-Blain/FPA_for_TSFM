"""Offline sensitivity, gate evidence and figures from finalized B1 diagnostics."""
from __future__ import annotations

import argparse
from itertools import combinations
from pathlib import Path
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from chronos_b1_mechanism import cost_potential, clopper_pearson
from benchmark_chronos_methodological import load, save, digest, csv
from results_io import publish_directory


def review(args):
    start=time.perf_counter();cpu=time.process_time()
    source=Path(args.offline);destination=Path(args.output)
    if destination.exists():raise FileExistsError(destination)
    marker=load(source/'complete.json')
    assert marker['status']=='complete'
    for name,value in marker['files'].items():
        if digest(source/name)!=value:raise ValueError('Finalized diagnostic changed: '+name)
    out=destination.with_name(destination.name+'.pending');out.mkdir(parents=True,exist_ok=False)
    mechanism=pd.read_csv(source/'mechanism_sources.csv'); strata=pd.read_csv(source/'strata.csv')
    estimates=pd.read_csv(source/'observed_repetitions.csv');alloc=pd.read_csv(source/'measured_allocations.csv')
    scores=pd.read_csv(source/'observed_sources.csv');potential=pd.read_csv(source/'potential_by_dataset.csv')
    e3=scores[scores.event.eq('late_mean_downside')&scores.method.eq('first_token_proportional')].copy()
    rng=np.random.default_rng(2026120311)
    # Source-level sensitivity; reference covariance is preserved by pairing.
    intervals=[];leave=[];references=[];theory=[];replications=[];reference_uncertainty=[]
    extended=pd.concat([scores,scores.groupby(['window_id','dataset_id','method'],as_index=False).agg(
        MSE=('MSE','mean'),MC_MSE=('MC_MSE','mean'),seconds=('seconds','mean'),MC_seconds=('MC_seconds','mean'),
        reference_variance=('reference_variance','mean'),delta_reference_variance=('delta_reference_variance','mean'),repetitions=('repetitions','first')).assign(event='ALL4')])
    for (method,event),part in extended.groupby(['method','event']):
        for dataset,g in [('ALL',part),*list(part.groupby('dataset_id'))]:
            a=g.MSE.to_numpy();b=g.MC_MSE.to_numpy();ds=g.dataset_id.to_numpy()
            bs=[]
            for _ in range(5000):
                # Dataset blocks FIXED: resample original IDs within each dataset.
                ix=np.concatenate([rng.choice(np.flatnonzero(ds==d),np.sum(ds==d),replace=True) for d in np.unique(ds)])
                bs.append(np.mean(a[ix]-b[ix]))
            intervals.append(dict(method=method,event=event,dataset_id=dataset,windows=len(g),RMSE=np.sqrt(a.mean()),MC_RMSE=np.sqrt(b.mean()),
                RMSE_ratio=np.sqrt(a.mean()/b.mean()) if b.mean() else np.nan,delta_MSE=np.mean(a-b),CI95_low=np.quantile(bs,.025),CI95_high=np.quantile(bs,.975),
                CI_unit='source bootstrap within fixed dataset blocks; fixed saved references/MC pools/pilots; descriptive',
                fraction_source_cost_match=np.mean((g.MC_seconds/g.seconds).between(.8,1.25)),
                seconds=g.seconds.mean(),MC_seconds=g.MC_seconds.mean()))
    for n in [1,2]:
        for excluded in combinations(range(len(e3)),n):
            g=e3.drop(e3.index[list(excluded)])
            leave.append(dict(n_removed=n,removed_window_ids=';'.join(e3.iloc[list(excluded)].window_id),
                removed_datasets=';'.join(e3.iloc[list(excluded)].dataset_id),
                RMSE_ratio=np.sqrt(g.MSE.mean()/g.MC_MSE.mean()),delta_MSE=(g.MSE-g.MC_MSE).mean()))
    for (method,event),g in estimates.groupby(['method','event']):
        for ref in ['reference','reference_block0','reference_block1']:
            z=g.copy();z['a']=(z.probability-z[ref])**2;z['b']=(z.MC_probability-z[ref])**2
            by=z.groupby(['window_id','dataset_id'],as_index=False)[['a','b']].mean()
            for dataset,part in [('ALL',by),*list(by.groupby('dataset_id'))]:
                references.append(dict(method=method,event=event,reference=ref,dataset_id=dataset,
                    RMSE=np.sqrt(part.a.mean()),MC_RMSE=np.sqrt(part.b.mean()),RMSE_ratio=np.sqrt(part.a.mean()/part.b.mean()) if part.b.mean() else np.nan))
        for wid,part in g.groupby('window_id'):
            rp=float(part.reference.iloc[0]); nref=2000; kref=int(round(rp*nref))
            lo,hi=clopper_pearson(kref,nref)
            vmax=.25 if lo<=.5<=hi else max(lo*(1-lo),hi*(1-hi))
            diff=part.probability.mean()-part.MC_probability.mean()
            reference_uncertainty.append(dict(method=method,event=event,window_id=wid,dataset_id=part.dataset_id.iloc[0],
                reference_probability=rp,reference_CP95_low=lo,reference_CP95_high=hi,
                mean_production_difference=diff,
                reference_delta_variance=4*diff**2*part.reference_variance.iloc[0],
                reference_delta_variance_at_CP_max=4*diff**2*vmax/nref,
                note='Shared reference covariance exact conditional on production. CP maximum is sensitivity, not complete CI.'))
            if len(part)<2:continue
            replications.append(dict(method=method,event=event,window_id=wid,dataset_id=part.dataset_id.iloc[0],repetitions=len(part),
                method_rep_variance=part.probability.var(ddof=1),MC_rep_variance=part.MC_probability.var(ddof=1),
                mean_method_minus_MC=part.probability.mean()-part.MC_probability.mean(),
                reference_contribution_variance_of_mean_delta=4*(part.probability.mean()-part.MC_probability.mean())**2*part.reference_variance.iloc[0]))
    for (partition,event),g in mechanism.groupby(['partition','event']):
        method='first_token_proportional' if partition=='first_token' else 'first_deviation_proportional'
        a=alloc[alloc.method.eq(method)&alloc.event.eq(event)]
        b=estimates[estimates.method.eq(method)&estimates.event.eq(event)]
        z=b.merge(a[['window_id','rep','estimated_variance']],on=['window_id','rep']).merge(g[['window_id','total']],on='window_id')
        z['expected_MSE']=z.estimated_variance+z.reference_variance
        z['expected_MC_MSE']=z.total/z.MC_N+z.reference_variance
        by=z.groupby(['window_id','dataset_id'],as_index=False).agg(observed_MSE=('squared_error','mean'),observed_MC_MSE=('MC_squared_error','mean'),
             expected_MSE=('expected_MSE','mean'),expected_MC_MSE=('expected_MC_MSE','mean'),reference_variance=('reference_variance','mean'))
        for dataset,part in [('ALL',by),*list(by.groupby('dataset_id'))]:
            theory.append(dict(partition=partition,event=event,dataset_id=dataset,windows=len(part),
                observed_MSE=part.observed_MSE.mean(),observed_MC_MSE=part.observed_MC_MSE.mean(),
                expected_MSE=part.expected_MSE.mean(),expected_MC_MSE=part.expected_MC_MSE.mean(),reference_variance=part.reference_variance.mean(),
                predicted_RMSE_ratio=np.sqrt(part.expected_MSE.mean()/part.expected_MC_MSE.mean()) if part.expected_MC_MSE.mean()>0 else np.nan,
                observed_RMSE_ratio=np.sqrt(part.observed_MSE.mean()/part.observed_MC_MSE.mean()) if part.observed_MC_MSE.mean()>0 else np.nan))
    # Rebuild uncertainty directly from sufficient statistics; prior robustness.
    prior_rows=[];boundaries=[]
    for prior in [.1,.5,1.]:
        pools={}
        for (partition,event,wid),s in strata.groupby(['partition','event','window_id'],sort=True):
            if event!='late_mean_downside':continue
            s=s.sort_values('name');m=mechanism[(mechanism.window_id==wid)&(mechanism.partition==partition)&(mechanism.event==event)].iloc[0]
            ps=rng.beta(s.successes.to_numpy()+prior,(s.N-s.successes).to_numpy()+prior,size=(20000,len(s)))
            p=cost_potential(ps,s.weight,s.seconds_per_path,m.natural_seconds_per_path,m.budget_seconds,0,0)
            pools[partition,wid]=(p['proportional_variance'],p['mc_variance'],p['oracle_variance'])
            if prior==.5:
                for _,r in s.iterrows():
                    # Individual exact binomial boundary, NOT simultaneous.
                    lo,hi=clopper_pearson(r.successes,r.N)
                    boundaries.append(dict(window_id=wid,partition=partition,stratum=r['name'],N=r.N,successes=r.successes,weight=r.weight,CP95_low=lo,CP95_high=hi))
        for partition in ['first_token','first_deviation']:
            m=mechanism[mechanism.partition.eq(partition)&mechanism.event.eq('late_mean_downside')]
            for dataset,g in [('ALL',m),*list(m.groupby('dataset_id'))]:
                vals=np.mean([pools[partition,wid] for wid in g.window_id],axis=0)
                ratio=np.sqrt(vals[0]/vals[1]);oracle=np.sqrt(vals[2]/vals[1])
                prior_rows.append(dict(prior=prior,partition=partition,dataset_id=dataset,optimistic_ratio_low=np.quantile(ratio,.025),
                    optimistic_ratio_median=np.median(ratio),optimistic_ratio_high=np.quantile(ratio,.975),prob_10pct=np.mean(ratio<=.9),oracle_ratio_low=np.quantile(oracle,.025),oracle_ratio_median=np.median(oracle)))
    # Timing-only and context/policy-only proxy measurements, no future targets.
    proxies=[]
    for _,m in mechanism[mechanism.partition.eq('first_token')&mechanism.event.eq('late_mean_downside')].iterrows():
        forks=load(Path(args.run)/'H2'/m.window_id/'forks.json');f=forks[0]
        proxies.append(dict(window_id=m.window_id,dataset_id=m.dataset_id,cost_RMSE_ratio=m.cost_RMSE_ratio,
            cost_ratio_low=m.cost_ratio_low,posterior_prob_gain=m.posterior_prob_10pct_gain,entropy_q50=f['entropy_q50'],
            residual_weight=m.residual_weight,between_fraction=m['between']/m['total'] if m['total']>0 else np.nan))
    proxy=pd.DataFrame(proxies);correlations=[]
    for feature in ['entropy_q50','residual_weight']:
        g=proxy[[feature,'between_fraction']].dropna()
        corr=np.corrcoef(g[feature].rank(method='average'),g.between_fraction.rank(method='average'))[0,1]
        correlations.append(dict(feature=feature,spearman_rho=corr,N=len(g),note='Retrospective association; no p-value, no validated screener'))
    csv(out/'observed_intervals.csv',intervals);csv(out/'leave_one_two.csv',leave);csv(out/'reference_sensitivity.csv',references)
    csv(out/'reference_uncertainty.csv',reference_uncertainty)
    csv(out/'replication_variances.csv',replications);csv(out/'theory_vs_observed.csv',theory);csv(out/'prior_sensitivity.csv',prior_rows)
    csv(out/'boundary_intervals.csv',boundaries);csv(out/'screening_proxies.csv',proxy);csv(out/'proxy_correlations.csv',correlations)
    variance_summary=[]
    for (partition,event),g in mechanism.groupby(['partition','event']):
        variance_summary.append(dict(partition=partition,event=event,windows=len(g),within=g.within.mean(),between=g.between.mean(),
            between_plugin=g.between_plugin.mean(),between_bias=g.between_bias.mean(),total=g.total.mean(),
            negative_between=int((g.between<0).sum()),zero_total=int((g.total==0).sum()),
            ideal_equal_path_RMSE_ratio=np.sqrt(g.within.mean()/g.total.mean()) if g.total.mean()>0 else np.nan,
            weighted_unit_cost_ratio=(g.weighted_stratum_seconds_per_path/g.natural_seconds_per_path).mean(),
            estimated_variance_ratio_at_equal_path_and_cost_note='ratio of source-averaged variance components, not average source ratio'))
    csv(out/'variance_summary.csv',variance_summary)
    allocation_gaps=[]
    group_names={}
    for (wid,partition),g in strata.groupby(['window_id','partition']):
        # Preserve the frozen plan's actual order for its count vector.
        plan=load(Path(args.run)/'H2'/wid/'allocation_plan.json')
        group_names[wid,partition]=[s['name'] for s in plan['partitions'][partition]]
    for _,a in alloc.iterrows():
        if a['method']=='stratum_mixture_IS':continue
        partition='first_token' if a['method']=='first_token_proportional' else 'first_deviation'
        s=strata[(strata.window_id==a.window_id)&(strata.partition==partition)&(strata.event==a.event)].set_index('name').loc[group_names[a.window_id,partition]]
        w=s.weight.to_numpy();p=s.p_hat.to_numpy();v=p*(1-p)*s.N.to_numpy()/(s.N.to_numpy()-1)
        n=np.array(json.loads(a.counts));c=s.seconds_per_path.to_numpy();N=n.sum()
        actual=np.sum(w*w*v/n);ideal=w@v/N;cost=np.dot(n,c)
        oracle=(w@np.sqrt(v*c))**2/cost
        allocation_gaps.append(dict(window_id=a.window_id,dataset_id=a.dataset_id,method=a['method'],event=a.event,rep=a.rep,
            actual_count_variance=actual,ideal_proportional_at_same_N=ideal,
            allocation_variance_ratio=actual/ideal if ideal>0 else np.nan,oracle_at_linear_generation_cost=oracle,
            measured_generation_seconds=a.seconds-a.pilot_seconds,linear_generation_seconds=cost,pilot_seconds=a.pilot_seconds,
            strata_at_minimum_count=int((n==2).sum()),strata_ideal_below_minimum=int((w*N<2).sum()),
            note='Pooled stratum variance diagnostic, not independent validation; batch/setup effects reside in measured unit costs.'))
    csv(out/'allocation_gaps.csv',allocation_gaps)
    dataset_sensitivity=[]
    for (method,event),g in extended.groupby(['method','event']):
        for dataset,part in g.groupby('dataset_id'):
            remaining=g[~g.dataset_id.eq(dataset)]
            dataset_sensitivity.append(dict(method=method,event=event,dataset_id=dataset,windows=len(part),
                contribution_to_pooled_delta_MSE=(part.MSE-part.MC_MSE).sum()/len(g),
                delta_MSE=part.MSE.mean()-part.MC_MSE.mean(),
                pooled_RMSE_ratio_without_dataset=np.sqrt(remaining.MSE.mean()/remaining.MC_MSE.mean()) if remaining.MC_MSE.mean()>0 else np.nan))
    csv(out/'dataset_contributions.csv',dataset_sensitivity)
    # Figures are standard exportable scientific plots.
    names={'monash_london_smart_meters':'London','monash_electricity_hourly':'Electricity','monash_weather':'Weather','monash_traffic':'Traffic'}
    ds=[d for d in potential.dataset_id.unique() if d!='ALL']
    fig,ax=plt.subplots(figsize=(8,4.7))
    p=potential[potential.partition.eq('first_token')&potential.event.eq('late_mean_downside')]
    for i,d in enumerate(ds):
        r=p[p.dataset_id.eq(d)].iloc[0];o=next(r for r in intervals if r['method']=='first_token_proportional' and r['event']=='late_mean_downside' and r['dataset_id']==d)
        ax.errorbar(i-.12,r.proportional_median,yerr=[[r.proportional_median-r.proportional_low],[r.proportional_high-r.proportional_median]],fmt='o',color='#2166ac',capsize=3)
        ax.scatter(i+.12,o['RMSE_ratio'],marker='x',s=70,color='#b2182b')
    ax.axhline(1,color='gray',lw=1);ax.axhline(.9,color='black',ls='--',lw=1)
    ax.set_xticks(range(len(ds)),[names.get(d,d) for d in ds]);ax.set_ylabel('P1 / natural MC RMSE ratio')
    ax.set_title('E3: cost-adjusted mechanism and historical realized error')
    ax.plot([],[],color='#2166ac',marker='o',ls='',label='Expected: conditional 95% diagnostic interval')
    ax.plot([],[],color='#b2182b',marker='x',ls='',label='Historical realized RMSE (retrospective costs)')
    ax.legend(loc='lower left',fontsize=8);fig.tight_layout();fig.savefig(out/'cost_mechanism.png',dpi=180);fig.savefig(out/'cost_mechanism.pdf');plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(10,4))
    g=mechanism[mechanism.partition.eq('first_token')]
    for i,event in enumerate(g.event.unique()):
        s=g[g.event.eq(event)]
        fraction=s.between/s.total.replace(0,np.nan)
        axes[0].scatter(np.full(len(s),i),fraction,s=17,alpha=.7)
    axes[0].axhline(0,color='gray',lw=1);axes[0].axhline(.19,color='black',ls='--',lw=1)
    axes[0].set_xticks(range(4),['E1','E2','E3','E4']);axes[0].set_ylabel('Unbiased between / total variance')
    axes[0].set_title('P1 removes little measured event variance')
    axes[1].hist(pd.DataFrame(leave).query('n_removed == 2').RMSE_ratio,bins=24,color='#2166ac')
    axes[1].axvline(.9,color='black',ls='--');axes[1].axvline(1,color='gray');axes[1].set_xlabel('Realized E3 RMSE ratio after deleting any two IDs')
    axes[1].set_ylabel('Number of deletion pairs');axes[1].set_title('Sensitivity, not independent validation')
    fig.tight_layout();fig.savefig(out/'variance_and_deletions.png',dpi=180);fig.savefig(out/'variance_and_deletions.pdf');plt.close(fig)
    save(out/'manifest.json',dict(status='complete',wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu,
        input_complete_sha256=digest(source/'complete.json'),source_sha256=digest(Path(__file__)),bootstrap_repeats=5000,posterior_draws_per_source=20000,
        limitations='Source bootstrap conditional on four fixed dataset blocks and fixed references; posterior diagnostics conditional on saved strata and fixed costs; neither is confirmatory inference.'))
    save(out/'complete.json',dict(status='complete',files={p.name:digest(p) for p in out.iterdir() if p.is_file()}));publish_directory(out,destination)
    print(pd.DataFrame(intervals).query("event == 'late_mean_downside' and method == 'first_token_proportional'").to_string(index=False),flush=True)
    print(pd.DataFrame(prior_rows).query("partition == 'first_token'").to_string(index=False),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--offline',required=True);p.add_argument('--output',required=True)
    p.add_argument('--run',default='result/incremental_campaign_20261126T132759Z')
    review(p.parse_args())
