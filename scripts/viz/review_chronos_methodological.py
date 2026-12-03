"""Independent checks, baseline completion and figures for finalized sprint outputs."""
from __future__ import annotations

import argparse
from pathlib import Path
import tempfile
import time

from benchmark_chronos_methodological import (ROOT,load,save,digest,csv,bootstrap_effect,
    ranking_metrics,complete_snapshot)
import numpy as np
import pandas as pd
from results_io import publish_directory
from chronos_incremental import future_events,stratified_estimate


def markdown_table(frame,columns):
    selected=frame[columns].copy()
    for column in selected:
        if pd.api.types.is_float_dtype(selected[column]):selected[column]=selected[column].map(lambda v:f'{v:.5g}' if np.isfinite(v) else 'NA')
    lines=['| '+' | '.join(columns)+' |','| '+' | '.join(['---']*len(columns))+' |']
    lines += ['| '+' | '.join(str(v) for v in row)+' |' for row in selected.itertuples(index=False,name=None)]
    return '\n'.join(lines)+'\n'


def review(offline,whitebox,output):
    started=time.perf_counter();cpu=time.process_time()
    if output.exists() or not output.is_relative_to(ROOT/'result') or output.is_relative_to(offline):
        raise ValueError('Choose a new isolated result output')
    marker=load(offline/'complete.json')
    for name,expected in marker['files_sha256'].items():
        if digest(offline/name)!=expected:raise ValueError('Finalized offline analysis changed')
    manifest=load(offline/'manifest.json');config=manifest['config'];run=ROOT/config['historical_run']
    if output.is_relative_to(run):raise ValueError('Historical run is read-only')
    pending=Path(tempfile.mkdtemp(prefix='.pending-review-',dir=output.parent))
    (pending/'review_source.py').write_bytes(Path(__file__).read_bytes())
    frame=pd.read_csv(offline/'H1_features_and_losses.csv');costs=pd.read_csv(offline/'H1_component_costs.csv')
    metrics=pd.read_csv(offline/'H1_risk_metrics.csv');pred=pd.read_csv(offline/'H1_predictions.csv')
    # Independent parity with the original committed estimators and exports.
    h1_fixed22_error=float(abs(frame['W1_weighted_fixed22']-frame['F2_prefix_q_weighted_W1']).max())
    if h1_fixed22_error>1e-10:raise ValueError('Historical q/prefix fixed22 feature parity failed')
    historical=pd.read_csv(run/'analysis_v2/H1_out_of_sample_predictions.csv')
    parity=[]
    for target in ('MASE','MAE_IQR'):
        for old,new in [('M1','historical_M1_log'),('M3','historical_M3_log')]:
            a=pred[(pred['population']=='full')&(pred['target']==target)&(pred['method']==new)]
            b=historical[(historical['population']=='full')&(historical['target']==target)&(historical['method']==old)]
            merged=a.merge(b,on='window_id');error=float(abs(merged['score']-merged['score_log_loss']).max())
            if len(merged)!=320 or error>1e-8:raise ValueError('Original log-Ridge prediction regression failed')
            parity.append({'target':target,'method':old,'max_absolute_prediction_error':error,'windows':len(merged)})
    # Cheap/contextual, natural, SGA and existing FPA score baselines.
    static={'historical_variability':'historical_variability','natural_SD':'mean_sd_iqr',
            'natural_I80':'interval80_iqr','SGA_original_score':'sga',
            'existing_FPA_F1':'F1_mean_W1','existing_FPA_F2':'F2_prefix_q_weighted_W1'}
    baseline=[]
    for target in ('MASE','MAE_IQR'):
        for cohort,mask in [('internal',frame['split'].eq('test')),('Weather_OOD',frame['split'].eq('ood_test'))]:
            for name,column in static.items():
                for dataset,keep in [('ALL',mask),*[(d,mask&frame['dataset_id'].eq(d)) for d in sorted(frame.loc[mask,'dataset_id'].unique())]]:
                    for integration in ('trapezoid','discrete'):
                        baseline.append({'population':'full','target':target,'method':name,'cohort':cohort,'dataset_id':dataset,
                            'integration':integration,**ranking_metrics(frame.loc[keep,column],frame.loc[keep,target],integration)})
    csv(pending/'H1_static_baselines.csv',baseline)
    # Supplemental context-only and conventional learned baselines; same fixed
    # target, split, Ridge grid and capacity-control conventions as the sprint.
    from chronos_methodological import fit_ridge
    learned=[]
    for name,columns in [('context_only',['log_context_iqr','seasonal_over_iqr','historical_variability','lag1']),
                         ('conventional_without_SGA',[k for k in config['core_features'] if k!='sga']+[config['capacity_control']])]:
        x=frame[columns].to_numpy();train=frame['split'].eq('train').to_numpy();val=frame['split'].eq('validation').to_numpy()
        for target in ('MASE','MAE_IQR'):
            y=frame[target].to_numpy();fit=fit_ridge(x[train],y[train],x[val],y[val],x,config['ridge_alphas'],clip_z=config['training_z_bound'])
            for cohort,mask in [('internal',frame['split'].eq('test')),('Weather_OOD',frame['split'].eq('ood_test'))]:
                for dataset,keep in [('ALL',mask),*[(d,mask&frame['dataset_id'].eq(d)) for d in sorted(frame.loc[mask,'dataset_id'].unique())]]:
                    learned.append({'population':'full','target':target,'method':name,'cohort':cohort,'dataset_id':dataset,'integration':'trapezoid',
                                    'feature_count':len(columns),**ranking_metrics(fit['prediction'][keep],y[keep])})
    csv(pending/'H1_additional_learned_baselines.csv',learned)
    allmetrics=pd.concat([metrics,pd.DataFrame(baseline),pd.DataFrame(learned)],ignore_index=True);csv(pending/'H1_all_metrics.csv',allmetrics)
    # Check every new batch replay directly from its declared raw object IDs.
    raw_replay_checks=[];all_alloc=load(offline/'H2_replay_allocations.json');h2=pd.read_csv(offline/'H2_estimates.csv')
    bywindow={}
    from ensemble_store import read_object
    for allocation in all_alloc:
        if allocation.get('feasible') is False:continue
        wid=allocation['window_id'];groups=[];seconds=allocation['pilot_seconds'];counts=[]
        source_marker=load(run/'H2'/wid/'complete.json');allowed=set(source_marker['object_ids'])
        for ids in allocation['selected_object_ids']:
            if not set(ids).issubset(allowed):raise ValueError('Replay references unfinalized objects')
            e=[]
            for oid in ids:
                m,a=read_object(run/'H2'/wid/'ensembles'/oid)
                e.append(future_events(a['values'],a['context'],a['greedy_values']));seconds+=m['metadata']['generation_seconds']
            groups.append(np.concatenate(e));counts.append(len(groups[-1]))
        p=stratified_estimate(groups,allocation['weights'])['probability']
        observed=h2[(h2['window_id']==wid)&(h2['rep']==allocation['rep'])&(h2['method']=='task_E3_batch_replay')]
        from chronos_incremental import EVENT_NAMES
        probabilities=observed.set_index('event').loc[list(EVENT_NAMES),'probability'].to_numpy()
        error=float(abs(p-probabilities).max())
        if error>1e-12 or not np.isclose(seconds,allocation['variable_seconds'],rtol=0,atol=1e-8) or counts!=allocation['counts']:
            raise ValueError('Raw replay estimate/count/cost mismatch')
        raw_replay_checks.append({'window_id':wid,'rep':allocation['rep'],'probability_max_error':error,'cost_error':seconds-allocation['variable_seconds']})
    save(pending/'independent_checks.json',{'status':'passed','offline_file_hashes_checked':len(marker['files_sha256']),
        'historical_fixed22_feature_max_error':h1_fixed22_error,'historical_prediction_parity':parity,
        'new_replay_raw_checks':raw_replay_checks,'new_replays_checked':len(raw_replay_checks)})
    reference_sensitivity=[]
    for (method,event),data in h2.groupby(['method','event']):
        for column in ('reference','reference_block0','reference_block1'):
            squared=(data['probability']-data[column])**2
            source_mse=squared.groupby(data['window_id']).mean()
            reference_sensitivity.append({'method':method,'event':event,'reference':column,
                'windows':len(source_mse),'RMSE':float(np.sqrt(source_mse.mean())),
                'mean_finite_reference_variance':float(data.groupby('window_id')['reference_variance'].mean().mean())})
    csv(pending/'H2_reference_sensitivity.csv',reference_sensitivity)
    # Measurement diagnostics, preserving negative variance estimates.
    forks=pd.read_csv(offline/'H1_forks_and_selectors.csv');f=forks[forks['kind'].eq('fork')];selectors=forks[forks['kind'].eq('selector')].copy()
    selectors['fraction_of_saved_block1_mass_consequence']=selectors['heldout_block1_mass_consequence']/selectors['heldout_block1_total'].replace(0,np.nan)
    selector_summary=selectors.groupby('policy',as_index=False).agg(mean_generation_seconds=('generation_seconds','mean'),
        median_captured_fraction=('fraction_of_saved_block1_mass_consequence','median'),mean_captured_fraction=('fraction_of_saved_block1_mass_consequence','mean'))
    csv(pending/'H1_sparse_summary.csv',selector_summary)
    diagnostics=[]
    for dataset,data in f.groupby('dataset_id'):
        diagnostics.append({'dataset_id':dataset,'forks':len(data),
            'median_matched_N20_alternative_W1':data['W1_matched20_full'].median(),
            'median_matched_N20_same_token_W1':data['null20_full'].median(),
            'fraction_matched_alt_at_or_below_null':(data['W1_matched20_full']<=data['null20_full']).mean(),
            'median_W1_full_minus_fixed22':(data['W1_weighted_full']-data['W1_weighted_fixed22']).median(),
            'median_event_E3_between':data['event_E3_between'].median(),
            'fraction_negative_late_between':(data['late_mean_between']<0).mean(),
            'median_residual_mass':data['residual_mass'].median()})
    csv(pending/'H1_measurement_diagnostics.csv',diagnostics)
    extrap=[]
    for dataset,data in frame[frame['split'].isin(['test','ood_test'])].groupby('dataset_id'):
        for feature in config['core_features']+[config['capacity_control']]:
            training=frame.loc[frame['split'].eq('train'),feature];sd=training.std(ddof=0)
            z=abs((data[feature]-training.mean())/(sd if sd>1e-12 else 1))
            extrap.append({'dataset_id':dataset,'feature':feature,'max_abs_training_z':z.max(),'fraction_exceeding_fixed5':(z>5).mean()})
    csv(pending/'H1_extrapolation_diagnostics.csv',extrap)
    cost_mean=costs.mean(numeric_only=True);base=float(cost_mean['shared_setup_seconds']+cost_mean['amortized_load_seconds']+cost_mean['natural_seconds']+cost_mean['SGA_seconds'])
    methods=[]
    chosen=['passive_capacity','unweighted_generic','probability_generic','full_suffix_generic','task_E3','task_numeric','between','within','sparse_mass_jump','sparse_pilot_E3']
    for method in chosen:
        selection=metrics[(metrics['population']=='full')&(metrics['target']=='MASE')&(metrics['dataset_id']=='ALL')&(metrics['integration']=='trapezoid')&(metrics['method']==method)]
        if method=='passive_capacity':cost=base
        elif method.startswith('sparse_'):cost=base+float(cost_mean[method+'_seconds'])+float(cost_mean['sprint_all_feature_seconds'])
        else:cost=base+float(cost_mean['FPA_seconds'])+float(cost_mean['sprint_all_feature_seconds'])
        for _,r in selection.iterrows():methods.append({'Method':method,'Objective':'A','Estimand':'ranking realized MASE of fixed natural-N60 mean forecast',
            'Dataset/cohort':r['cohort'],'N':r['N'],'Performance_NEAURC':r['NEAURC'],'Runtime_seconds':cost,'Baseline':'passive_capacity / extra natural subset',
            'Limitations':'exploratory; composed historical acquisition cost plus conservative new feature cost, excludes unallocated shared I/O; no independent cohort'})
    csv(pending/'method_comparison.csv',methods)
    wb_summary=[]
    if whitebox is not None:
        wm=load(whitebox/'complete.json')
        for name,h in wm['files_sha256'].items():
            if digest(whitebox/name)!=h:raise ValueError('White-box artifact changed')
        choices=pd.read_csv(whitebox/'choices.csv');white=choices[choices['policy'].eq('whitebox')]
        for policy,data in choices.groupby('policy'):
            joined=data.merge(white,on='window_id',suffixes=('_policy','_white'))
            wb_summary.append({'policy':policy,'windows':len(data),'same_choice_as_whitebox':int(((joined['b_policy']==joined['b_white'])&(joined['token_policy']==joined['token_white'])).sum()),
                'mean_W1_full_IQR':data['heldout_W1_full_IQR'].mean(),'mean_E3_gap':data['heldout_E3_gap'].mean(),
                'mean_mass_weighted_W1_full_IQR':float((data['prefix_mass']*data['q50']*data['heldout_W1_full_IQR']).mean()),
                'mean_mass_weighted_E3_gap':float((data['prefix_mass']*data['q50']*data['heldout_E3_gap']).mean()),
                'mean_composed_branch_seconds':data['composed_selected_branch_seconds'].mean(),
                'mean_selector_seconds':data['selector_incremental_seconds'].mean()})
        csv(pending/'whitebox_summary.csv',wb_summary)
    tables={'method_comparison':pd.DataFrame(methods),'H1_measurement':pd.DataFrame(diagnostics),'sparse':selector_summary}
    text='\n\n'.join('### '+name+'\n\n'+markdown_table(data,list(data.columns)) for name,data in tables.items())
    (pending/'REVIEW_TABLES.md').write_text(text,encoding='utf-8')
    plots(offline,pending,allmetrics,frame,whitebox)
    save(pending/'summary.json',{'status':'complete','offline_sha256':digest(offline/'complete.json'),
        'wall_seconds':time.perf_counter()-started,'cpu_seconds':time.process_time()-cpu,'whitebox':wb_summary,
        'costs':{'composed_baseline_mean_seconds':base,'full_FPA_increment_mean_seconds':float(cost_mean['FPA_seconds']),
                 'new_all_feature_extraction_mean_seconds':float(cost_mean['sprint_all_feature_seconds'])},
        'no_new_sampling':True})
    save(pending/'complete.json',{'status':'complete','files_sha256':{p.relative_to(pending).as_posix():digest(p) for p in pending.rglob('*') if p.is_file()}})
    publish_directory(pending,output)


