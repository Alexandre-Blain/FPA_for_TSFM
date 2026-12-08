"""Lock small risk models and predictions WITHOUT opening prospective targets."""
from __future__ import annotations
import argparse,hashlib,json,tempfile,time
from datetime import datetime,timezone
from pathlib import Path
from types import SimpleNamespace
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from results_io import save_json,publish_directory
from ensemble_store import read_snapshot
from chronos_task_risk import functional_loss,fit_raw_risk,predict_risk,robust_design,development_cdf
from chronos_task_risk_review import reviewed_features
from chronos_methodological import ranking_metrics
from chronos_discovery import sga_author_code
from collect_chronos_task_risk import clean


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def csv(p,x):pd.DataFrame(x).to_csv(p,index=False,lineterminator='\n')
def save(p,x):save_json(p,clean(x))


def finalize(directory,destination):
    save(directory/'complete.json',dict(status='complete',created_utc=datetime.now(timezone.utc).isoformat(),
        files={p.name:sha(p) for p in directory.iterdir() if p.is_file()}))
    publish_directory(directory,destination)


def checked(directory):
    m=load(directory/'complete.json')
    if m['status']!='complete':raise ValueError('Unfinalized analysis checkpoint')
    for n,h in m['files'].items():
        if sha(directory/n)!=h:raise ValueError('Finalized analysis file changed: '+n)
    return m


