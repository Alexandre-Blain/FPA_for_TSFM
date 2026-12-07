"""Post-result diagnostics of frozen models and predeclared synthetic controls.

No refit of a candidate, no threshold tuning, no new inference/simulation.
Extrapolation and influence tables keep every token/source, not a selected win.
"""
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
from analyze_chronos_translation_shape import (checked,check_time,windows,read,training_data,
    context_features,flexible_features,COORDS)
from analyze_chronos_specialization import load,save,csv,finalize
from measure_chronos_replication import checked_reference


def main(root):
    check_time(root);out=root/'diagnostics';out.mkdir(exist_ok=False);start=time.perf_counter()
    checked(root/'review');training=training_data();ftrain=np.concatenate([d['features'] for d in training])
    lo=ftrain.min(0);hi=ftrain.max(0);atomrows=[];source=[];edges=[]
    for cohort in ('P','R'):
        for run,w in windows(cohort):
            check_time(root);directory=root/('analysis_'+cohort)/w['window_id'];checked(directory)
            t,q,v,paths,context,g,labs,receipt=read(cohort,run,w)
            f=flexible_features((v-v[g])/w['context_iqr'],context_features(context,w))
            for support in COORDS:
                with np.load(directory/(support+'_mean_profiles.npz')) as data:
                    mu=data['observed_conditional_mean'];predictions={'AR':data['AR_shift'],'flexible':data['flexible_shift']}
                delta=mu-mu[:,g:g+1];predictions['unchanged']=np.zeros_like(predictions['AR'])
                allstat={}
                for method,prediction in predictions.items():
                    mse=np.mean((delta[0]-prediction)*(delta[1]-prediction),axis=1)
                    matrix=[]
                    for b in (0,1):
                        with np.load(directory/(support+'_'+method+'_U'+str(b)+'.npz')) as data:matrix.append(data['matrix'])
                    ed=np.mean([2*m[:,g]-np.diag(m)-m[g,g] for m in matrix],axis=0)
                    allstat[method]=(mse,ed)
                for i,token in enumerate(t):
                    row=dict(cohort=cohort,window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],
                        support=support,token=int(token),q=q[i],J_IQR=(v[i]-v[g])/w['context_iqr'],
                        feature_outside_R_training_box=bool(np.any((f[i]<lo)|(f[i]>hi))),
                        standardized_R_feature_absmax=float(np.max(abs(f[i])/np.maximum(np.max(abs(ftrain),axis=0),1e-12))),
                        max_abs_flexible_shift_IQR=float(abs(predictions['flexible'][i]).max()))
                    for method,(mse,ed) in allstat.items():
                        row[method+'_mean_MSE_signed']=mse[i];row[method+'_q_mean_MSE']=q[i]*mse[i]
                        row[method+'_ED_greedy']=ed[i];row[method+'_q_ED_greedy']=q[i]*ed[i]
                    atomrows.append(row)
                source.append(dict(cohort=cohort,window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],
                    support=support,flexible_vs_unchanged_MSE_delta=float(q@(allstat['flexible'][0]-allstat['unchanged'][0])),
                    flexible_vs_unchanged_ED_delta=float(q@(allstat['flexible'][1]-allstat['unchanged'][1])),
                    out_of_R_box_qmass=float(q[np.any((f<lo)|(f>hi),axis=1)].sum()),
                    caveat='Post-result influence diagnostic; no retraining/clipping or claim of prospectively validated regime. R out-of-box flag uses all-R box, descriptive only.'))
            if w['window_id']=='66d4c85877b852409ada5f3729c51c4cc1016152a3e96aa8fa6678147871dbe4':
                d,marker,query,tokens,weights,arrays,labels=checked_reference(run,w)
                for b in (0,1):
                    for i,token in enumerate(tokens):
                        tok=arrays[b]['tokens'][labels[b]==i][:,1:23]
                        edges.append(dict(window_id=w['window_id'],series_id=w['series_id'],block=b,token=int(token),q=q[i],
                            context_iqr=w['context_iqr'],N=len(tok),edge4095_coordinates=int((tok==4095).sum()),
                            edge4095_paths=int((tok==4095).any(1).sum()),
                            edge4095_horizons=';'.join(map(str,np.flatnonzero((tok==4095).any(0))+1)),
                            max_numeric_path=float(arrays[b]['values'][labels[b]==i][:,1:23].max())))
    csv(out/'frozen_translation_token_influence.csv',atomrows);csv(out/'frozen_translation_source_regimes.csv',source)
    csv(out/'london_all_tokens_edge_audit.csv',edges)
    # Predeclared moment diagnostics were saved for every original simulation;
    # no new alternatives or favorable amplitudes are selected here.
    receipt=load(root/'synthetic_power/receipt.json');wid=receipt['window_id']
    null=pd.read_csv(root/'calibration_P'/(wid+'_gaussian')/'null_draws.csv');power=[]
    metrics=['variance_cross_squared','covariance_cross_frob_squared','variance_cross_normalized','covariance_cross_normalized']
    for scenario in receipt['scenarios']:
        family=scenario['family'];amp=scenario['amplitude'];data=pd.read_csv(root/'synthetic_power'/(family+'_'+str(amp)+'.csv'))
        for support in COORDS:
            for metric in metrics:
                key=support+'_'+metric;threshold=float(np.quantile(null[key],.975));n=len(data);success=int((data[key]>threshold).sum())
                p=success/n;z=1.96;c=(p+z*z/(2*n))/(1+z*z/n);radius=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
                power.append(dict(family=family,amplitude=amp,support=support,metric=metric,repetitions=n,
                    exceedances=success,rate=p,Wilson_low=c-radius,Wilson_high=c+radius,null_q975=threshold,
                    statistic_mean=data[key].mean(),scope='Secondary predeclared diagnostic; fixed known-model scenario only, no real-law Type I guarantee'))
    csv(out/'known_model_moment_typeI_power.csv',power)
    save(out/'receipt.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),seconds=time.perf_counter()-start,
        classification='Post-result explanatory audit of fixed translations and predeclared diagnostics; no new model, new simulated scenarios, candidate, thresholds or primary gate',
        token_rows=len(atomrows),source_rows=len(source),london_token_block_rows=len(edges),
        inherited_scientific_bug_confirmed=False))
    finalize(out);print('DIAGNOSTICS_COMPLETE',len(atomrows),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    main(p.parse_args().root.resolve())
