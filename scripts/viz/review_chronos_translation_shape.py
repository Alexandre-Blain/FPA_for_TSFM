"""Review only atomically finalized offline translation/shape checkpoints."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from analyze_chronos_translation_shape import checked,check_time,POLICIES
from analyze_chronos_specialization import load,save,csv,sha,finalize


def contexts(root,cohort):
    out=root/('analysis_'+cohort);checked(out)
    return [p for p in out.iterdir() if p.is_dir() and not p.name.startswith('.') and (p/'complete.json').exists()]


def balanced(frame,columns):
    return frame.groupby('dataset_id')[columns].mean().mean()


def interval(frame,columns,repeats=1999):
    rng=np.random.default_rng(2026120730);draws=[]
    for _,f in frame.groupby('dataset_id'):
        z=f[columns].to_numpy(float);ix=rng.integers(len(z),size=(repeats,len(z)))
        draws.append(np.mean(z[ix],axis=1))
    draws=np.mean(draws,axis=0)
    finite=np.isfinite(draws).any(0);result=np.full((2,len(columns)),np.nan)
    result[:,finite]=np.nanquantile(draws[:,finite],[.025,.975],axis=0)
    return result


def quantiles(x):
    x=np.asarray(x,float);x=x[np.isfinite(x)];n=len(x)
    if not n:return dict(repetitions=0)
    v=np.sort(x);p=.975;rank=n*p;radius=1.96*np.sqrt(n*p*(1-p))
    lower=max(0,int(np.floor(rank-radius))-1);upper=min(n-1,int(np.ceil(rank+radius)))
    a=np.quantile(x,[.025,.5,.95,.975])
    return dict(repetitions=n,q025=a[0],median=a[1],q95=a[2],q975=a[3],mean=float(x.mean()),
        sd=float(x.std(ddof=1)),q975_MC_rank_low=lower+1,q975_MC_rank_high=upper+1,
        q975_MC_value_low=v[lower],q975_MC_value_high=v[upper],
        tail_probability_MC_SE=float(np.sqrt(.975*.025/n)))


def empirical_gate(table,cohort,support,calibration,metric):
    frame=table[(table.cohort==cohort)&(table.support==support)&(table.calibration==calibration)&
                (table.metric==metric)&table.family.isin(['pooled','greedy'])]
    expected=2 if cohort=='P' else 1
    return len(frame)==expected and bool((frame.observed>frame.q975).all())


def retention_reportable(table,cohort,support,method,policy):
    calibration='common_law' if method=='centered' else 'location_scale_common_shape'
    prefix='center_' if method=='centered' else 'standard_'
    full=empirical_gate(table,cohort,support,calibration,prefix+'B')
    group=empirical_gate(table,cohort,support,calibration,prefix+'B_'+policy)
    return full,group,full and group


def main(root,output_label='review'):
    if output_label not in ('review','review_v2'):raise ValueError('Dedicated review output required')
    check_time(root,closure=True);start=time.perf_counter();out=root/output_label
    if out.exists():raise FileExistsError(out)
    out.mkdir();cohorts=[c for c in ('P','R') if (root/('analysis_'+c)/'complete.json').exists()]
    if 'P' not in cohorts:raise RuntimeError('No finalized primary analysis')
    names=['methods','mean_error_profiles','partitions','moment_diagnostics','same_token_pair_controls',
           'matched_half_size_real','token_diagnostics','standardization_floor_sensitivity','historical_parity']
    tables={}
    for name in names:
        frames=[]
        for cohort in cohorts:
            for d in contexts(root,cohort):
                checked(d);frames.append(pd.read_csv(d/(name+'.csv')))
        tables[name]=pd.concat(frames,ignore_index=True);tables[name].to_csv(out/('per_source_'+name+'.csv'),index=False)
    methods=tables['methods'];parts=tables['partitions'];moments=tables['moment_diagnostics']
    method_index=methods.set_index(['cohort','window_id','support','method'])
    moment_index=moments.set_index(['cohort','window_id','support'])
    null_tables={};cal_summary=[];panel_cal=[]
    # All simulated draws are preserved separately; review CSVs are compact.
    for cohort in cohorts:
        for calibration,directory in [('common_law',root/('calibration_'+cohort)),
                                       ('location_scale_common_shape',root/('standard_null_'+cohort))]:
            if not (directory/'complete.json').exists():continue
            checked(directory)
            for d in directory.iterdir():
                if not d.is_dir() or d.name.startswith('.') or not(d/'complete.json').exists():continue
                checked(d);receipt=load(d/'receipt.json');wid=receipt['window_id'];family=receipt['family']
                draws=pd.read_csv(d/'null_draws.csv');null_tables[(cohort,calibration,wid,family)]=draws
                for support in ('strict22','late8'):
                    raw=method_index.loc[(cohort,wid,support,'unchanged')]
                    center=method_index.loc[(cohort,wid,support,'centered')]
                    standard=method_index.loc[(cohort,wid,support,'standardized')]
                    mo=moment_index.loc[(cohort,wid,support)]
                    metrics={}
                    if calibration=='common_law':
                        for k in ['B','greedy_ED']+['B_'+p for p in POLICIES]:
                            metrics['center_'+k]=(float(center[k])/raw['T'],draws[support+'_center_'+k].to_numpy()/raw['T'],'fraction_raw_total')
                        for p in ('numeric_quantile','numeric_dp'):
                            name='center_delta_'+p+'_vs_top'
                            metrics[name]=((center['B_'+p]-center['B_prob_top'])/raw['T'],
                                (draws[support+'_center_B_'+p]-draws[support+'_center_B_prob_top']).to_numpy()/raw['T'],'fraction_raw_total')
                        for name in ['covariance_cross_frob_squared','variance_cross_squared','covariance_cross_normalized','variance_cross_normalized','absolute_sd_difference']:
                            metrics[name]=(float(mo[name]),draws[support+'_'+name].to_numpy(),'moment_diagnostic')
                    for k in ['B','greedy_ED']+['B_'+p for p in POLICIES]:
                        metrics['standard_'+k]=(float(standard[k])/standard['T'],
                            draws[support+'_standard_'+k].to_numpy()/standard['T'],'fraction_standardized_total')
                    for metric,(observed,values,scale) in metrics.items():
                        info=dict(cohort=cohort,window_id=wid,dataset_id=raw.dataset_id,series_id=raw.series_id,
                            support=support,calibration=calibration,family=family,metric=metric,scale=scale,
                            observed=observed,observed_minus_null_mean=float(observed-values.mean()),
                            fitted_null_tail_fraction=float((1+np.sum(values>=observed))/(1+len(values))),
                            **quantiles(values))
                        cal_summary.append(info)
            # Fixed-panel null combines independent simulations per source. It
            # does not resample sources or treat two directions as replicates.
            source_summary=pd.DataFrame([r for r in cal_summary if r['cohort']==cohort and r['calibration']==calibration])
            if source_summary.empty:continue
            for (support,family,metric),frame in source_summary.groupby(['support','family','metric']):
                arrays=[];obs=[]
                for _,dataset in frame.groupby('dataset_id'):
                    dsdraws=[]
                    for _,row in dataset.iterrows():
                        raw=method_index.loc[(cohort,row.window_id,support,'unchanged')]
                        std=method_index.loc[(cohort,row.window_id,support,'standardized')]
                        draw=null_tables[(cohort,calibration,row.window_id,family)]
                        if metric.startswith('center_delta_'):
                            p=metric[len('center_delta_'):-len('_vs_top')]
                            values=(draw[support+'_center_B_'+p]-draw[support+'_center_B_prob_top']).to_numpy()/raw['T']
                        elif metric.startswith('center_'):values=draw[support+'_'+metric].to_numpy()/raw['T']
                        elif metric.startswith('standard_'):values=draw[support+'_'+metric].to_numpy()/std['T']
                        else:values=draw[support+'_'+metric].to_numpy()
                        dsdraws.append(values)
                    arrays.append(np.mean(dsdraws,axis=0));obs.append(dataset.observed.mean())
                values=np.mean(arrays,axis=0);observed=float(np.mean(obs))
                panel_cal.append(dict(cohort=cohort,support=support,calibration=calibration,family=family,metric=metric,
                    scale=frame.scale.iloc[0],sources=len(frame),datasets=frame.dataset_id.nunique(),observed=observed,
                    observed_minus_null_mean=observed-values.mean(),
                    fitted_null_tail_fraction=(1+np.sum(values>=observed))/(1+len(values)),**quantiles(values)))
                csv(out/('panel_null_draws_'+cohort+'_'+support+'_'+calibration+'_'+family+'_'+metric+'.csv'),
                    [dict(repetition=i,value=v) for i,v in enumerate(values)])
    cal=pd.DataFrame(cal_summary);panelnull=pd.DataFrame(panel_cal)
    cal.to_csv(out/'null_quantiles_by_source.csv',index=False);panelnull.to_csv(out/'null_quantiles_panel.csv',index=False)
    # Predefined descriptive gate, not a population test or practical threshold.
    gates=[]
    for (cohort,wid,support),frame in methods.groupby(['cohort','window_id','support']):
        source=frame.iloc[0];metrics={}
        for metric,calibration in [('center_B','common_law'),('standard_B','location_scale_common_shape')]:
            x=cal[(cal.cohort==cohort)&(cal.window_id==wid)&(cal.support==support)&
                  (cal.calibration==calibration)&(cal.metric==metric)&cal.family.isin(['pooled','greedy'])]
            expected=2 if cohort=='P' else 1
            passed=len(x)==expected and bool((x.observed>x.q975).all())
            metrics[metric+'_clears_empirical_nulls']=passed
            metrics[metric+'_verdict']='suggested_above_both_fitted_nulls' if passed and cohort=='P' else 'suggested_pooled_only' if passed else 'indeterminate'
        gates.append(dict(cohort=cohort,window_id=wid,dataset_id=source.dataset_id,series_id=source.series_id,support=support,**metrics))
    gates=pd.DataFrame(gates);gates.to_csv(out/'source_verdicts.csv',index=False)
    # Retention is reported only after both full and grouped residual gates.
    finalparts=[]
    for _,row in parts.iterrows():
        row=row.to_dict();cohort=row['cohort'];wid=row['window_id'];support=row['support'];method=row['method'];policy=row['policy']
        if method=='unchanged':row['retention']=row['B_group']/row['B_full'] if abs(row['B_full'])>1e-12 else np.nan
        else:
            metric=('center_' if method=='centered' else 'standard_')+'B_'+policy
            calibration='common_law' if method=='centered' else 'location_scale_common_shape'
            x=cal[(cal.cohort==cohort)&(cal.window_id==wid)&(cal.support==support)&
                (cal.calibration==calibration)&(cal.metric==metric)&cal.family.isin(['pooled','greedy'])]
            fullgate=gates[(gates.cohort==cohort)&(gates.window_id==wid)&(gates.support==support)].iloc[0]
            fullclear=bool(fullgate['center_B_clears_empirical_nulls' if method=='centered' else 'standard_B_clears_empirical_nulls'])
            groupclear=len(x)==(2 if cohort=='P' else 1) and bool((x.observed>x.q975).all())
            row['full_clears_null']=fullclear;row['group_clears_null']=groupclear
            row['retention']=row['B_group']/row['B_full'] if fullclear and groupclear and abs(row['B_full'])>1e-12 else np.nan
        finalparts.append(row)
    parts=pd.DataFrame(finalparts);parts.to_csv(out/'per_source_partitions_calibrated.csv',index=False)
    panels=[];datasets=[];sensitivities=[]
    columns=['B_over_Traw','greedy_ED_over_Traw','B_over_Town','mean_response_MSE','independent_block_mean_MSE']
    for (cohort,support,method),frame in methods.groupby(['cohort','support','method']):
        mean=balanced(frame,columns);ci=interval(frame,columns)
        row=dict(cohort=cohort,support=support,method=method,sources=len(frame),datasets=frame.dataset_id.nunique())
        for i,col in enumerate(columns):row.update({col:mean[col],col+'_source_low':ci[0,i],col+'_source_high':ci[1,i]})
        row['response_RMSE_from_balanced_MSE']=np.sqrt(mean['mean_response_MSE'])
        panels.append(row)
        for ds,f in frame.groupby('dataset_id'):
            d=dict(cohort=cohort,support=support,method=method,dataset_id=ds,sources=len(f))
            d.update(f[columns].mean().to_dict());datasets.append(d)
        for kind,column in [('dataset','dataset_id'),('series','window_id')]:
            for removed,f in frame.groupby(column):
                retained=frame[frame[column]!=removed];s=balanced(retained,columns)
                sensitivities.append(dict(cohort=cohort,support=support,method=method,removed_unit=kind,removed=removed,sources_left=len(retained),**s.to_dict()))
    panels=pd.DataFrame(panels);panels.to_csv(out/'panel_methods.csv',index=False)
    pd.DataFrame(datasets).to_csv(out/'dataset_methods.csv',index=False)
    pd.DataFrame(sensitivities).to_csv(out/'leave_every_source_and_dataset.csv',index=False)
    partition_panels=[]
    for (cohort,support,method,policy),frame in parts.groupby(['cohort','support','method','policy']):
        cols=['full_over_Traw','group_over_Traw','loss_over_Traw','full_over_Town','group_over_Town','loss_over_Town'];m=balanced(frame,cols);ci=interval(frame,cols)
        clear=True;group_clear=True;reportable=True
        if method!='unchanged':
            clear,group_clear,reportable=retention_reportable(panelnull,cohort,support,method,policy)
        denominator=m['full_over_Town'] if method=='standardized' else m['full_over_Traw']
        numerator=m['group_over_Town'] if method=='standardized' else m['group_over_Traw']
        r=dict(cohort=cohort,support=support,method=method,policy=policy,sources=len(frame),
            panel_retention=numerator/denominator if reportable and abs(denominator)>1e-12 else np.nan,
            retention_normalization='standardized total' if method=='standardized' else 'fixed raw total',
            residual_denominator_clears_null=clear,group_clears_null=group_clear,
            source_retentions_defined=int(frame.retention.notna().sum()))
        for i,col in enumerate(cols):r.update({col:m[col],col+'_source_low':ci[0,i],col+'_source_high':ci[1,i]})
        partition_panels.append(r)
    pd.DataFrame(partition_panels).to_csv(out/'panel_partitions.csv',index=False)
    # Mean/covariance and calibrated residual sensitivity with one source removed.
    residual_sensitivity=[]
    for (cohort,support),frame in gates.groupby(['cohort','support']):
        center=methods[(methods.cohort==cohort)&(methods.support==support)&(methods.method=='centered')]
        raw=methods[(methods.cohort==cohort)&(methods.support==support)&(methods.method=='unchanged')]
        for unit,key in [('series','window_id'),('dataset','dataset_id')]:
            for removed in frame[key].unique():
                allowed=frame[frame[key]!=removed];ids=set(allowed.window_id)
                sub=center[center.window_id.isin(ids)];base=raw[raw.window_id.isin(ids)]
                record=dict(cohort=cohort,support=support,removed_unit=unit,removed=removed,sources_left=len(ids),
                    Bcenter_over_Traw=float(balanced(sub,['B_over_Traw']).iloc[0]),Braw_over_Traw=float(balanced(base,['B_over_Traw']).iloc[0]))
                for family in ('pooled','greedy'):
                    arrays=[]
                    for _,ds in allowed.groupby('dataset_id'):
                        vs=[]
                        for wid in ds.window_id:
                            token=(cohort,'common_law',wid,family)
                            if token not in null_tables:continue
                            den=method_index.loc[(cohort,wid,support,'unchanged'),'T']
                            vs.append(null_tables[token][support+'_center_B'].to_numpy()/den)
                        if vs:arrays.append(np.mean(vs,axis=0))
                    if arrays:record[family+'_q975']=np.quantile(np.mean(arrays,axis=0),.975)
                residual_sensitivity.append(record)
    pd.DataFrame(residual_sensitivity).to_csv(out/'residual_leave_every_source_and_dataset.csv',index=False)
    pair_rows=[]
    control=tables['same_token_pair_controls'];matched=tables['matched_half_size_real']
    for (cohort,wid,support),frame in control.groupby(['cohort','window_id','support']):
        value=frame.iloc[0];real=matched[(matched.cohort==cohort)&(matched.window_id==wid)&(matched.support==support)]
        pair_rows.append(dict(cohort=cohort,window_id=wid,dataset_id=value.dataset_id,series_id=value.series_id,
            support=support,N=int(value.N),same_token_centered_ED=float(np.sum(frame.q*frame.ED)/2),
            same_token_raw_ED=float(np.sum(frame.q*frame.raw_ED)/2),
            matched_true_centered_greedy_ED=float(real.center_greedy_ED.mean()),
            matched_true_raw_greedy_ED=float(real.raw_greedy_ED.mean()),
            matched_true_centered_full_B=float(real.center_B.mean()),
            matched_true_raw_full_B=float(real.raw_B.mean()),
            caveat='Pair control only; full B uses separate exact-support simulation, not this pair statistic'))
    pd.DataFrame(pair_rows).to_csv(out/'matched_half_size_pair_control_summary.csv',index=False)
    moment_panels=[];moment_sens=[]
    moment_columns=['covariance_cross_frob_squared','variance_cross_squared','covariance_cross_normalized',
                    'variance_cross_normalized','absolute_sd_difference','lag1_covariance_cross','lag4_covariance_cross','lag8_covariance_cross']
    for (cohort,support),frame in moments.groupby(['cohort','support']):
        cols=[c for c in moment_columns if c in frame and frame[c].notna().any()]
        mean=balanced(frame,cols);ci=interval(frame,cols)
        row=dict(cohort=cohort,support=support,sources=len(frame))
        for i,col in enumerate(cols):row.update({col:mean[col],col+'_source_low':ci[0,i],col+'_source_high':ci[1,i]})
        moment_panels.append(row)
        for kind,key in [('series','window_id'),('dataset','dataset_id')]:
            for removed in frame[key].unique():
                f=frame[frame[key]!=removed];s=balanced(f,cols)
                moment_sens.append(dict(cohort=cohort,support=support,removed_unit=kind,removed=removed,sources_left=len(f),**s.to_dict()))
    pd.DataFrame(moment_panels).to_csv(out/'panel_moment_diagnostics.csv',index=False)
    pd.DataFrame(moment_sens).to_csv(out/'moment_leave_every_source_and_dataset.csv',index=False)
    # Summarize known-model Type I and power against separate null calibration.
    powerrows=[]
    if (root/'synthetic_power/complete.json').exists():
        checked(root/'synthetic_power');receipt=load(root/'synthetic_power/receipt.json');wid=receipt['window_id']
        null=null_tables[('P','common_law',wid,'gaussian')]
        for scenario in receipt['scenarios']:
            family=scenario['family'];amp=scenario['amplitude'];data=pd.read_csv(root/'synthetic_power'/(family+'_'+str(amp)+'.csv'))
            for support in ('strict22','late8'):
                for transformation in ('center','standard'):
                    key=support+'_'+transformation+'_B';threshold=float(np.quantile(null[key],.975))
                    n=len(data);success=int((data[key]>threshold).sum());p=success/n;z=1.96
                    c=(p+z*z/(2*n))/(1+z*z/n);r=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
                    powerrows.append(dict(family=family,amplitude=amp,support=support,transformation=transformation,
                        repetitions=n,exceedances=success,rate=p,Wilson_low=c-r,Wilson_high=c+r,
                        statistic_mean=data[key].mean(),null_q975=threshold,
                        interpretation='Type I in known Gaussian translation model' if family=='validation_null' else 'power in this fixed known-model alternative'))
    pd.DataFrame(powerrows).to_csv(out/'synthetic_typeI_power.csv',index=False)
    save(out/'specialization_result_summary.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),
        cohorts=cohorts,source_units=int(methods.window_id.nunique()),new_model_draws=0,
        elapsed_review_seconds=time.perf_counter()-start,main_methods=panels[(panels.cohort=='P')&(panels.support=='strict22')].to_dict('records'),
        primary_null=panelnull[(panelnull.cohort=='P')&(panelnull.support=='strict22')&panelnull.metric.isin(['center_B','standard_B','center_delta_numeric_quantile_vs_top'])].to_dict('records'),
        verdicts=gates.groupby(['cohort','support'])[['center_B_clears_empirical_nulls','standard_B_clears_empirical_nulls']].sum().reset_index().to_dict('records'),
        caveat='Every new shape result retrospective, fitted-null bootstrap not exact; correlated datasets/sensors; no practical equivalence threshold, forecast or intrinsic mechanism claim'))
    finalize(out);print('REVIEW_COMPLETE',len(methods),len(cal),len(panelnull),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--output-label',default='review');a=p.parse_args()
    main(a.root.resolve(),a.output_label)