def acquire_rows(root,phase):
    manifest=load(root/'manifest.json');cohort=load(root/('development_cohort.json' if phase=='development' else 'test_cohort.json'))['windows']
    ids=manifest['windows_development' if phase=='development' else 'windows_test']
    if [w['window_id'] for w in cohort]!=ids:raise ValueError('Frozen cohort order changed')
    context_file=root/('contexts.npz' if phase=='development' else 'test_acquisition/contexts.npz')
    with np.load(context_file) as data:contexts={w['window_id']:data[w['window_id']].copy() for w in cohort}
    rows=[];costs=[];components=[];checks=[];forecasts={};sources={}
    for w in cohort:
        wid=w['window_id'];d=root/phase/wid if phase=='development' else root/'test_acquisition/test'/wid
        marker=load(d/'complete.json')
        if marker['status']!='complete':raise ValueError('Incomplete acquisition window')
        for n,h in marker['metadata_sha256'].items():
            if sha(d/n)!=h:raise ValueError('Changed finalized window file: '+n)
        snap=read_snapshot(d/'ensembles',marker['object_ids'],marker['scope'])
        if snap['snapshot_id']!=marker['snapshot_id'] or snap['manifest_sha256']!=marker['manifest_sha256']:raise ValueError('Acquisition snapshot changed')
        records={m['identity']['label']:a for m,a in snap['records']};r=load(d/'result.json');alloc=r['allocation']
        with np.load(d/'fixed_forecast.npz') as data:point=data['forecast'].copy()
        if hashlib.sha256(point.tobytes()).hexdigest()!=r['forecast_sha256']:raise ValueError('Forecast changed')
        context=contexts[wid]
        if hashlib.sha256(context.tobytes()).hexdigest()!=w['context_sha256']:raise ValueError('Context changed')
        scale=float(np.mean(abs(context[w['lag']:].astype(float)-context[:-w['lag']])))
        if not np.isclose(scale,w['seasonal_scale'],atol=1e-12,rtol=1e-12):raise ValueError('Context MASE convention changed')
        forced=[records[f'forced_block{b}'] for b in (0,1)];mc=[records[f'independent_natural_block{b}'] for b in (0,1)]
        lookup={int(t):i for i,t in enumerate(alloc['token_ids'])}
        c=SimpleNamespace(context=context,window=w,iqr=w['context_iqr'],probabilities=np.array(alloc['q50']),
            labels=lambda a:np.array([lookup[int(t)] for t in a['tokens'][:,0]],dtype=np.int64))
        if phase=='development':
            with np.load(root/'historical_forecasts'/f'{wid}.npz') as data:natural=data['values'].copy();entropy=data['top20_entropy'].copy()
        else:
            natural=records['common_forecast_N60']['values']
            with np.load(d/'forecast_sga.npz') as data:entropy=data['top20_entropy'].copy()
        graph_scores=[sga_author_code(natural[i:i+20],entropy[i:i+20],scale)['sga_author_code'] for i in (0,20,40)]
        mc_values=np.concatenate([a['values'] for a in mc])
        with np.load(d/'extra_sga.npz') as data:extra_entropy=data['top20_entropy'].copy()
        graph_scores_extra=[sga_author_code(mc_values[i:i+20],extra_entropy[i:i+20],scale)['sga_author_code'] for i in range(0,len(mc_values)-19,20)]
        sga=float(np.mean(graph_scores));strong=float(np.mean(graph_scores+graph_scores_extra))
        assert abs(sga-r['features']['sga'])<1e-10 and abs(strong-r['features']['sga_strong'])<1e-10
        review_start=time.perf_counter()
        row,comp=reviewed_features(c,point,natural,mc,forced,np.array(alloc['group_labels']),np.array(alloc['masses']),np.array(alloc['token_ids']),sga,strong)
        review_seconds=time.perf_counter()-review_start
        row['exact_q_first_loss']=float(np.array(alloc['q50'])@abs(np.array(alloc['decoded_values'])-float(point[0]))/scale)
        row['sampled_fpa_first_loss']=32*row['fpa_rq_full']-31*row['fpa_rq_post']
        keys=['window_id','dataset_id','series_id','split','context_sha256','source_sha256','forecast_origin','seasonal_scale','context_iqr','lag']
        rows.append(dict(**{k:w[k] for k in keys},forecast_sha256=r['forecast_sha256'],policy='q50_valid_mask_T1_topk50_ties_topp1',**row))
        costs.append(dict(window_id=wid,dataset_id=w['dataset_id'],phase=phase,**r['costs'],review_feature_seconds=review_seconds,paths_forced=r['paths_forced'],paths_extra_natural=r['paths_extra_natural'],paths_forecast=60))
        components.append(dict(window_id=wid,token_ids=alloc['token_ids'],q50=alloc['q50'],group_labels=alloc['group_labels'],masses=alloc['masses'],components=comp))
        checks.append(dict(window_id=wid,phase=phase,SGA_error=abs(sga-r['features']['sga']),strong_SGA_error=abs(strong-r['features']['sga_strong']),
            fpa_rq_error=abs(row['fpa_rq_full']-r['features']['fpa_rq_full']),
            forced_B_numerical_change=row['fpa_between_full']-r['features']['fpa_between_full'],
            passive_B_control_variate_change=row['passive_between_full']-r['features']['passive_between_full'],
            post_vector_numerical_change=row['post_vector_between']-r['features']['post_vector_between'],
            finalized_objects=len(snap['records']),paths_verified=sum(len(a['tokens']) for _,a in snap['records'])))
        forecasts[wid]=point;sources[wid]=dict(marker_sha256=sha(d/'complete.json'),snapshot_id=snap['snapshot_id'],result_sha256=sha(d/'result.json'))
    return pd.DataFrame(rows),costs,components,checks,forecasts,sources


def all_scores(frame,models,cdfs,timings=None):
    scores={name:frame[name].to_numpy(float) for name in cdfs['raw_methods']};raw={}
    for name,item in models.items():
        started=time.perf_counter()
        prediction,unclipped=predict_risk(item['model'],frame[item['features']].to_numpy(float));scores[name]=prediction;raw[name]=unclipped
        if timings is not None:timings[name]=time.perf_counter()-started
    for name,sga in [('rank_sga_fpa','sga'),('rank_strong_sga_fpa','sga_strong')]:
        started=time.perf_counter()
        scores[name]=.5*(development_cdf(cdfs[sga],frame[sga])+development_cdf(cdfs['fpa_rq_full'],frame.fpa_rq_full))
        if timings is not None:timings[name]=time.perf_counter()-started
    return scores,raw


