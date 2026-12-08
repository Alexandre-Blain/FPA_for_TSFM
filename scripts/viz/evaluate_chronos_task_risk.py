"""Reveal real futures ONLY after hashed predictions, then evaluate fixed methods."""
from __future__ import annotations
import argparse,hashlib,tempfile,time
from datetime import datetime,timezone
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/data'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from analyze_chronos_task_risk import load,sha,save,csv,checked,finalize
from prepare_chronos_incremental import row_batches
from chronos_methodological import ranking_metrics
from chronos_task_risk import functional_loss,fixed_dataset_bootstrap
from chronos_discovery import rankdata


def curve(score,loss):
    order=np.argsort(score,kind='stable');s=np.asarray(score)[order];y=np.asarray(loss,float)[order].copy()
    _,starts,counts=np.unique(s,return_index=True,return_counts=True)
    y=np.repeat(np.add.reduceat(y,starts)/counts,counts)
    return np.arange(1,len(y)+1)/len(y),np.cumsum(y)/np.arange(1,len(y)+1)


def observed_targets(root,out):
    lock=load(root/'predictions_lock.json');pred=root/'locked_predictions'
    checked(pred)
    if sha(pred/'predictions.csv')!=lock['predictions_sha256'] or sha(pred/'complete.json')!=lock['checkpoint_complete_sha256']:raise ValueError('Predictions changed before target reveal')
    cohort=load(root/'test_cohort.json');wanted={(w['dataset_id'],w['series_id']):w for w in cohort['windows']}
    access=datetime.now(timezone.utc)
    assert access>datetime.fromisoformat(lock['created_utc'])
    save(root/'target_access_started.json',dict(created_utc=access.isoformat(),prediction_lock_sha256=sha(root/'predictions_lock.json'),
        scope='First prospective observed-future extraction, after prediction/model locks. No subsequent fitting or selection.'))
    for source in cohort['local_sources']:
        if sha(ROOT/source['path'])!=source['sha256']:raise ValueError('Observed source file changed')
    targets={};checks=[]
    for source,series,values,times in row_batches(cohort['local_sources']):
        key=(source['dataset'],str(series))
        if key not in wanted:continue
        w=wanted[key];origin=w['forecast_origin'];wid=w['window_id']
        context=np.array(values.slice(origin-512,512).to_numpy(zero_copy_only=False),dtype=np.float32,copy=True)
        assert hashlib.sha256(context.tobytes()).hexdigest()==w['context_sha256']
        stamp=times[origin].as_py();ts=times.to_numpy(zero_copy_only=False).astype('datetime64[ns]').astype(np.int64)
        if int(ts[origin])!=w['origin_timestamp_ns']:raise ValueError('Forecast-origin timestamp changed')
        y=np.array(values.slice(origin,32).to_numpy(zero_copy_only=False),dtype=np.float64,copy=True)
        valid=y.shape==(32,) and np.isfinite(y).all()
        checks.append(dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],valid_future=valid,
            future_sha256=hashlib.sha256(y.tobytes()).hexdigest(),reason='' if valid else 'nonfinite_or_incomplete_observed_future'))
        if valid:targets[wid]=y
    if len(checks)!=len(wanted):raise ValueError('Missing source row for locked test identity')
    with (out/'sealed_observed_targets.npz').open('xb') as f:np.savez_compressed(f,**targets)
    csv(out/'target_alignment_and_exclusions.csv',checks)
    return targets,checks


