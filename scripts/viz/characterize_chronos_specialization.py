"""Frozen outcome family, q-weighted timing diagnostics and context-only regime audit."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from analyze_chronos_specialization import (references,read_reference,outcomes,load,save,csv,finalize)
from chronos_consequence_information import context_impulse
from chronos_numerical_partitions import scalar_dependence,partition
from results_io import publish_directory


def weighted_timing_diagnostics(paths,context,iqr,q):
    z=(paths[:,:,:,1:23].astype(float)-float(context[-1]))/iqr;ordered=np.sort(z,axis=-1)
    indicators={'argmax_margin_le_.05':ordered[:,:,:,-1]-ordered[:,:,:,-2]<=.05,
        'argmin_margin_le_.05':ordered[:,:,:,1]-ordered[:,:,:,0]<=.05,
        'argmax_ties':ordered[:,:,:,-1]==ordered[:,:,:,-2],
        'argmin_ties':ordered[:,:,:,1]==ordered[:,:,:,0]}
    return {name:float(np.mean(a,axis=(0,2))@q) for name,a in indicators.items()}


def main(args):
    out=Path(args.output).resolve()
    if out.exists():raise FileExistsError(out)
    pending=Path(str(out)+'.pending');pending.mkdir(parents=True,exist_ok=False);rows=[];tokens=[];diagnostics=[];probabilities=[]
    for cohort in args.cohorts:
        for run,w in references(cohort,args.root):
            t,q,v,psel,paths,context,receipt=read_reference(cohort,run,w)
            greedy=load(run/('full_token_reference' if cohort=='C' else 'reference')/w['window_id']/('design.json' if cohort=='C' else 'query.json'))['greedy'];gi=int(np.flatnonzero(t==greedy)[0]);jump=v-v[gi];labels={p:partition(p,t,q,v,9,greedy=greedy) for p in ('prob_top','numeric_quantile','numeric_dp')}
            for i,token in enumerate(t):tokens.append(dict(cohort=cohort,dataset_id=w['dataset_id'],series_id=w['series_id'],window_id=w['window_id'],token=int(token),q50=q[i],p_sel=psel[i],decoded_value=v[i],J=jump[i],J_over_IQR=jump[i]/w['context_iqr'],context_IQR=w['context_iqr'],greedy=token==greedy,**{p+'_label':int(lab[i]) for p,lab in labels.items()}))
            lagmap={'monash_london_smart_meters':48,'monash_electricity_hourly':24,'monash_weather':1,'monash_pedestrian_counts':24,'monash_traffic':24}
            fit=context_impulse(context,w.get('lag',lagmap[w['dataset_id']]));phi=w.get('lag1',float(np.corrcoef(context[:-1],context[1:])[0,1]));h=np.arange(1,32)
            multipliers={'unchanged':np.zeros(31),'persistent':np.ones(31),'ar1':phi**h,'arp':fit['impulse'][h]}
            for law,multiplier in multipliers.items():
                transformed=paths.astype(float).copy();transformed[:,:,:,1:]-=jump[None,:,None,None]*multiplier[None,None,None,:]
                family,_=outcomes(transformed,context,w['context_iqr'])
                for name,z in family.items():
                    categorical=z.ndim==4;kind='categorical_trace' if categorical else 'event' if name.startswith(('cross','directional')) else 'scalar'
                    for policy,lab in labels.items():
                        result=scalar_dependence(z[0],z[1],q,lab)
                        if categorical:result['expectation']=np.nan
                        S=result['sensitivity'];ideal=np.sqrt(1-S) if np.isfinite(S) and 0<=S<=1 else np.nan
                        rows.append(dict(cohort=cohort,dataset_id=w['dataset_id'],series_id=w['series_id'],window_id=w['window_id'],outcome=name,law=law,policy=policy,kind=kind,ideal_proportional_RMSE_ratio=ideal,
                            variance_boundary_unresolved=not np.isfinite(S) or S<0 or S>1,
                            expected_event_count_in_natural_equal_path_budget=(receipt['paths']*result['expectation'] if kind=='event' else np.nan),**result))
                    if categorical:
                        p=(z[0].mean(1)+z[1].mean(1))/2;p=q@p
                        for category,value in enumerate(p):probabilities.append(dict(cohort=cohort,window_id=w['window_id'],outcome=name,law=law,category=category,natural_probability=value,no_cross_category=22 if name.startswith('first') else -1))
            diag=weighted_timing_diagnostics(paths,context,w['context_iqr'],q)
            diagnostics.append(dict(cohort=cohort,dataset_id=w['dataset_id'],series_id=w['series_id'],window_id=w['window_id'],q_entropy=-q@np.log(q),q_max=q.max(),p_sel_coverage=psel.sum(),numeric_spread_IQR=np.ptp(v)/w['context_iqr'],phi=phi,arp_spectral_radius=fit['spectral_radius'],**diag))
            print('OUTCOMES',cohort,w['dataset_id'],w['series_id'],flush=True)
    frame=pd.DataFrame(rows);frame.to_csv(pending/'all_outcomes_controls.csv',index=False,lineterminator='\n');csv(pending/'token_metadata.csv',tokens);csv(pending/'timing_regime_diagnostics.csv',diagnostics);csv(pending/'categorical_probabilities.csv',probabilities)
    count_columns=['cohort','dataset_id','outcome','law','policy','kind']
    frame.groupby(count_columns).agg(total_sources=('window_id','nunique'),defined_sources=('sensitivity','count'),undefined_sources=('undefined','sum'),boundary_unresolved_sources=('variance_boundary_unresolved','sum')).reset_index().to_csv(pending/'outcome_defined_counts.csv',index=False,lineterminator='\n')
    metrics=['sensitivity','group_sensitivity','between','total','expectation','ideal_proportional_RMSE_ratio']
    ds=frame.groupby(['cohort','dataset_id','outcome','law','policy','kind'])[metrics].mean().reset_index();ds.to_csv(pending/'outcome_dataset_summary.csv',index=False,lineterminator='\n')
    ds.groupby(['cohort','outcome','law','policy','kind'])[metrics].mean().reset_index().to_csv(pending/'outcome_panel_summary.csv',index=False,lineterminator='\n')
    # Match the two named post-selected Traffic cases on pre-continuation features,
    # then reveal the matches' B/T; never search for low B after matching.
    if args.development:
        dev=Path(args.development);features=pd.read_csv(dev/'context_features.csv');part=pd.read_csv(dev/'primary_source_results.csv');part=part[part.policy=='numeric_quantile'];data=features.merge(part[['window_id','B_full_over_T','B_group_over_T']],on='window_id');data=data[data.cohort=='R']
        correlations=[];columns=['q_entropy','q_max','numeric_spread_IQR','lag1','lag24','trend_iqr','diff_std_iqr','half_shift_iqr','zero_fraction']
        for column in columns:
            for removed in ['none']+sorted(data.dataset_id.unique().tolist()):
                f=data if removed=='none' else data[data.dataset_id!=removed]
                correlations.append(dict(feature=column,removed_dataset=removed,sources=len(f),spearman=f[column].rank().corr(f.B_full_over_T.rank())))
        csv(pending/'context_spearman_exploratory.csv',correlations)
        match_columns=['q_entropy','numeric_spread_IQR','lag1','trend_iqr','diff_std_iqr'];scale=data[match_columns].std().replace(0,1);matched=[]
        for series in ['T000758','T000561']:
            case=data[(data.dataset_id=='monash_traffic')&(data.series_id==series)].iloc[0];eligible=data[(data.dataset_id=='monash_traffic')&~data.series_id.isin(['T000758','T000561'])]
            distance=(((eligible[match_columns]-case[match_columns].astype(float))/scale)**2).sum(1);control=eligible.loc[distance.idxmin()]
            matched.append(dict(postselected_case=series,case_full_B_over_T=case.B_full_over_T,context_only_matched_series=control.series_id,match_full_B_over_T=control.B_full_over_T,feature_distance=distance.min(),scope='Both cases post-selected historically;match chosen solely on frozen context/q features;no claim match is low sensitivity or independent regime evidence'))
        csv(pending/'Traffic_context_only_matches.csv',matched)
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,axs=plt.subplots(1,2,figsize=(10,4))
        for ds_name,f in data.groupby('dataset_id'):
            axs[0].scatter(f.q_entropy,100*f.B_full_over_T,label=ds_name.replace('monash_',''));axs[1].scatter(f.numeric_spread_IQR,100*f.B_full_over_T)
        axs[0].set(xlabel='Exact q50 entropy (nats)',ylabel='Full strict22 B/T (%)',title='All20 R sources;exploratory');axs[1].set(xlabel='Decoded support spread / context IQR',ylabel='Full strict22 B/T (%)',title='Context-only features;no selector fitted');axs[0].legend(fontsize=7);fig.tight_layout();fig.savefig(pending/'regime_features.png',dpi=180);plt.close(fig)
    save(pending/'interpretation.json',dict(classification='Exploratory outcome/control/regime characterization;P candidate strict22 comparison stays primary',outcome_family='18 fixed primary family members;categorical normalized trace variance differs from scalar/event variance;no direct universal ranking',thresholds='Context-last +/-0.5 context IQR,deadband0.1;first crossing no-cross category22;earliest argmax/argmin;natural q-weighted near-tie margin0.05',controls='Persistent/AR1/ARP use signed dequantized J and context-only coefficients;transformed laws are changed outcomes,not proof beyond exact J or intrinsic nonlinearity',timing='Weighted near-tie/plateau diagnostics qualify arg timing;no timing-superiority claim',uncertainty='Signed cross-block corrected between/total variance;negative/out-of-range S flagged;ideal sqrt(1-S) applies to estimating E[Z] or event probability at unit path cost/proportional stratification,NOT to estimating B,forecast accuracy or measured deployment utility',H1='Not attempted:exhaustive C/R prioritized;H1 lacks full token laws and is not reconstructed from coarse residual labels'))
    finalize(pending);publish_directory(pending,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root');p.add_argument('--cohorts',nargs='+',default=['R','C']);p.add_argument('--development');p.add_argument('--output',required=True);main(p.parse_args())
