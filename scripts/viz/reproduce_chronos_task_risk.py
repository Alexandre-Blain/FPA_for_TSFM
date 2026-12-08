"""Reproduce finalized risk predictions/statistics from compact tables, offline."""
from pathlib import Path
import argparse, sys, tempfile
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/viz'),str(ROOT/'code/chronos_fpa')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from analyze_chronos_task_risk import load, sha, save, csv, checked, finalize, all_scores
from chronos_task_risk import fit_raw_risk


def metrics(score,loss):
    # Independent literal implementation, including expected permutation at ties.
    order=np.argsort(np.asarray(score),kind='stable');s=np.asarray(score)[order];y=np.asarray(loss,float)[order].copy();n=len(y)
    for value in np.unique(s):
        mask=s==value;y[mask]=y[mask].mean()
    r=np.cumsum(y)/np.arange(1,n+1);x=np.arange(1,n+1)/n
    oracle=np.trapezoid(np.cumsum(np.sort(loss))/np.arange(1,n+1),x)
    random=np.mean(loss)*(1-1/n);area=np.trapezoid(r,x)
    return dict(AURC=area,NEAURC=(area-oracle)/(random-oracle),oracle_AURC=oracle,random_AURC=random,
                risk25=r[int(np.ceil(n*.25))-1],risk50=r[int(np.ceil(n*.5))-1],risk75=r[int(np.ceil(n*.75))-1])


def main(root):
    for name in ['calibration','locked_predictions','evaluation','compact_exports']:checked(root/name)
    destination=root/'reproduction'
    if destination.exists():raise FileExistsError('Reproduction already finalized')
    out=Path(tempfile.mkdtemp(prefix='.reproduction_pending_',dir=root))
    dev=pd.read_csv(root/'calibration/development_features_and_losses.csv',float_precision='round_trip')
    frame=pd.read_csv(root/'evaluation/benchmark_per_window.csv',float_precision='round_trip')
    features=pd.read_csv(root/'locked_predictions/test_features.csv',float_precision='round_trip')
    predictions=pd.read_csv(root/'locked_predictions/predictions.csv',float_precision='round_trip')
    manifest=load(root/'manifest.json');models=load(root/'calibration/models.json');cdfs=load(root/'calibration/CDF_references.json')
    train=dev.split.eq('train');val=dev.split.eq('validation');refitted={};rows=[]
    for name,item in models.items():
        x=dev[item['features']].to_numpy(float)
        model=fit_raw_risk(x[train],dev.loc[train,'MASE'],x[val],dev.loc[val,'MASE'],manifest['alphas'])
        assert model['alpha']==item['model']['alpha']
        np.testing.assert_allclose(model['coefficient'],item['model']['coefficient'],rtol=1e-10,atol=1e-11)
        refitted[name]=dict(features=item['features'],model=model)
    scores,_=all_scores(features,refitted,cdfs)
    assert features.window_id.tolist()==predictions.window_id.tolist()==frame.window_id.tolist()
    for name,score in scores.items():
        error=float(np.max(abs(score-predictions[name].to_numpy())))
        np.testing.assert_allclose(score,predictions[name],rtol=1e-10,atol=1e-11)
        rows.append(dict(check='refit_prediction',method=name,max_abs_error=error))
    saved=pd.read_csv(root/'evaluation/risk_metrics.csv',float_precision='round_trip')
    for _,r in saved.iterrows():
        if r.dataset_id=='MACRO_EQUAL_DATASET':continue
        keep=np.ones(len(frame),bool) if r.dataset_id=='ALL' else frame.dataset_id.eq(r.dataset_id).to_numpy()
        actual=metrics(frame.loc[keep,r.method].to_numpy(),frame.loc[keep,r.target].to_numpy())
        error=max(abs(actual[k]-r[k]) for k in actual)
        for k,value in actual.items():np.testing.assert_allclose(value,r[k],rtol=1e-11,atol=1e-12)
        rows.append(dict(check='independent_literal_metrics',method=r.method,target=r.target,dataset_id=r.dataset_id,max_abs_error=error))
    comparisons=pd.read_csv(root/'evaluation/paired_comparisons.csv',float_precision='round_trip')
    ds=frame.dataset_id.to_numpy();strata=[np.flatnonzero(ds==d) for d in np.unique(ds)]
    for _,r in comparisons.iterrows():
        rng=np.random.default_rng(int(r.bootstrap_seed));deltas=[]
        for _ in range(int(r.bootstrap_repeats)):
            ix=np.concatenate([rng.choice(s,len(s),replace=True) for s in strata]);y=frame.MASE.to_numpy()[ix]
            deltas.append(metrics(frame[r.candidate].to_numpy()[ix],y)['AURC']-metrics(frame[r.baseline].to_numpy()[ix],y)['AURC'])
        ci=np.quantile(deltas,[.025,.975]);np.testing.assert_allclose(ci,[r.CI95_low,r.CI95_high],atol=1e-12,rtol=1e-11)
        rows.append(dict(check='independent_bootstrap_CI',method=r.comparison,max_abs_error=float(np.max(abs(ci-[r.CI95_low,r.CI95_high])))))
    # Reconstruct real losses from the sealed observations and common saved f.
    alignment=pd.read_csv(root/'evaluation/target_alignment_and_exclusions.csv')
    import hashlib
    with np.load(root/'evaluation/sealed_observed_targets.npz') as ys,np.load(root/'locked_predictions/fixed_forecasts.npz') as fs:
        for _,r in frame.iterrows():
            y=ys[r.window_id];f=fs[r.window_id]
            assert hashlib.sha256(y.tobytes()).hexdigest()==alignment.set_index('window_id').loc[r.window_id,'future_sha256']
            np.testing.assert_allclose(np.mean(abs(y-f))/r.seasonal_scale,r.MASE,atol=1e-12,rtol=1e-12)
    csv(out/'reproduction_checks.csv',rows)
    save(out/'receipt.json',dict(status='complete',new_model_draws=0,checks=len(rows),model_refits=len(refitted),
        max_abs_error=max(r['max_abs_error'] for r in rows),independent_metric_and_bootstrap_implementation=True,
        sources={str(p.relative_to(root)):sha(p) for p in [root/'manifest.json',root/'calibration/complete.json',root/'locked_predictions/complete.json',root/'evaluation/complete.json']},
        scope='Numerical refit/statistical reproduction from compact features, sealed real losses and fixed forecasts. Raw trajectory-to-feature verification is the separate finalized acquisition review. No new performance selection.'))
    finalize(out,destination);print('COMPACT_STATISTICAL_REPRODUCTION_COMPLETE',len(rows),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);main(p.parse_args().root.resolve())