def selection_key(name,metrics):
    # Ties prefer original smaller acquisition; every candidate still reported.
    additional=1280 if name=='combo' else (640 if name not in ['sga','sd_mase','plugin_risk','sga_cal','sd_cal','plugin_cal','conv_base'] else 0)
    return metrics[name]['AURC'],additional,name


def fit(root):
    destination=root/'calibration'
    if destination.exists():raise FileExistsError('Calibration already finalized')
    begin=time.perf_counter();out=Path(tempfile.mkdtemp(prefix='.calibration_pending_',dir=root))
    frame,costs,components,checks,forecasts,sources=acquire_rows(root,'development');manifest=load(root/'manifest.json')
    if frame.window_id.nunique()!=112 or len(frame[['dataset_id','series_id']].drop_duplicates())!=112:raise ValueError('Training/validation original-source overlap')
    # Only OLD train/validation outcomes are opened; future test files absent.
    old=ROOT/'result/incremental_campaign_20261126T132759Z';targets={}
    with np.load(old/'sealed_targets.npz') as data:
        for wid in frame.window_id:targets[wid]=data[wid].copy()
    frame['MASE']=[functional_loss(targets[r.window_id][None],forecasts[r.window_id],r.seasonal_scale)[0] for _,r in frame.iterrows()]
    frame['MAE_IQR']=[functional_loss(targets[r.window_id][None],forecasts[r.window_id],r.context_iqr)[0] for _,r in frame.iterrows()]
    train=frame.split.eq('train');val=frame.split.eq('validation');y=frame.MASE.to_numpy()
    if train.sum()!=80 or val.sum()!=32:raise ValueError('Frozen train/validation counts violated')
    models={}
    for name,columns in manifest['models'].items():
        started=time.perf_counter()
        x=frame[columns].to_numpy(float);model=fit_raw_risk(x[train],y[train],x[val],y[val],manifest['alphas'])
        models[name]=dict(features=columns,model=model,fit_seconds=time.perf_counter()-started)
    cdfs={k:frame.loc[train,k].tolist() for k in ['sga','sga_strong','fpa_rq_full']};cdfs['raw_methods']=manifest['raw_methods']
    score_timings={};scores,raw=all_scores(frame,models,cdfs,score_timings)
    metrics={name:ranking_metrics(s[val],y[val]) for name,s in scores.items()}
    primary=min(manifest['primary_candidate_selection'],key=lambda name:selection_key(name,metrics))
    passive=min(manifest['passive_baseline_candidates'],key=lambda name:selection_key(name,metrics))
    sga=min(['sga','sga_strong','sga_cal','sga_strong_cal'],key=lambda name:selection_key(name,metrics))
    fpa=min(['fpa_rq_full','fpa_cal'],key=lambda name:selection_key(name,metrics))
    selection=dict(primary_candidate=primary,primary_baseline=passive,best_SGA=sga,FPA_alone=fpa,criterion='Validation trapezoid AURC; ridge lambdas selected by validation raw-loss MSE; no test outcomes',
        train_N=int(train.sum()),validation_N=int(val.sum()),observed_test_targets_read=False)
    csv(out/'development_features_and_losses.csv',frame);csv(out/'feature_reconstruction_checks.csv',checks)
    csv(out/'validation_metrics.csv',[dict(method=k,**v,raw_RMSE=float(np.sqrt(np.mean((scores[k][val]-y[val])**2)))) for k,v in metrics.items()])
    csv(out/'development_predictions.csv',[dict(window_id=frame.iloc[i].window_id,split=frame.iloc[i].split,method=k,score=float(s[i]),raw_score=float(raw[k][i]) if k in raw else float(s[i])) for k,s in scores.items() for i in range(len(frame))])
    save(out/'models.json',models);save(out/'CDF_references.json',cdfs);save(out/'selection.json',selection);save(out/'group_components.json',components);save(out/'component_costs.json',costs)
    save(out/'score_timings.json',dict(rows=len(frame),seconds=score_timings,scope='Actual batch scoring CPU wall times; training/validation fitting measured separately per model.'))
    save(out/'receipt.json',dict(status='complete',seconds=time.perf_counter()-begin,acquisition_sources=sources,manifest_sha256=sha(root/'manifest.json'),
        estimator_addendum_sha256=sha(root/'feature_estimator_addendum.json'),old_development_target_archive_sha256=sha(old/'sealed_targets.npz'),new_test_targets_read=False))
    finalize(out,destination)
    save(root/'prediction_protocol_lock.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),calibration_complete_sha256=sha(destination/'complete.json'),
        manifest_sha256=sha(root/'manifest.json'),selection=selection,observed_test_targets_read=False,
        sources={p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__).resolve(),ROOT/'code/chronos_fpa/analysis/chronos_task_risk.py',ROOT/'code/chronos_fpa/analysis/chronos_task_risk_review.py']}))
    print('CALIBRATION_AND_SELECTION_LOCKED',selection,flush=True)


