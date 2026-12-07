"""Bounded offline known-model power sizing, no new model draws or dependencies."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
from pathlib import Path
import sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from chronos_shape_power import (SCENARIOS,PRIMARY,scenario_parameters,draw,statistics,seed_rng)
from analyze_chronos_translation_shape import windows,read,normalize,COORDS,checked,check_time
from analyze_chronos_specialization import load,save,csv,sha,finalize
from results_io import publish_directory

SEED=2026120790
OLD=ROOT/'result/translation_shape_20261207T102337Z'


def preparation(root):
    check_time(root);out=root/'profiles';out.mkdir(exist_ok=False)
    prior=pd.read_csv(OLD/'inventory/input_inventory.csv');first=prior[prior.cohort=='P'].iloc[:2]
    choices=windows('P')[:2];rows=[];bench=[];truth=[]
    for ci,(run,w) in enumerate(choices):
        assert w['window_id']==first.iloc[ci].window_id
        t,q,v,paths,context,g,labs,receipt=read('P',run,w)
        z=normalize(paths,context,w['context_iqr'],COORDS['strict22'])
        sd=np.sqrt(q@z.var(2,ddof=1).mean(0))
        np.savez_compressed(out/(str(ci)+'.npz'),tokens=t,q=q,decoded_values=v,sd=sd,greedy=g,iqr=w['context_iqr'])
        rows.append(dict(context_index=ci,window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],
            iqr=w['context_iqr'],tokens=len(q),q_effective_number=1/(q@q),greedy_token=int(t[g]),greedy_q=q[g],
            source_reference=str((run/'reference'/w['window_id']).relative_to(ROOT)),
            source_reference_complete_sha256=sha(run/'reference'/w['window_id']/'complete.json'),object_ids=';'.join(receipt['object_ids'])))
        for family,amplitude in SCENARIOS:
            p=scenario_parameters(v,q,g,sd,w['context_iqr'],family,amplitude)
            delta=p['covariance']-p['covariance'][g]
            var=np.diagonal(p['covariance'],axis1=1,axis2=2);dv=var-var[g]
            meanvar=float(q@var.mean(1));d=len(sd)
            truth.append(dict(context_index=ci,family=family,amplitude=amplitude,
                true_covariance_cross_normalized=float(np.einsum('k,kij,kij->',q,delta,delta)/d**2/meanvar**2),
                true_variance_cross_normalized=float(np.einsum('k,kh,kh->',q,dv,dv)/d/meanvar**2),
                true_mean_within_variance=meanvar,min_rho=float(p['rho'].min()),max_rho=float(p['rho'].max()),
                min_t_probability=float(p['t_probability'].min()),max_t_probability=float(p['t_probability'].max())))
        p=scenario_parameters(v,q,g,sd,w['context_iqr'],'validation_null',0.)
        for n in (32,64,128):
            seconds=[]
            for rep in range(3):
                x=draw(seed_rng(SEED,ci,n,99,rep),n,p,sd);start=time.perf_counter()
                statistics(x,q,g);seconds.append(time.perf_counter()-start)
            bench.append(dict(context_index=ci,N=n,median_seconds=float(np.median(seconds)),max_seconds=max(seconds),repeats=3))
    csv(out/'context_inventory.csv',rows);csv(out/'known_population_moments.csv',truth);csv(out/'microbenchmark.csv',bench)
    finalize(out)
    maxcost=sum(max(x['max_seconds'] for x in bench if x['N']==n) for n in (32,64,128))*2
    remaining=(datetime.fromisoformat(load(root/'sprint_plan.json')['new_science_stop_utc'])-datetime.now(timezone.utc)).total_seconds()-180
    choices=[(799,399),(399,199),(199,99)]
    available=min(remaining,load(root/'sprint_plan.json')['offline_seconds_ceiling']-180)
    candidates=[(a,b) for a,b in choices if maxcost*(a+7*b)*1.3<available*.85]
    if not candidates:raise RuntimeError('No balanced minimum simulation grid fits measured budget')
    cal,reps=candidates[0]
    protocol=dict(schema='chronos_shape_power_sizing_v1',frozen_utc=datetime.now(timezone.utc).isoformat(),seed=SEED,
        contexts=rows,selection='First TWO P12 contexts in existing input manifest order, not selected by effect; London T001134 and Electricity T000268.',
        source_sprint=str(OLD.relative_to(ROOT)),source_protocol_sha256=sha(OLD/'analysis_protocol.json'),
        profile_manifest_sha256=sha(out/'complete.json'),N=[32,64,128],cell_order=[dict(context_index=c,N=n) for n in (128,64,32) for c in (0,1)],
        calibration_repetitions=cal,evaluation_repetitions_per_scenario=reps,scenarios=[dict(family=f,amplitude=a) for f,a in SCENARIOS],
        estimator='Same signed centered U full-q50 B, strict22 only; fit center on A/eval B then reverse; average directions inside each replicate. No cross-product of mutually centered blocks.',
        law='Common Gaussian AR1 rho0.7 with fixed context-derived marginal profile, known token-specific translation. Same prior graded scale/covariance/t5 alternatives; covariance alternative preserves marginal variances, t5 radial mixture preserves first two moments.',
        nuisance='Context sd profile estimated once from original saved P12 paths; treated as fixed known law during sizing, no guarantee over nuisance estimation or true Chronos law. Actual original q/decoded values/greedy used.',
        primary_metrics=list(PRIMARY),alpha=.025,decision='One-sided independent Monte Carlo rank test p=(1+#null>=stat)/(M+1). Separate energy, covariance and variance tests; fixed Bonferroni any-of-three at alpha/3, never select best diagnostic after outcomes.',
        gate='Operational 80% target is inherited recommendation, not universal scientific threshold. At N128 report every predeclared alternative separately. Wilson upper<0.8: demonstrated shortfall under that scenario. Point<0.8 with CI crossing: insufficient MC precision, no claim of success. All diagnostics prospective calibration law only; favorable power does not authorize collection.',
        precision='95% Wilson intervals conditional on one independent calibration sample; exact-binomial order-statistic interval for population null quantile. Calibration-threshold uncertainty separate, not included in Wilson. Null-validation uses independent RNG stream.',
        randomization='SeedSequence [seed,context_index,N,family_index,rep]; calibration family0, validation/alternatives1..7, microbenchmark99. Full vectors independent across paths/blocks; no resampling finite model draws.',
        cost_forecast_seconds=maxcost*(cal+7*reps),microbenchmark_safety_factor=1.3,
        scope='No new Chronos paths, inference, training, dependency change or Git writes. No observed effects examined when choosing repetitions. No standardized/late8/partition search in this sizing follow-up.')
    save(root/'power_protocol.json',protocol)
    print('FROZEN_REPETITIONS',cal,reps,'FORECAST_SECONDS',protocol['cost_forecast_seconds'],flush=True)


def collect(root):
    protocol=load(root/'power_protocol.json');checked(root/'profiles')
    for cell in protocol['cell_order']:
        check_time(root);ci=cell['context_index'];n=cell['N'];out=root/'cells'/f'context{ci}_N{n}'
        if out.exists():checked(out);continue
        pending=out.with_name(out.name+'.pending');pending.mkdir(parents=True,exist_ok=False)
        with np.load(root/'profiles'/(str(ci)+'.npz')) as data:
            q=data['q'];v=data['decoded_values'];sd=data['sd'];g=int(data['greedy']);iqr=float(data['iqr'])
        scopes=[('calibration_null',0.,protocol['calibration_repetitions'])]+[(f,a,protocol['evaluation_repetitions_per_scenario']) for f,a in SCENARIOS]
        receipts=[]
        for fi,(family,amplitude,reps) in enumerate(scopes):
            start=time.perf_counter();p=scenario_parameters(v,q,g,sd,iqr,family,amplitude);rows=[]
            for rep in range(reps):
                check_time(root);rng=seed_rng(protocol['seed'],ci,n,fi,rep)
                x=draw(rng,n,p,sd)
                rows.append(dict(context_index=ci,N=n,family=family,amplitude=amplitude,repetition=rep,**statistics(x,q,g)))
                if (rep+1)%50==0:
                    csv(pending/(str(fi)+'.partial.csv'),rows)
                    print('POWER',ci,n,fi,rep+1,'SECONDS',round(time.perf_counter()-start,2),flush=True)
            csv(pending/(str(fi)+'_'+family+'_'+str(amplitude)+'.csv'),rows)
            (pending/(str(fi)+'.partial.csv')).unlink(missing_ok=True)
            receipts.append(dict(family=family,amplitude=amplitude,family_index=fi,repeats=reps,seconds=time.perf_counter()-start))
        save(pending/'receipt.json',dict(context_index=ci,N=n,scopes=receipts,protocol_sha256=sha(root/'power_protocol.json')))
        finalize(pending);publish_directory(pending,out)
        print('FINALIZED_CELL',ci,n,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('stage',choices=['prepare','collect'])
    a=p.parse_args();root=a.root.resolve()
    if not root.is_relative_to(ROOT/'result') or (root/'complete.json').exists():raise ValueError('Fresh local bounded root required')
    (preparation if a.stage=='prepare' else collect)(root)