def method_components(name,cost):
    """Measured component sums; NOT claims of standalone end-to-end reruns."""
    common=cost['setup_seconds']+cost['forecast_seconds']+cost['startup_amortized_seconds']
    sga=cost['sga_original_seconds'];extra=cost['natural']['wall_seconds']
    extra_graph=cost['sga_extra_replay_seconds']+cost['sga_extra_graph_seconds']
    forced=cost['forced']['wall_seconds'];allocation=cost['allocation_seconds'];feature=cost['feature_seconds']+cost.get('review_feature_seconds',0.)
    uses_fpa=name in ['fpa_rq_full','fpa_between_full','fpa_cal','sga_fpa_cal','conv_fpa','combo','rank_sga_fpa','rank_strong_sga_fpa']
    strong=name in ['sga_strong','sga_strong_cal','conv_strong_passive','conv_strong_group','combo','capacity_control','rank_strong_sga_fpa']
    uses_mc=strong or name in ['mc_rq_full','passive_between_full','mc_cal','passive_group_cal','conv_passive','conv_group']
    uses_sga=name in ['sga','sga_cal','sga_fpa_cal','conv_base','conv_fpa','conv_passive','conv_group','rank_sga_fpa'] or strong
    uses_group=name in ['passive_between_full','passive_group_cal','conv_group','conv_strong_group','capacity_control']
    if name in ['sga','sga_strong','sga_cal','sga_strong_cal','local_entropy']:feature=0.
    additional=(forced if uses_fpa else 0)+(allocation if uses_fpa or uses_group else 0)+(extra if uses_mc else 0)+(sga if uses_sga else 0)+(extra_graph if strong else 0)+feature
    paths=60+(cost['paths_forced'] if uses_fpa else 0)+(cost['paths_extra_natural'] if uses_mc else 0)
    return dict(total_component_seconds=common+additional,additional_to_forecast_seconds=additional,paths=paths,
        common_forecast_component_seconds=common,forced_paths=cost['paths_forced'] if uses_fpa else 0,natural_additional_paths=cost['paths_extra_natural'] if uses_mc else 0,
        cost_scope='Measured shared-component reconstruction; joint feature extraction charged conservatively. Not a separately timed standalone deployment. Startup amortized once, no duplicate shared sampling within a method.')


