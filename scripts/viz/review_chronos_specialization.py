"""Same-target precision and biased full-target proxy error from finalized runs."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
from pathlib import Path
import sys,tempfile
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from analyze_chronos_specialization import (load,save,sha,csv,finalize,read_reference,coefficient)
from chronos_numerical_partitions import partition
from chronos_partition_uncertainty import reference_covariance
from chronos_full_token_information import between,coarsen_matrix
from analyze_chronos_replication import balanced_weights,source_indices
from results_io import publish_directory

PARTITIONS=['numeric_quantile','prob_top','numeric_dp'];NATURAL=['natural_ipw_distance','natural_ht_centered','natural_poststratified']


def reference_targets(run,w):
    t,q,v,p,paths,context,receipt=read_reference('P',run,w)
    greedy=load(run/'reference'/w['window_id']/'query.json')['greedy'];names=['full']+PARTITIONS
    labels={name:partition(name,t,q,v,9,greedy=greedy) for name in PARTITIONS}
    coefficients=np.array([coefficient(q)-np.diag(q)]+[coefficient(q,labels[name]) for name in PARTITIONS])
    results=[]
    for block in (0,1):
        z=(paths[block,:,:,1:23].astype(float)-float(context[-1]))/w['context_iqr'];results.append(reference_covariance(list(z),coefficients))
    return names,results,receipt


def bootstrap_errors(estimates,r0,r1,se0,se1,datasets,repeats=1999,seed=2026120615,source=True,repetitions=True,reference_scale=1.):
    """Fixed-dataset/source + independent model-repetition + shared-reference sensitivity.

    Scalar normal reference perturbations approximate whole-path jackknife
    uncertainty. They are shared across competing estimators of this SAME target.
    Negative corrected MSE values are retained; no clipping or omitted slow reps.
    """
    rng=np.random.default_rng(seed);m,s,r=estimates.shape;weights=balanced_weights(datasets)
    ix=source_indices(datasets,repeats,rng) if source else np.tile(np.arange(s),(repeats,1))
    refs=[r0[None,:]+reference_scale*rng.normal(size=(repeats,s))*se0[None,:],r1[None,:]+reference_scale*rng.normal(size=(repeats,s))*se1[None,:]]
    natural_ix=rng.integers(r,size=(repeats,s,r)) if repetitions else np.broadcast_to(np.arange(r),(repeats,s,r))
    corrected=np.empty((repeats,m));naive=np.empty_like(corrected)
    for method in range(m):
        ids=natural_ix if method<3 or not repetitions else rng.integers(r,size=(repeats,s,r))
        selected=estimates[method][np.arange(s)[None,:,None],ids]
        e0=selected-refs[0][:,:,None];e1=selected-refs[1][:,:,None]
        c=np.mean(e0*e1,axis=-1);n=np.mean(((e0+e1)/2)**2,axis=-1)
        corrected[:,method]=np.take_along_axis(c,ix,axis=1)@weights;naive[:,method]=np.take_along_axis(n,ix,axis=1)@weights
    return corrected,naive


def summarize_target(records,target,out,repeats,seed):
    data=pd.DataFrame(records);methods=NATURAL+([target] if target!='full' else ['uniform_full']+['proxy_'+p for p in PARTITIONS])
    # All methods compared on the identical complete paired source/repetition panel.
    ids=sorted(set.intersection(*(set(data.loc[data.method==method,'window_id']) for method in methods)))
    counts=data.groupby(['window_id','method']).rep.nunique();ids=[w for w in ids if all(counts.get((w,m),0)==repeats for m in methods)]
    if not ids:raise ValueError('No complete paired benchmark contexts for '+target)
    shared=data[data.window_id.isin(ids)];base=shared.drop_duplicates('window_id').set_index('window_id').loc[ids]
    ds=base.dataset_id.to_numpy();weights=balanced_weights(ds);r0=base.reference0.to_numpy();r1=base.reference1.to_numpy();se0=base.reference0_SE.to_numpy();se1=base.reference1_SE.to_numpy()
    estimates=np.array([np.array([shared[(shared.method==m)&(shared.window_id==w)].sort_values('rep').estimate.to_numpy() for w in ids]) for m in methods]);costs=np.array([np.array([shared[(shared.method==m)&(shared.window_id==w)].sort_values('rep').total_seconds.to_numpy() for w in ids]) for m in methods])
    e0=estimates-r0[None,:,None];e1=estimates-r1[None,:,None];mse=(e0*e1).mean(-1)@weights;naive=(((e0+e1)/2)**2).mean(-1)@weights
    variance=estimates.var(-1,ddof=1)@weights;bias=(estimates.mean(-1)-(r0+r1)[None,:]/2)@weights
    corrected,nb=bootstrap_errors(estimates,r0,r1,se0,se1,ds,1999,seed);rows=[];sources=[]
    for mi,m in enumerate(methods):
        valid=corrected[:,mi]>0;positive=np.sqrt(corrected[valid,mi]);ci=np.quantile(positive,[.025,.975]) if len(positive) else [np.nan,np.nan]
        rows.append(dict(target=target,method=m,sources=len(ids),datasets=len(set(ds)),repetitions=repeats,corrected_MSE=mse[mi],corrected_RMSE=np.sqrt(mse[mi]) if mse[mi]>0 else np.nan,
            corrected_RMSE_CI95_low=ci[0],corrected_RMSE_CI95_high=ci[1],valid_corrected_bootstrap_fraction=valid.mean(),
            naive_RMSE=np.sqrt(naive[mi]),reference0_RMSE=np.sqrt((e0[mi]**2).mean(-1)@weights),reference1_RMSE=np.sqrt((e1[mi]**2).mean(-1)@weights),
            bias=bias[mi],replicate_variance=variance[mi],corrected_bias_squared=mse[mi]-variance[mi],
            mean_seconds=costs[mi].mean(1)@weights,minimum_repetition_seconds=costs[mi].min(),maximum_repetition_seconds=costs[mi].max(),
            target_cost_compliance_fraction=np.mean((costs[mi].mean(1)>=12.8)&(costs[mi].mean(1)<=20.)),
            interpretation='biased coarsened proxy for B_full' if m.startswith('proxy_') else 'same estimand unbiased independent-block estimator'))
        for wi,w in enumerate(ids):
            er0=e0[mi,wi];er1=e1[mi,wi];var=float(estimates[mi,wi].var(ddof=1));cmse=float(np.mean(er0*er1));mu=float(estimates[mi,wi].mean())
            sources.append(dict(window_id=w,dataset_id=ds[wi],series_id=base.series_id.iloc[wi],target=target,method=m,reference0=r0[wi],reference1=r1[wi],reference0_SE=se0[wi],reference1_SE=se1[wi],estimate_mean=mu,
                signed_corrected_MSE=cmse,naive_MSE=float(np.mean(((er0+er1)/2)**2)),bias=mu-(r0[wi]+r1[wi])/2,replicate_variance=var,corrected_bias_squared=cmse-var,
                mean_seconds=float(costs[mi,wi].mean()),rep_count=repeats))
    candidate=methods.index(target if target!='full' else 'proxy_numeric_quantile');comparators=np.arange(3) if target!='full' else np.arange(4);best=int(comparators[np.argmin(mse[comparators])]);best_draws=corrected[:,comparators].min(1)
    valid=(best_draws>0)&(corrected[:,candidate]>0);gains=1-np.sqrt(corrected[valid,candidate]/best_draws[valid]);interval=np.quantile(gains,[.025,.975]) if len(gains) else [np.nan,np.nan]
    ratio=costs[candidate].mean(1)/costs[best].mean(1);gain=float(1-np.sqrt(mse[candidate]/mse[best])) if mse[candidate]>0 and mse[best]>0 else np.nan
    decision=dict(target=target,candidate=methods[candidate],best_comparator=methods[best],corrected_RMSE_gain=gain,gain_CI95=interval,
        valid_gain_bootstrap_fraction=float(valid.mean()),paired_mean_cost_ratio=float(weights@ratio),sources_within_cost_band=float(np.mean((ratio>=.8)&(ratio<=1.25))),
        source_count=len(ids),dataset_count=len(set(ds)),qualification='Descriptive prospective benchmark at frozen target;normal reference sensitivity and small fixed-dataset panel;full-target group estimates explicitly biased proxies')
    csv(out/f'{target}_global.csv',rows);csv(out/f'{target}_per_source.csv',sources);save(out/f'{target}_comparison.json',decision)
    source_frame=pd.DataFrame(sources)
    source_frame.groupby(['dataset_id','target','method'])[['signed_corrected_MSE','naive_MSE','bias','replicate_variance','mean_seconds']].mean().reset_index().to_csv(out/f'{target}_per_dataset.csv',index=False,lineterminator='\n')
    np.savez_compressed(out/f'{target}_bootstrap.npz',corrected_MSE=corrected,naive_MSE=nb,methods=np.array(methods))
    sensitivity=[]
    for label,kwargs in [('source_only',dict(repetitions=False,reference_scale=0.)),('repetition_only',dict(source=False,reference_scale=0.)),('reference_only',dict(source=False,repetitions=False))]:
        controls,_=bootstrap_errors(estimates,r0,r1,se0,se1,ds,1999,seed+20,**kwargs)
        for mi,m in enumerate(methods):
            sensitivity.append(dict(target=target,method=m,component=label,MSE_CI95_low=float(np.quantile(controls[:,mi],.025)),MSE_CI95_high=float(np.quantile(controls[:,mi],.975)),negative_MSE_fraction=float(np.mean(controls[:,mi]<=0))))
    csv(out/f'{target}_uncertainty_components.csv',sensitivity)
    return rows,decision


def main(args):
    run=Path(args.root).resolve();out=Path(args.output).resolve()
    if out.exists():raise FileExistsError(out)
    if load(run/'reference_collection_complete.json')['status']!='complete':raise ValueError('Prospective references not closed')
    if not (run/'benchmark_collection_complete.json').exists():raise ValueError('Benchmark collection not closed')
    pending=Path(str(out)+'.pending');pending.mkdir(parents=True,exist_ok=False);protocol=load(run/'protocol.json');reps=protocol['benchmark_repetitions'];rows=[];references=[];incomplete=[]
    for w in protocol['benchmark_windows']:
        d=run/'benchmark'/w['window_id']
        if not (d/'complete.json').exists():incomplete.append(dict(window=w,status='partial_or_unavailable'));continue
        marker=load(d/'complete.json')
        if any(sha(d/name)!=digest for name,digest in marker['metadata_sha256'].items()):raise ValueError('Finalized benchmark metadata changed')
        names,refs,receipt=reference_targets(run,w);ref={name:(refs[0]['values'][i],refs[1]['values'][i],refs[0]['SE'][i],refs[1]['SE'][i]) for i,name in enumerate(names)}
        np.savez_compressed(pending/(w['window_id']+'_reference_covariance.npz'),values0=refs[0]['values'],values1=refs[1]['values'],covariance0=refs[0]['covariance'],covariance1=refs[1]['covariance'],targets=np.array(names))
        for name,(r0,r1,se0,se1) in ref.items():references.append(dict(dataset_id=w['dataset_id'],series_id=w['series_id'],window_id=w['window_id'],target=name,reference0=r0,reference1=r1,SE0=se0,SE1=se1,reference_complete_sha256=receipt['reference_complete_sha256']))
        for rep in range(reps):
            natural=load(d/f'rep{rep}_natural.json')
            for target in names:
                r0,r1,se0,se1=ref[target];common=dict(dataset_id=w['dataset_id'],series_id=w['series_id'],window_id=w['window_id'],rep=rep,target=target,reference0=r0,reference1=r1,reference0_SE=se0,reference1_SE=se1)
                for method in NATURAL:
                    rows.append(dict(common,method=method,estimate=natural['estimates'][target][method],total_seconds=natural.get('total_seconds_by_target',{}).get(target,natural['total_seconds']),paths=natural['paths']))
                if target!='full':
                    result=load(d/f'rep{rep}_{target}.json');rows.append(dict(common,method=target,estimate=result['estimates'][target]['forced'],total_seconds=result['total_seconds'],paths=result['paths']))
                else:
                    result=load(d/f'rep{rep}_uniform_full.json');rows.append(dict(common,method='uniform_full',estimate=result['estimates']['full']['forced'],total_seconds=result['total_seconds'],paths=result['paths']))
                    for policy in PARTITIONS:
                        result=load(d/f'rep{rep}_{policy}.json');rows.append(dict(common,method='proxy_'+policy,estimate=result['estimates'][policy]['forced'],total_seconds=result['total_seconds'],paths=result['paths']))
        print('BENCHMARK REVIEW',w['dataset_id'],w['series_id'],flush=True)
    csv(pending/'per_repetition.csv',rows);csv(pending/'independent_references.csv',references);save(pending/'partial_contexts.json',incomplete)
    allrows=[];decisions=[]
    for i,target in enumerate(['full']+PARTITIONS):
        summary,decision=summarize_target([r for r in rows if r['target']==target],target,pending,reps,2026120615+i);allrows.extend(summary);decisions.append(decision)
    csv(pending/'benchmark_summary.csv',allrows);save(pending/'benchmark_decisions.json',decisions)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(12,8));colors=plt.cm.tab10(np.linspace(0,1,7))
    for ax,target in zip(axes.ravel(),['full']+PARTITIONS):
        local=[r for r in allrows if r['target']==target]
        for color,r in zip(colors,local):
            y=r['corrected_RMSE'];ax.scatter(r['mean_seconds'],y,color=color,label=r['method'],marker='s' if r['method'].startswith('proxy') else 'o')
        ax.set(xlabel='Actual end-to-end mean seconds',ylabel='Corrected RMSE (RMS / context IQR energy)',title=('Common B_full; squares are biased proxies' if target=='full' else 'Same B_group: '+target));ax.legend(fontsize=6)
    fig.suptitle('Prospective actual cost and same-target error; signed MSE retained in CSV');fig.tight_layout();fig.savefig(pending/'actual_error_vs_cost.png',dpi=180);fig.savefig(pending/'actual_error_vs_cost.pdf');plt.close(fig)
    save(pending/'source_receipt.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),analysis_sha256=sha(Path(__file__)),uncertainty_sha256=sha(ROOT/'code/chronos_fpa/analysis/chronos_partition_uncertainty.py'),protocol_sha256=sha(run/'protocol.json'),benchmark_collection_sha256=sha(run/'benchmark_collection_complete.json'),reference_collection_sha256=sha(run/'reference_collection_complete.json')))
    finalize(pending);publish_directory(pending,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--output',required=True);main(p.parse_args())