def plots(offline,out,metrics,frame,whitebox):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    methods=['natural_SD','passive_capacity','probability_generic','full_suffix_generic','task_numeric','between','sparse_mass_jump']
    with PdfPages(out/'methodological_figures.pdf') as pdf:
        fig,axes=plt.subplots(1,2,figsize=(12,4.5),layout='constrained')
        for ax,cohort in zip(axes,['internal','Weather_OOD']):
            for method in methods:
                row=metrics[(metrics['population']=='full')&(metrics['target']=='MASE')&(metrics['integration']=='trapezoid')&(metrics['dataset_id']=='ALL')&(metrics['cohort']==cohort)&(metrics['method']==method)].iloc[0]
                ax.bar(method,row['NEAURC'])
            ax.set_title(f'{cohort}: fixed forecast, raw MASE');ax.set_ylabel('NEAURC (lower better)');ax.tick_params(axis='x',rotation=65)
        fig.suptitle('Exploratory: raw natural SD and fixed nine-feature risk designs')
        pdf.savefig(fig);fig.savefig(out/'H1_ranking.png',dpi=150);plt.close(fig)
        effects=pd.read_csv(offline/'H1_comparisons.csv');data=effects[(effects['population']=='full')&(effects['target']=='MASE')&effects['method'].isin(methods)]
        fig,axes=plt.subplots(1,2,figsize=(12,4.5),layout='constrained')
        for ax,cohort in zip(axes,['internal','Weather_OOD']):
            d=data[data['cohort']==cohort];x=np.arange(len(d))
            ax.scatter(x,d['delta_NEAURC'],color='black')
            ax.vlines(x,d['CI95_low'],d['CI95_high']);ax.axhline(0,color='gray',linestyle='--');ax.set_xticks(x,d['method'],rotation=65);ax.set_title(cohort);ax.set_ylabel('Delta NEAURC')
        fig.suptitle('Delta vs conventional control: 95% conditional bootstrap intervals; four internal datasets')
        pdf.savefig(fig);fig.savefig(out/'H1_intervals.png',dpi=150);plt.close(fig)
        h2=pd.read_csv(offline/'H2_summary.csv');h2=h2[(h2['dataset_id']=='ALL')&(h2['event']=='late_mean_downside')]
        names=[m for m in h2['method'] if m!='MC' and not m.endswith('__endpoint_MC')]
        fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained',sharey=True)
        for i,name in enumerate(names):
            a=h2[h2['method']==name].iloc[0];b=h2[h2['method']==name+'__endpoint_MC'].iloc[0]
            for ax,column in zip(axes,['RMSE','seconds']):
                ax.plot([a[column],b[column]],[i,i],color='gray',linewidth=1)
                ax.scatter(a[column],i,color='#266a9e',label='Conditional' if i==0 else None)
                ax.scatter(b[column],i,color='#b25d24',marker='x',label='Completed MC endpoint' if i==0 else None)
        labels=[m.replace('first_deviation_','P2 ').replace('first_token_','P1 ').replace('task_E3_batch_replay','E3 batch replay').replace('stratum_mixture_IS','IS') for m in names]
        axes[0].set_yticks(range(len(names)),labels);axes[0].set_xlabel('RMSE to independent N2000 reference');axes[0].legend(fontsize=8)
        axes[1].set_xlabel('Recorded variable seconds, pilot included')
        fig.suptitle('E3: actual batch endpoints, 29 windows, equal window weight')
        pdf.savefig(fig);fig.savefig(out/'H2_cost_error.png',dpi=150);plt.close(fig)
        b2=pd.read_csv(offline/'H1_B2_calibration.csv');b2=b2[b2['dataset_id']=='ALL']
        fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
        for ax,cohort in zip(axes,['internal','Weather_OOD']):
            d=b2[b2['cohort']==cohort];ax.bar(d['method'],d['Brier_E3']);ax.tick_params(axis='x',rotation=65);ax.set_ylabel('Brier score E3');ax.set_title(cohort)
        fig.suptitle('Observed-future calibration: one predefined late-downside event')
        pdf.savefig(fig);fig.savefig(out/'B2_calibration.png',dpi=150);plt.close(fig)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--offline',required=True);parser.add_argument('--whitebox');parser.add_argument('--output',required=True)
    args=parser.parse_args();review(Path(args.offline).resolve(),Path(args.whitebox).resolve() if args.whitebox else None,Path(args.output).resolve())