def evaluate(root):
    if (root/'evaluation').exists():raise FileExistsError('Evaluation already finalized; no rescore/reselection')
    begin=time.perf_counter();out=Path(tempfile.mkdtemp(prefix='.evaluation_pending_',dir=root))
    predictions=pd.read_csv(root/'locked_predictions/predictions.csv');features=pd.read_csv(root/'locked_predictions/test_features.csv')
    targets,alignment=observed_targets(root,out);selection=load(root/'calibration/selection.json');manifest=load(root/'manifest.json')
    models=load(root/'calibration/models.json');method_names=list(manifest['raw_methods'])+list(models)+['rank_sga_fpa','rank_strong_sga_fpa']
    frame=features.merge(predictions,on=['window_id','dataset_id','series_id','forecast_sha256','policy'],validate='one_to_one',suffixes=('_feature',''))
    frame=frame[frame.window_id.isin(targets)].reset_index(drop=True)
    if len(frame)<8:raise ValueError('Too few valid prospective labels; preserve locked predictions for partial report')
    with np.load(root/'locked_predictions/fixed_forecasts.npz') as data:forecasts={wid:data[wid].copy() for wid in frame.window_id}
    for target,denominator,start in [('MASE','seasonal_scale',0),('MAE_IQR','context_iqr',0),('MASE_post','seasonal_scale',1)]:
        frame[target]=[functional_loss(targets[r.window_id][None],forecasts[r.window_id],r[denominator],start)[0] for _,r in frame.iterrows()]
    frame['MASE_first_step']=[abs(targets[r.window_id][0]-forecasts[r.window_id][0])/r.seasonal_scale for _,r in frame.iterrows()]
    np.testing.assert_allclose(frame.MASE,(frame.MASE_first_step+31*frame.MASE_post)/32,atol=1e-12,rtol=1e-12)
    y=frame.MASE.to_numpy();datasets=frame.dataset_id.to_numpy();metrics=[];curves=[]
    adequate=bool(len(frame)>=40 and len(set(datasets))>=4 and min(np.sum(datasets==d) for d in set(datasets))>=8)
    for name in method_names:
        s=frame[name].to_numpy(float)
        if not np.isfinite(s).all():raise ValueError('Undefined locked risk score; never drop methods selectively')
        for target in ['MASE','MAE_IQR','MASE_post']:
            loss=frame[target].to_numpy();per_dataset=[]
            for ds,mask in [('ALL',np.ones(len(frame),bool)),*[(ds,datasets==ds) for ds in sorted(set(datasets))]]:
                if mask.sum()<2:continue
                m=ranking_metrics(s[mask],loss[mask]);rho=float(np.corrcoef(rankdata(s[mask]),rankdata(loss[mask]))[0,1]) if np.ptp(s[mask])>0 and np.ptp(loss[mask])>0 else np.nan
                row=dict(method=name,target=target,dataset_id=ds,**m,Spearman=rho,
                    risk_RMSE=float(np.sqrt(np.mean((s[mask]-loss[mask])**2))) if target=='MASE' and (name in models or name in ['fpa_rq_full','mc_rq_full','plugin_risk']) else np.nan,
                    risk_MAE=float(np.mean(abs(s[mask]-loss[mask]))) if target=='MASE' and (name in models or name in ['fpa_rq_full','mc_rq_full','plugin_risk']) else np.nan)
                metrics.append(row)
                if ds!='ALL':per_dataset.append(row)
                if target=='MASE':
                    c,r=curve(s[mask],loss[mask]);curves.extend(dict(method=name,dataset_id=ds,coverage=float(a),risk=float(b)) for a,b in zip(c,r))
            if per_dataset:
                macro={k:float(np.nanmean([r[k] for r in per_dataset])) for k in ['AURC','NEAURC','oracle_AURC','random_AURC','risk25','risk50','risk75','Spearman']}
                metrics.append(dict(method=name,target=target,dataset_id='MACRO_EQUAL_DATASET',N=len(frame),datasets=len(per_dataset),**macro))
    table=pd.DataFrame(metrics);csv(out/'risk_metrics.csv',table);csv(out/'risk_coverage_curves.csv',curves)
    primary=selection['primary_candidate'];baseline=selection['primary_baseline'];best_sga=selection['best_SGA'];fpa=selection['FPA_alone']
    validation=pd.read_csv(root/'calibration/validation_metrics.csv').set_index('method')
    matched=min(['conv_passive','conv_group','conv_strong_passive','conv_strong_group'],key=lambda name:(validation.loc[name,'AURC'],name))
    pairs=[('primary',primary,baseline),('primary_vs_SGA',primary,best_sga),('FPA_alone',fpa,best_sga),
        ('raw_FPA_vs_raw_SGA','fpa_rq_full','sga'),('calibrated_FPA_vs_calibrated_SGA','fpa_cal','sga_cal'),
        ('matched_paths_capacity','conv_fpa',matched),('matched_group_only','fpa_cal','passive_group_cal'),
        ('SGA_FPA_vs_SGA_cal','sga_fpa_cal','sga_cal')]
    comparisons=[];sensitivities=[]
    for j,(label,a,b) in enumerate(pairs):
        left=ranking_metrics(frame[a],y);right=ranking_metrics(frame[b],y)
        effect=fixed_dataset_bootstrap(frame[a],frame[b],y,datasets,manifest['evaluation']['seed']+j,repeats=1999)
        favorable=[]
        for ds in sorted(set(datasets)):
            keep=datasets==ds;delta=ranking_metrics(frame.loc[keep,a],y[keep])['AURC']-ranking_metrics(frame.loc[keep,b],y[keep])['AURC'];favorable.append(delta<0)
            sensitivities.append(dict(comparison=label,scope='within_dataset',omitted_or_dataset=ds,delta_AURC=delta,N=int(keep.sum())))
            remaining=~keep
            sensitivities.append(dict(comparison=label,scope='leave_one_dataset',omitted_or_dataset=ds,
                delta_AURC=ranking_metrics(frame.loc[remaining,a],y[remaining])['AURC']-ranking_metrics(frame.loc[remaining,b],y[remaining])['AURC'],N=int(remaining.sum())))
        for i in range(len(frame)):
            keep=np.arange(len(frame))!=i
            sensitivities.append(dict(comparison=label,scope='leave_one_source',omitted_or_dataset=frame.iloc[i].window_id,
                delta_AURC=ranking_metrics(frame.loc[keep,a],y[keep])['AURC']-ranking_metrics(frame.loc[keep,b],y[keep])['AURC'],N=int(keep.sum())))
        relative=(right['AURC']-left['AURC'])/right['AURC'] if right['AURC']>0 else np.nan
        comparisons.append(dict(comparison=label,candidate=a,baseline=b,N=len(frame),candidate_AURC=left['AURC'],baseline_AURC=right['AURC'],
            delta_AURC=left['AURC']-right['AURC'],delta_NEAURC=left['NEAURC']-right['NEAURC'],relative_AURC_reduction=relative,
            CI95_low=effect['delta_AURC_CI95'][0],CI95_high=effect['delta_AURC_CI95'][1],favorable_datasets=sum(favorable),datasets=len(favorable),
            robust_in_this_panel=bool(adequate and relative>=.05 and effect['delta_AURC_CI95'][1]<0 and sum(favorable)>len(favorable)/2),
            bootstrap_seed=effect['seed'],bootstrap_repeats=1999,inference_scope=effect['bootstrap']))
    csv(out/'paired_comparisons.csv',comparisons);csv(out/'dataset_and_source_sensitivities.csv',sensitivities)
    costrows=[];costmap={x['window_id']:x for x in load(root/'locked_predictions/component_costs.json')}
    scoretiming=load(root/'locked_predictions/score_timings.json')
    for _,r in frame.iterrows():
        for name in method_names:
            cost=method_components(name,costmap[r.window_id]);scoring=scoretiming['seconds'].get(name,0.)/scoretiming['rows']
            cost['total_component_seconds']+=scoring;cost['additional_to_forecast_seconds']+=scoring
            costrows.append(dict(window_id=r.window_id,dataset_id=r.dataset_id,method=name,amortized_scoring_seconds=scoring,**cost))
    csv(out/'method_component_costs.csv',costrows)
    # Calibration bins fixed from training predictions, never fit on test losses.
    devpred=pd.read_csv(root/'calibration/development_predictions.csv');calibration=[]
    for name in list(models)+['fpa_rq_full','mc_rq_full','plugin_risk']:
        reference=devpred[(devpred.method==name)&(devpred.split=='train')].score.to_numpy()
        edges=np.unique(np.quantile(reference,[.25,.5,.75]));bins=np.searchsorted(edges,frame[name].to_numpy(),side='right')
        for b in range(len(edges)+1):
            keep=bins==b
            if keep.any():calibration.append(dict(method=name,bin=b,N=int(keep.sum()),mean_predicted=float(frame.loc[keep,name].mean()),mean_observed=float(y[keep].mean()),
                scope='Train-score quantile edges fixed; descriptive mean realized MASE per bin, not TSFM event calibration'))
    csv(out/'calibration_bins.csv',calibration)
    # Rank changes explain the fixed candidate; no case is removed or used to tune.
    ra=rankdata(frame[primary]);rb=rankdata(frame[best_sga]);reclass=[]
    for i,r in frame.iterrows():reclass.append(dict(window_id=r.window_id,dataset_id=r.dataset_id,series_id=r.series_id,MASE=r.MASE,
        candidate_rank=ra[i],SGA_rank=rb[i],rank_change=ra[i]-rb[i],candidate_score=r[primary],SGA_score=r[best_sga],
        fpa_rq=r.fpa_rq_full,fpa_between=r.fpa_between_full,MASE_first_step=r.MASE_first_step,MASE_post=r.MASE_post))
    csv(out/'reclassification_all_sources.csv',reclass);csv(out/'benchmark_per_window.csv',frame)
    secondary=[]
    for name in ['fpa_rq_full','fpa_rq_post','fpa_between_full','fpa_between_post','mc_rq_full','mc_rq_post','exact_q_first_loss']:
        for target in ['MASE','MASE_post','MASE_first_step']:
            secondary.append(dict(method=name,target=target,scope='predefined descriptive first-coordinate/suffix diagnostic, no refitting',**ranking_metrics(frame[name],frame[target])))
    csv(out/'strict_postfork_and_first_step_diagnostics.csv',secondary)
    # All cuts fixed from training features; subgroup results stay descriptive.
    development=pd.read_csv(root/'calibration/development_features_and_losses.csv')
    regime_rows=[]
    for field in ['seasonal_over_iqr','trend_iqr','sd_mase']:
        threshold=float(development.loc[development.split=='train',field].median())
        for side,keep in [('low',frame[field].to_numpy()<=threshold),('high',frame[field].to_numpy()>threshold)]:
            if keep.sum()<2:continue
            a=ranking_metrics(frame.loc[keep,primary],y[keep]);b=ranking_metrics(frame.loc[keep,baseline],y[keep])
            regime_rows.append(dict(regime=field,side=side,train_only_threshold=threshold,N=int(keep.sum()),candidate=primary,baseline=baseline,
                candidate_AURC=a['AURC'],baseline_AURC=b['AURC'],delta_AURC=a['AURC']-b['AURC'],
                datasets=';'.join(f'{d}:{int(np.sum(keep&(datasets==d)))}' for d in sorted(set(datasets))),
                scope='Predefined context cuts, exploratory subgroup characterization; no refit/selection, no simultaneous inference.'))
    csv(out/'predefined_context_regimes.csv',regime_rows)
    comp={x['comparison']:x for x in comparisons}
    passive_methods=manifest['passive_baseline_candidates'];best_test=min(passive_methods,key=lambda name:ranking_metrics(frame[name],y)['AURC'])
    verdicts=dict(primary_candidate=primary,selected_passive_baseline=baseline,best_SGA=best_sga,FPA_alone=fpa,matched_passive=matched,
        FPA_alone_vs_SGA='robust_in_this_panel' if comp['FPA_alone']['robust_in_this_panel'] else 'not_established',
        incremental_performance='robust_in_this_panel' if comp['primary']['robust_in_this_panel'] and comp['primary_vs_SGA']['robust_in_this_panel'] else 'not_established',
        intervention_attribution='supported_by_matched_comparison_in_this_panel' if comp['matched_paths_capacity']['robust_in_this_panel'] and comp['matched_group_only']['robust_in_this_panel'] else 'not_established',
        attribution_scope='Main combo uses additional forced640 beyond passive640 if selected; matched7-feature comparison has640 additional paths on both sides. Do not equate these two contrasts.',
        raw_rq_calibration='descriptive bins and real-risk RMSE, no universal real-law calibration guarantee',
        time_matched_efficiency='not_established_no_time_matched_control',best_test_passive_descriptive=best_test,
        candidate_beats_best_test_passive_descriptively=ranking_metrics(frame[primary],y)['AURC']<ranking_metrics(frame[best_test],y)['AURC'],
        N=len(frame),planned_N=64,technical_exclusions=64-len(frame),datasets=len(set(datasets)),sample_design_adequate=adequate,selection_fixed_before_test=True,
        limitations=['Conditional intervals hold fitted models and train/validation selection fixed.','Original channels may correlate within datasets.','One fixed checkpoint/policy/horizon and historical calendar anchor.','New source IDs are not necessarily absent from pretraining.','Secondary intervals are not simultaneous multiple-comparison guarantees.','Selective-risk gain is not a forecast improvement.'])
    save(out/'verdicts.json',verdicts)
    save(out/'receipt.json',dict(status='complete',seconds=time.perf_counter()-begin,predictions_lock_sha256=sha(root/'predictions_lock.json'),
        target_access_started_sha256=sha(root/'target_access_started.json'),test_sources=len(frame),methods=len(method_names),training_or_selection_after_test=False,
        loss_hash=hashlib.sha256(frame.MASE.to_numpy().tobytes()).hexdigest(),shared_loss_identical_across_methods=True))
    finalize(out,root/'evaluation');print('FIXED_PROSPECTIVE_EVALUATION_COMPLETE',verdicts,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);evaluate(p.parse_args().root.resolve())