def predict(root):
    destination=root/'locked_predictions'
    if destination.exists():raise FileExistsError('Predictions already finalized')
    checked(root/'calibration');lock=load(root/'prediction_protocol_lock.json')
    if sha(root/'calibration/complete.json')!=lock['calibration_complete_sha256'] or sha(root/'manifest.json')!=lock['manifest_sha256']:raise ValueError('Prediction protocol changed')
    for n,h in lock['sources'].items():
        if sha(ROOT/n)!=h:raise ValueError('Predictor source changed after lock')
    out=Path(tempfile.mkdtemp(prefix='.predictions_pending_',dir=root));frame,costs,components,checks,forecasts,sources=acquire_rows(root,'test')
    models=load(root/'calibration/models.json');cdfs=load(root/'calibration/CDF_references.json');score_timings={};scores,raw=all_scores(frame,models,cdfs,score_timings)
    csv(out/'test_features.csv',frame);csv(out/'feature_reconstruction_checks.csv',checks)
    predictions=frame[['window_id','dataset_id','series_id','forecast_sha256','policy']].copy()
    for name,s in scores.items():predictions[name]=s
    csv(out/'predictions.csv',predictions)
    csv(out/'raw_unclipped_predictions.csv',[dict(window_id=frame.iloc[i].window_id,method=name,score=float(s[i])) for name,s in raw.items() for i in range(len(frame))])
    designs=[]
    for name,item in models.items():
        z,_=robust_design(frame[item['features']].to_numpy(float),item['model']['preprocessing'])
        z=z-np.array(item['model']['zmean'])
        for i in range(len(frame)):
            designs.append(dict(window_id=frame.iloc[i].window_id,method=name,**{'z'+str(j):float(v) for j,v in enumerate(z[i])}))
    csv(out/'preprocessed_model_features.csv',designs)
    with (out/'fixed_forecasts.npz').open('xb') as f:np.savez_compressed(f,**forecasts)
    save(out/'group_components.json',components);save(out/'component_costs.json',costs)
    save(out/'score_timings.json',dict(rows=len(frame),seconds=score_timings,scope='Measured batch scoring per method, amortize by64 only as labeled component reconstruction, never a standalone deployment timer.'))
    save(out/'receipt.json',dict(status='complete',acquisition_sources=sources,prediction_protocol_lock_sha256=sha(root/'prediction_protocol_lock.json'),
        test_targets_read=False,selection=lock['selection'],forecast_policy='one natural N60 mean per source, common to every method'))
    finalize(out,destination)
    save(root/'predictions_lock.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),predictions_sha256=sha(destination/'predictions.csv'),
        checkpoint_complete_sha256=sha(destination/'complete.json'),prediction_protocol_lock_sha256=sha(root/'prediction_protocol_lock.json'),
        observed_test_targets_read=False,next_step='Only now may evaluation extract observed futures; no more fitting or selection.'))
    print('PROSPECTIVE_PREDICTIONS_LOCKED',len(frame),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('--phase',choices=['fit','predict'],required=True);a=p.parse_args()
    fit(a.root.resolve()) if a.phase=='fit' else predict(a.root.resolve())
