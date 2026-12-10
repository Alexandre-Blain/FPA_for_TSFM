"""Bounded historical-development ablations, no new model generation."""
from __future__ import annotations
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from scientific_batch_store import ScientificBatchStore,atomic_json,sha256,seed_for
from chronos_offline_risk_features import context_signal,future_signal,crossfit_risk
from chronos_sga_audit import audit_metrics
from ensemble_store import read_snapshot


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def checked(path):
    marker=load(path/'complete.json')
    if marker['status']!='complete':raise ValueError('Unfinalized input')
    for name,h in marker['files'].items():
        if sha256(path/name)!=h:raise ValueError('Historical input changed: '+str(path/name))
    return marker


def main(args):
    run=args.root.resolve();history=args.history.resolve();store=ScientificBatchStore(run)
    config=load(run/'protocol.json')['config'];start=time.perf_counter()
    if (run/'C_complete.json').exists():raise FileExistsError('C already complete')
    inputs={}
    for name in ['calibration','locked_predictions','evaluation']:
        checked(history/name);inputs[name]=sha256(history/name/'complete.json')
    dev=pd.read_csv(history/'calibration/development_features_and_losses.csv',float_precision='round_trip')
    test=pd.read_csv(history/'locked_predictions/test_features.csv',float_precision='round_trip')
    observed=pd.read_csv(history/'evaluation/benchmark_per_window.csv',float_precision='round_trip')
    test=test.merge(observed[['window_id','MASE']],on='window_id',validate='one_to_one')
    frame=pd.concat([dev,test],ignore_index=True)
    if frame.duplicated(['dataset_id','series_id']).any():raise ValueError('Repeated original source requires grouping all origins')
    cohort={w['window_id']:w for n in ['development_cohort.json','test_cohort.json'] for w in load(history/n)['windows']}
    blocks=dict(context=['ctx_std','ctx_diff','ctx_acf1','ctx_acfseason','ctx_spectral_entropy',
                          'ctx_permutation_entropy','ctx_tied_triples','ctx_trend','ctx_zero_fraction'],
                passive=['mc_rq_full','sd_mase','interval80_mase','passive_between_full','local_entropy'],
                fpa=['fpa_rq_full','fpa_between_full','fpa_rq_post','fpa_between_post','post_vector_between'],
                sga=['sga','sga_strong'],
                signal=[f'band_energy{i}' for i in range(5)],
                geometry=['path_diversity','path_distance90','covariance_concentration','path_abs_increment'])
    methods={'context':['context'],'passive':['passive'],'context_passive':['context','passive'],
             'context_passive_signal':['context','passive','signal'],
             'context_passive_geometry':['context','passive','geometry'],
             'context_passive_fpa':['context','passive','fpa'],
             'context_passive_sga':['context','passive','sga'],
             'context_passive_fpa_sga':['context','passive','fpa','sga']}
    protocol=dict(status='frozen_before_new_features_and_fits',inputs=inputs,blocks=blocks,methods=methods,
                  sources=frame[['window_id','dataset_id','series_id']].to_dict('records'),folds=config['development_folds'],
                  alphas=config['ridge_alphas'],seed=seed_for(config['master_seed'],'C_folds')%(2**32),
                  target='raw MASE only',scope='ALL historical sources are development; previously revealed 64 included',
                  no_backtests_or_hidden_state_invented=True,code={str(p.relative_to(ROOT)):sha256(p) for p in
                    [Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_offline_risk_features.py']})
    if (run/'C_protocol.json').exists():
        if load(run/'C_protocol.json')!=protocol:raise ValueError('C protocol changed')
    else:atomic_json(run/'C_protocol.json',protocol)
    with np.load(history/'contexts_with_test.npz') as contexts:
        for i,row in frame.iterrows():
            key='C_features_'+row.window_id
            ready=store.read(key)
            if ready is None:
                w=cohort[row.window_id];context=contexts[row.window_id]
                import hashlib
                if hashlib.sha256(context.tobytes()).hexdigest()!=w['context_sha256']:
                    raise ValueError('Historical context changed')
                if row.split in ['train','validation']:
                    source=history/'historical_forecasts'/f'{row.window_id}.npz'
                    with np.load(source) as a:paths=a['values'].copy()
                else:
                    directory=history/'test_acquisition/test'/row.window_id;m=load(directory/'complete.json')
                    snap=read_snapshot(directory/'ensembles',m['object_ids'],m['scope'])
                    if snap['manifest_sha256']!=m['manifest_sha256'] or snap['snapshot_id']!=m['snapshot_id']:
                        raise ValueError('Historical snapshot changed')
                    records={meta['identity']['label']:a for meta,a in snap['records']}
                    paths=records['common_forecast_N60']['values']
                    source=directory/'complete.json'
                ready=dict(**context_signal(context,row.seasonal_scale,int(row.lag)),
                           **future_signal(paths,row.seasonal_scale),input_sha256=sha256(source))
                store.publish(key,ready)
            for k,v in ready.items():
                if k!='input_sha256':frame.loc[i,k]=v
    y=frame.MASE.to_numpy();metrics=[];models={}
    for name,families in methods.items():
        columns=[v for f in families for v in blocks[f]]
        pred,fold,model=crossfit_risk(frame[columns],y,frame.dataset_id,frame.series_id,
                                     config['ridge_alphas'],config['development_folds'],protocol['seed'])
        frame['risk_'+name]=pred;frame['outer_fold']=fold;models[name]=dict(features=columns,models=model)
        for dataset in ['ALL',*sorted(frame.dataset_id.unique())]:
            mask=np.ones(len(frame),bool) if dataset=='ALL' else frame.dataset_id.eq(dataset).to_numpy()
            metrics.append(dict(method=name,dataset_id=dataset,features=len(columns),
                                risk_MSE=float(np.mean((pred[mask]-y[mask])**2)),
                                **audit_metrics(pred[mask],y[mask])))
    # Conditional bootstrap of locked OOF predictions: no fitting in resamples.
    rng=np.random.default_rng(seed_for(config['master_seed'],'C_bootstrap'));comparisons=[]
    strata=[np.flatnonzero(frame.dataset_id.eq(d)) for d in sorted(frame.dataset_id.unique())]
    baseline='context_passive'
    for name in [n for n in methods if n not in ['context','passive',baseline]]:
        deltas=[]
        for _ in range(config['development_bootstrap']):
            ix=np.concatenate([rng.choice(s,len(s),replace=True) for s in strata])
            deltas.append(audit_metrics(frame['risk_'+name].to_numpy()[ix],y[ix])['AURC']-
                          audit_metrics(frame['risk_'+baseline].to_numpy()[ix],y[ix])['AURC'])
        comparisons.append(dict(candidate=name,baseline=baseline,CI95_low=float(np.quantile(deltas,.025)),
                                CI95_high=float(np.quantile(deltas,.975)),bootstrap=config['development_bootstrap'],
                                scope='conditional development source bootstrap, fixed OOF models, channel dependence unresolved'))
    frame.to_csv(run/'C_development_features_predictions.csv',index=False,lineterminator='\n')
    pd.DataFrame(metrics).to_csv(run/'C_metrics.csv',index=False,lineterminator='\n')
    pd.DataFrame(comparisons).to_csv(run/'C_comparisons.csv',index=False,lineterminator='\n')
    atomic_json(run/'C_models.json',models)
    atomic_json(run/'C_complete.json',dict(status='complete',sources=len(frame),datasets=int(frame.dataset_id.nunique()),
                methods=len(methods),seconds=time.perf_counter()-start,scope='exploratory development only',
                files={n:sha256(run/n) for n in ['C_protocol.json','C_development_features_predictions.csv',
                                                'C_metrics.csv','C_comparisons.csv','C_models.json']}))
    print('C_COMPLETE',len(frame),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--history',type=Path,default=ROOT/'result/sga_risk_night_20261207T182651Z')
    main(p.parse_args())
