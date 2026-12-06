"""Regenerate tables, decisions and two figures from finalized saved measurements."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from ensemble_store import read_snapshot
from chronos_replication import natural_estimators,forced_estimate,validate_independent_streams
from results_io import save_json

METHODS=['natural_ipw_distance','natural_ht_centered','natural_poststratified','uniform','adaptive']
LABELS=['MC IPW','MC HT centré','MC poststratifié','Forcé uniforme','Deux étapes']


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ci(x):return list(map(float,np.nanquantile(x,[.025,.975])))


def balanced_weights(datasets):
    datasets=np.asarray(datasets);unique=np.unique(datasets)
    if not len(unique):raise ValueError('Nonempty source panel required')
    return np.array([1/len(unique)/np.sum(datasets==ds) for ds in datasets])


def source_indices(datasets,repeats,rng):
    datasets=np.asarray(datasets);indices=np.empty((repeats,len(datasets)),int)
    for ds in np.unique(datasets):
        ix=np.flatnonzero(datasets==ds)
        indices[:,ix]=rng.choice(ix,size=(repeats,len(ix)),replace=True)
    return indices


def resolution_summary(rows,draws,protocol):
    ds=np.array([r['window']['dataset_id'] for r in rows]);weights=balanced_weights(ds)
    values=np.array([r['point']['loss_ratio'] for r in rows])
    full_values=np.array([r['point']['full_ratio'] for r in rows]);repeats=protocol['uncertainty']['source_bootstrap']
    rng=np.random.default_rng(protocol['uncertainty']['seeds']['aggregate'])
    ix=source_indices(ds,repeats,rng);source=values[ix]@weights
    mc=np.empty((repeats,len(rows)));mc_full=np.empty_like(mc)
    # One shared full/coarse/total bootstrap draw per source retains covariance.
    for i,d in enumerate(draws):
        selected=d[rng.integers(len(d),size=repeats)];mc[:,i]=selected[:,2]/selected[:,3]
        mc_full[:,i]=selected[:,0]/selected[:,3]
    fixed_mc=mc@weights
    enough=bool(len(np.unique(ds))==4 and min(np.sum(ds==d) for d in np.unique(ds))>=3)
    by_dataset=[]
    for dataset in np.unique(ds):
        local=ds==dataset
        by_dataset.append(dict(dataset_id=dataset,sources=int(local.sum()),
            full_ratio=float(np.mean([r['point']['full_ratio'] for r,m in zip(rows,local) if m])),
            full_source_CI95=ci(full_values[ix[:,local]].mean(1)),
            full_conditional_MC_CI95=ci(mc_full[:,local].mean(1)),
            loss_ratio=float(values[local].mean()),source_CI95=ci(values[ix[:,local]].mean(1)),
            conditional_MC_CI95=ci(mc[:,local].mean(1))))
    deletions=[]
    for dataset in np.unique(ds):
        keep=ds!=dataset;w=balanced_weights(ds[keep])
        deletions.append(dict(removed_dataset=dataset,loss_ratio=float(values[keep]@w),
            source_CI95=ci(values[ix[:,keep]]@w),conditional_MC_CI95=ci(mc[:,keep]@w)))
    source_ci,mc_ci=ci(source),ci(fixed_mc)
    leave_sources=[]
    for i,row in enumerate(rows):
        keep=np.arange(len(rows))!=i;w=balanced_weights(ds[keep])
        leave_sources.append(dict(removed_dataset=row['window']['dataset_id'],
            removed_series=row['window']['series_id'],loss_ratio=float(values[keep]@w)))
    passed=bool(enough and source_ci[0]>0 and mc_ci[0]>0 and
        sum(r['loss_ratio']>0 for r in by_dataset)>=3 and all(r['loss_ratio']>0 for r in deletions))
    return dict(decision='replicated_in_this_panel' if passed else 'not_established',
        primary_mean_loss_ratio=float(values@weights),source_CI95=source_ci,
        mean_full_ratio=float(full_values@weights),full_source_CI95=ci(full_values[ix]@weights),
        full_conditional_MC_CI95=ci(mc_full@weights),
        conditional_MC_CI95=mc_ci,datasets=by_dataset,leave_one_dataset=deletions,
        leave_one_source_descriptive=leave_sources,
        sufficient_sources=enough,pass_gate=passed,
        uncertainty_scope='Source resampling within fixed datasets characterizes panel heterogeneity. Conditional-MC intervals resample saved paths at fixed contexts. Neither is population-of-datasets inference or extra independent model draws.')


def error_arrays(estimates,ref0,ref1):
    errors0=estimates-ref0[None,:,None];errors1=estimates-ref1[None,:,None]
    return (errors0*errors1).mean(2),((errors0+errors1)/2)**2


def benchmark_bootstrap(estimates,ref0,ref1,se0,se1,datasets,repeats,seed,
                        source=True,repetitions=True,reference_scale=1.):
    """Shared reference perturbations and shared natural-draw indices across methods."""
    rng=np.random.default_rng(seed);m,s,r=estimates.shape;weights=balanced_weights(datasets)
    indices=source_indices(datasets,repeats,rng) if source else np.tile(np.arange(s),(repeats,1))
    a=ref0[None,:]+reference_scale*rng.normal(size=(repeats,s))*se0[None,:]
    b=ref1[None,:]+reference_scale*rng.normal(size=(repeats,s))*se1[None,:]
    rep_indices={group:(rng.integers(r,size=(repeats,s,r)) if repetitions else
                       np.broadcast_to(np.arange(r),(repeats,s,r))) for group in ('natural','uniform','adaptive')}
    corrected=np.empty((repeats,m));naive=np.empty_like(corrected)
    for method in range(m):
        group='natural' if method<3 else METHODS[method]
        draws=estimates[method][np.arange(s)[None,:,None],rep_indices[group]]
        ea=draws-a[:,:,None];eb=draws-b[:,:,None]
        c=(ea*eb).mean(2);n=(((ea+eb)/2)**2).mean(2)
        corrected[:,method]=np.take_along_axis(c,indices,axis=1)@weights
        naive[:,method]=np.take_along_axis(n,indices,axis=1)@weights
    return dict(corrected=corrected,naive=naive)


def gain_summary(mse,boot,candidate,comparators):
    point_best=int(comparators[np.argmin(mse[comparators])]);valid_point=mse[candidate]>0 and mse[point_best]>0
    best=np.min(boot[:,comparators],axis=1);valid=(best>0)&(boot[:,candidate]>0)
    gain=1-np.sqrt(boot[valid,candidate]/best[valid])
    return dict(comparator=METHODS[point_best],
        gain=float(1-np.sqrt(mse[candidate]/mse[point_best])) if valid_point else None,
        CI95=ci(gain) if len(gain) else [None,None],valid_fraction=float(valid.mean()),
        delta_MSE=float(mse[candidate]-mse[point_best]),
        delta_MSE_CI95=ci(boot[:,candidate]-np.min(boot[:,comparators],axis=1)))


def benchmark_summary(estimates,ref0,ref1,se0,se1,datasets,costs,protocol):
    weights=balanced_weights(datasets);corrected,naive=error_arrays(estimates,ref0,ref1)
    mse=corrected@weights;naive_mse=naive.mean(2)@weights
    repeats=protocol['uncertainty']['benchmark_bootstrap'];seed=protocol['uncertainty']['seeds']['benchmark']
    modes={
        'source_only':dict(source=True,repetitions=False,reference_scale=0.),
        'fixed_panel_MC_reference':dict(source=False,repetitions=True,reference_scale=1.),
        'joint_descriptive':dict(source=True,repetitions=True,reference_scale=1.),
        'reference_2SE_sensitivity':dict(source=True,repetitions=True,reference_scale=2.)}
    boot={name:benchmark_bootstrap(estimates,ref0,ref1,se0,se1,datasets,repeats,seed+i,**options)
          for i,(name,options) in enumerate(modes.items())}
    candidate=gain_summary(mse,boot['joint_descriptive']['corrected'],4,np.arange(4))
    baseline=gain_summary(mse,boot['joint_descriptive']['corrected'],3,np.arange(3))
    sensitivities={name:gain_summary(mse,value['corrected'],4,np.arange(4)) for name,value in boot.items()}
    m0=((estimates-ref0[None,:,None])**2).mean(2)@weights
    m1=((estimates-ref1[None,:,None])**2).mean(2)@weights
    reference_direction=bool(m0[4]<min(m0[:4]) and m1[4]<min(m1[:4]))
    # Natural estimates share one charged sampling process; forced methods have their own.
    comparator_index=METHODS.index(candidate['comparator']);cost_index=0 if comparator_index<3 else 1
    means=costs.mean(2);target=protocol['benchmark_design']['target_seconds']
    ratio=means[2]/means[cost_index]
    within=np.all((means/target>=.8)&(means/target<=1.25),axis=0)&(ratio>=.8)&(ratio<=1.25)
    enough=bool(len(np.unique(datasets))==4 and min(np.sum(datasets==d) for d in np.unique(datasets))>=3)
    dataset_rows=[];deletions=[]
    for dataset in np.unique(datasets):
        keep=datasets==dataset;w=balanced_weights(datasets[keep]);c=corrected[:,keep]@w
        local_boot=benchmark_bootstrap(estimates[:,keep],ref0[keep],ref1[keep],se0[keep],se1[keep],
            datasets[keep],repeats,seed+100+len(dataset_rows),source=True,repetitions=True,reference_scale=1.)
        dataset_rows.append(dict(dataset_id=dataset,sources=int(keep.sum()),corrected_MSE=c.tolist(),
            naive_MSE=(naive[:,keep].mean(2)@w).tolist(),
            candidate_delta_MSE_CI95=ci(local_boot['corrected'][:,4]-np.min(local_boot['corrected'][:,:4],axis=1)),
            naive_RMSE_CI95=[ci(np.sqrt(local_boot['naive'][:,i])) for i in range(len(METHODS))],
            favorable=bool(c[4]>0 and min(c[:4])>0 and c[4]<min(c[:4]))))
        other=datasets!=dataset;w=balanced_weights(datasets[other]);c=corrected[:,other]@w
        deletions.append(dict(removed_dataset=dataset,
            candidate_gain=float(1-np.sqrt(c[4]/min(c[:4]))) if c[4]>0 and min(c[:4])>0 else None))
    noise_ok=bool(candidate['valid_fraction']>=.95 and reference_direction and candidate['gain'] is not None)
    matched_gain=None
    if np.any(within):
        matched=corrected[:,within]@balanced_weights(datasets[within])
        if matched[4]>0 and min(matched[:4])>0:
            matched_gain=float(1-np.sqrt(matched[4]/min(matched[:4])))
    gate=bool(enough and noise_ok and float(within.mean())>=.8 and candidate['gain']>=.2
              and candidate['CI95'][0]>0 and sum(d['favorable'] for d in dataset_rows)>=3)
    if gate:decision='efficiency_gate_met_in_this_panel'
    elif not enough or not noise_ok or within.mean()<.8:decision='indeterminate'
    elif candidate['CI95'][1] is not None and candidate['CI95'][1]<.2:decision='practical20percent_gate_not_met'
    else:decision='indeterminate'
    global_rows=[]
    for i,method in enumerate(METHODS):
        b=boot['joint_descriptive']['naive'][:,i]
        global_rows.append(dict(method=method,corrected_MSE=float(mse[i]),
            corrected_RMSE=float(np.sqrt(mse[i])) if mse[i]>0 else None,
            naive_RMSE=float(np.sqrt(naive_mse[i])),naive_RMSE_CI95=ci(np.sqrt(b)),
            bias_estimate=float((estimates[i].mean(1)-(ref0+ref1)/2)@weights),
            variance=float(estimates[i].var(1,ddof=1)@weights),
            reference0_RMSE=float(np.sqrt(m0[i])),reference1_RMSE=float(np.sqrt(m1[i]))))
    leave_sources=[]
    for i in range(len(datasets)):
        keep=np.arange(len(datasets))!=i;w=balanced_weights(datasets[keep]);c=corrected[:,keep]@w
        leave_sources.append(dict(removed_source_index=i,
            candidate_gain=float(1-np.sqrt(c[4]/min(c[:4]))) if c[4]>0 and min(c[:4])>0 else None))
    return dict(decision=decision,pass_gate=gate,candidate=candidate,
        uniform_vs_best_natural_secondary=baseline,sensitivities=sensitivities,
        favorable_datasets=sum(d['favorable'] for d in dataset_rows),datasets=dataset_rows,
        global_methods=global_rows,leave_one_dataset=deletions,leave_one_source_descriptive=leave_sources,
        cost_compliance=float(within.mean()),mean_cost_ratio=float(ratio@weights),
        cost_matched_sources=int(within.sum()),unmatched_source_indexes=np.flatnonzero(~within).tolist(),
        cost_matched_subset_gain_descriptive=matched_gain,
        independent_reference_direction_stable=reference_direction,sufficient_sources=enough,
        uncertainty='Joint intervals are descriptive source/repetition bootstrap plus independent-reference stratified-jackknife Gaussian sensitivity; source-only and fixed-panel MC are separate. Shared reference noise and shared natural estimates are preserved. Degenerate-boundary coverage is not established.'),boot


def load_measurements(path,run):
    marker=load(path/'complete.json');rows=[];draws=[]
    if marker['protocol_sha256']!=sha(run/'protocol.json'):raise ValueError('Measurement protocol mismatch')
    if marker['collection_sha256']!=sha(run/'collection_complete.json'):raise ValueError('Collection seal mismatch')
    for entry in marker['windows']:
        d=path/'windows'/entry['window_id'];m=load(d/'complete.json')
        if sha(d/'complete.json')!=entry['complete_sha256'] or any(sha(d/n)!=h for n,h in m['files'].items()):
            raise ValueError('Finalized measurement changed')
        row=load(d/'measurements.json')
        if row['reference_complete_sha256']!=sha(run/'reference'/entry['window_id']/'complete.json'):
            raise ValueError('Reference changed after measurement')
        rows.append(row)
        with np.load(d/'conditional_MC_draws.npz') as data:draws.append(data['draws'].copy())
    return rows,draws


def load_benchmark(run,protocol,measurements):
    byid={r['window']['window_id']:r for r in measurements};vectors=[];cost_vectors=[];used=[];raw_rows=[]
    checks=[];startup_seconds=0.
    # Charge all production-process cold startup equally over method-repetitions,
    # in addition to the documented warm per-method component stopwatch.
    attempts=[load(p) for p in (run/'attempts').glob('model_*.json')]
    for path in (run/'runtime_starts').glob('*.json'):
        ready=load(path)
        if ready['mode'] not in ('collect','reference','benchmark'):continue
        end=datetime.fromisoformat(ready['ready_utc'])
        candidates=[a for a in attempts if '--mode' in a['command']
            and a['command'][a['command'].index('--mode')+1]==ready['mode']
            and datetime.fromisoformat(a['start_utc'])<=end]
        if candidates:
            begin=max(datetime.fromisoformat(a['start_utc']) for a in candidates)
            startup_seconds+=(end-begin).total_seconds()
    eligible=sum((run/'benchmark'/w['window_id']/'complete.json').exists() and w['window_id'] in byid
                 for w in protocol['benchmark_windows'])
    startup_share=startup_seconds/max(1,eligible*protocol['benchmark_repetitions']*3)
    for w in protocol['benchmark_windows']:
        d=run/'benchmark'/w['window_id']
        if not (d/'complete.json').exists() or w['window_id'] not in byid:continue
        marker=load(d/'complete.json');snapshot=read_snapshot(d/'ensembles',expected_scope=marker['scope'])
        if any(sha(d/name)!=digest for name,digest in marker.get('metadata_sha256',{}).items()):
            raise ValueError('Benchmark metadata/cost seal mismatch')
        if snapshot['manifest_sha256']!=marker['manifest_sha256']:raise ValueError('Benchmark raw seal mismatch')
        reference=read_snapshot(run/'reference'/w['window_id']/'ensembles')
        checks.append(validate_independent_streams(reference['records'],snapshot['records']))
        records={m['identity']['label']:(m,a) for m,a in snapshot['records']}
        query=load(d/'query.json');tokens=np.array(sorted(map(int,query['q50'])),int)
        reference_query=load(run/'reference'/w['window_id']/'query.json')
        if query['q50']!=reference_query['q50'] or query['greedy']!=reference_query['greedy']:
            raise ValueError('Reference and benchmark have different token-mixture targets')
        q=np.array([query['q50'][str(t)] for t in tokens]);matrix=np.empty((5,protocol['benchmark_repetitions']))
        costs=np.empty((3,protocol['benchmark_repetitions']))
        for rep in range(protocol['benchmark_repetitions']):
            for mi,method in enumerate(['natural','uniform','adaptive']):
                row=load(d/f'rep{rep}_{method}.json');costs[mi,rep]=row['total_seconds']+startup_share
                a,b=[records[f'rep{rep}_{method}_block{block}'][1] for block in (0,1)]
                norm=lambda v:(v['values'][:,1:23].astype(float)-float(v['context'][-1]))/w['context_iqr']
                la,lb=np.searchsorted(tokens,a['tokens'][:,0]),np.searchsorted(tokens,b['tokens'][:,0])
                if method=='natural':
                    pilot=records[f'rep{rep}_natural_pilot'][1]
                    estimates=natural_estimators(norm(a),la,norm(b),lb,q,norm(pilot))
                    for j,key in enumerate(METHODS[:3]):
                        if not np.isclose(estimates[key],row['estimates'][key],atol=2e-12,rtol=2e-10):raise ValueError('Natural estimate raw replay mismatch')
                        matrix[j,rep]=estimates[key]
                else:
                    estimate=forced_estimate(norm(a),la,norm(b),lb,q)
                    if not np.isclose(estimate,row['estimates'][method],atol=2e-12,rtol=2e-10):raise ValueError('Forced estimate raw replay mismatch')
                    matrix[3 if method=='uniform' else 4,rep]=estimate
                raw_rows.append(dict(dataset_id=w['dataset_id'],series_id=w['series_id'],window_id=w['window_id'],
                    rep=rep,method=method,total_seconds=row['total_seconds']+startup_share,
                    warm_total_seconds=row['total_seconds'],amortized_cold_startup_seconds=startup_share,
                    paths=row['paths'],pilot_paths=row['pilot_paths'],
                    production_paths0=sum(row['production_counts0']),production_paths1=sum(row['production_counts1']),
                    setup_seconds=row['setup_seconds'],generation_seconds=row['generation_seconds'],
                    collection_seconds=row['collection_seconds'],allocation_seconds=row['allocation_seconds'],
                    estimator_seconds=row['estimator_seconds'],**{k:v for k,v in row['estimates'].items()}))
        vectors.append(matrix);cost_vectors.append(costs);used.append(byid[w['window_id']])
    if not vectors:return None,None,[],[],checks
    return np.stack(vectors,axis=1),np.stack(cost_vectors,axis=1),used,raw_rows,checks


def flatten_ci(row):
    result={}
    for key,value in row.items():
        if isinstance(value,list) and len(value)==2 and all(v is None or isinstance(v,(int,float)) for v in value):
            result[key+'_low'],result[key+'_high']=value
        elif not isinstance(value,(dict,list)):result[key]=value
    return result


def csv(path,rows):pd.DataFrame(rows).to_csv(path,index=False,float_format='%.12g')


def partition_summary(rows,curves,protocol):
    """Paired source-bootstrap of panel-normalized retention; secondary only."""
    ds=np.array([r['window']['dataset_id'] for r in rows]);weights=balanced_weights(ds)
    rng=np.random.default_rng(protocol['uncertainty']['seeds']['aggregate']+10)
    indices=source_indices(ds,protocol['uncertainty']['source_bootstrap'],rng)
    levels=sorted({(r['kind'],r['level']) for r in curves});output=[]
    for kind,level in levels:
        lookup={r['window_id']:r for r in curves if r['kind']==kind and r['level']==level}
        selected=[lookup[r['window']['window_id']] for r in rows]
        full=np.array([r['full']/r['total'] for r in selected]);coarse=np.array([r['coarse']/r['total'] for r in selected])
        f=full@weights;c=coarse@weights;bf=full[indices]@weights;bc=coarse[indices]@weights;valid=bf>0
        output.append(dict(kind=kind,level=level,mean_actual_explicit_mass=float(np.array([r['explicit_mass'] for r in selected])@weights),
            mean_groups=float(np.array([r['groups'] for r in selected])@weights),
            mean_full_over_total=float(f),mean_coarse_over_total=float(c),mean_loss_over_total=float(f-c),
            panel_retention=float(c/f) if f>0 else None,
            retention_source_CI95_low=ci(bc[valid]/bf[valid])[0] if np.any(valid) else None,
            retention_source_CI95_high=ci(bc[valid]/bf[valid])[1] if np.any(valid) else None,
            valid_bootstrap_denominator_fraction=float(valid.mean()),
            loss_source_CI95_low=ci(bf-bc)[0],loss_source_CI95_high=ci(bf-bc)[1]))
    return output


def partition_figure(out,table,resolution):
    valid_denominator=(resolution['full_source_CI95'][0]>0 and resolution['full_conditional_MC_CI95'][0]>0)
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    for ax,kind,title in zip(axes,['explicit_count','retained_mass'],['Nombre explicite de tokens','Masse q50 explicitement conservée']):
        rows=sorted((r for r in table if r['kind']==kind),key=lambda r:r['level']);x=np.arange(len(rows))
        valid=valid_denominator and all(r['panel_retention'] is not None and r['valid_bootstrap_denominator_fraction']>=.95 for r in rows)
        if valid:
            y=np.array([r['panel_retention'] for r in rows]);lo=np.array([r['retention_source_CI95_low'] for r in rows]);hi=np.array([r['retention_source_CI95_high'] for r in rows])
            ax.set_ylabel('Rétention de la dépendance normalisée moyenne')
        else:
            y=np.array([r['mean_loss_over_total'] for r in rows])*100;lo=np.array([r['loss_source_CI95_low'] for r in rows])*100;hi=np.array([r['loss_source_CI95_high'] for r in rows])*100
            ax.set_ylabel('Perte / dispersion totale (%) — ratio B incertain')
        ax.plot(x,y,'o-',color='#1768ac');ax.vlines(x,lo,hi,color='#1768ac',lw=1.5)
        labels=[('complet' if r['level']==max(t['level'] for t in rows) and kind=='explicit_count' else f'{r["level"]:g}') for r in rows]
        ax.set_xticks(x,labels);ax.set_xlabel(title);ax.axhline(0,color='.5',lw=.7);ax.grid(alpha=.2)
        if valid:ax.axhline(1,color='.5',ls='--',lw=.7)
    fig.suptitle('Partitions imbriquées : mêmes références exhaustives, courbes secondaires descriptives',fontsize=10)
    fig.tight_layout();fig.savefig(out/'partition_retention.png',dpi=180)
    fig.savefig(out/'partition_retention.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)


def figures(out,rows,benchmark):
    ordered=sorted(rows,key=lambda r:(r['window']['dataset_id'],r['window']['series_id']))
    fig,ax=plt.subplots(figsize=(11,9));y=np.arange(len(ordered))
    for offset,key,color,label in [(-.12,'full_ratio','#1768ac','Dépendance complète'),(.12,'loss_ratio','#d66b19','Perte par regroupement')]:
        value=np.array([r['point'][key] for r in ordered])*100
        bounds=np.array([r['CI95'][key] for r in ordered])*100
        # Draw interval endpoints directly: the estimate need not lie inside a percentile interval.
        ax.hlines(y+offset,bounds[:,0],bounds[:,1],color=color,alpha=.65,lw=1.5)
        ax.scatter(value,y+offset,color=color,s=28,label=label,zorder=3)
    ax.set_yticks(y,[r['window']['dataset_id'].replace('monash_','')+' / '+r['window']['series_id'] for r in ordered],fontsize=8)
    ax.invert_yaxis();ax.axvline(0,color='.45',lw=.8);ax.set_xlabel('Pourcentage de dispersion totale en énergie (22 pas après le token)')
    ax.set_title('Réplication prospective : dépendance complète et perte de résolution')
    ax.legend(loc='best');ax.grid(axis='x',alpha=.2);fig.tight_layout()
    fig.savefig(out/'resolution.png',dpi=180);fig.savefig(out/'resolution.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
    if benchmark is None:return
    fig,axes=plt.subplots(1,2,figsize=(12,5))
    global_rows=benchmark['global_methods'];values=np.array([r['naive_RMSE'] for r in global_rows]);bounds=np.array([r['naive_RMSE_CI95'] for r in global_rows])
    axes[0].hlines(np.arange(5),bounds[:,0],bounds[:,1],color='#1768ac',lw=2)
    axes[0].scatter(values,np.arange(5),color='#1768ac');axes[0].set_yticks(np.arange(5),LABELS,fontsize=9);axes[0].invert_yaxis()
    axes[0].set_xlabel('RMSE de B complet vs référence finie');axes[0].set_title('Panel apparié, cible commune16s')
    if np.all(values>0) and np.all(bounds[:,0]>0):
        axes[0].set_xscale('log')
        axes[0].set_xlabel('RMSE de B complet vs référence finie (échelle log)')
    names=[];deltas=[]
    for row in benchmark['datasets']:
        names.append(row['dataset_id'].replace('monash_',''));m=np.array(row['corrected_MSE']);deltas.append(m[4]-min(m[:4]))
        bounds=row['candidate_delta_MSE_CI95']
        axes[1].hlines(len(names)-1,bounds[0],bounds[1],color='#d66b19',lw=2)
    axes[1].scatter(deltas,np.arange(len(names)),color='#d66b19',s=45)
    axes[1].set_yticks(np.arange(len(names)),names,fontsize=9);axes[1].invert_yaxis();axes[1].axvline(0,color='.4',lw=.8)
    axes[1].set_xlabel('Δ MSE corrigée : deux étapes − meilleur comparateur');axes[1].set_title('Direction par dataset (niveaux signés)')
    for ax in axes:ax.grid(axis='x',alpha=.2)
    fig.suptitle('Efficacité distincte de la réplication : '+benchmark['decision'],fontsize=10)
    fig.tight_layout();fig.savefig(out/'equal_time_error.png',dpi=180)
    fig.savefig(out/'equal_time_error.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)


def main(args):
    run=Path(args.root).resolve();out=Path(args.output).resolve();measurements=Path(args.measurements).resolve()
    if out.exists():raise FileExistsError('Summary destination must be new')
    if not out.is_relative_to(run):raise ValueError('Outputs must stay in dedicated run')
    out.mkdir(parents=True);protocol=load(run/'protocol.json');rows,draws=load_measurements(measurements,run)
    resolution=resolution_summary(rows,draws,protocol)
    per_series=[];curves=[];tokens=[];laws=[]
    for row in rows:
        w=row['window'];identity={k:w[k] for k in ['dataset_id','series_id','window_id']}
        per_series.append(dict(identity,**row['point'],retention_denominator_uncertain=row['retention_denominator_uncertain'],
            full_original_energy_units=row['point']['full']*w['context_iqr'],
            loss_original_energy_units=row['point']['loss']*w['context_iqr'],context_IQR=w['context_iqr'],
            reference0=row['references'][0]['value'],reference1=row['references'][1]['value'],
            reference0_SE=row['references'][0]['SE'],reference1_SE=row['references'][1]['SE'],
            full_CI95_low=row['CI95']['full'][0],full_CI95_high=row['CI95']['full'][1],
            loss_CI95_low=row['CI95']['loss'][0],loss_CI95_high=row['CI95']['loss'][1],
            full_ratio_CI95_low=row['CI95']['full_ratio'][0],full_ratio_CI95_high=row['CI95']['full_ratio'][1],
            loss_ratio_CI95_low=row['CI95']['loss_ratio'][0],loss_ratio_CI95_high=row['CI95']['loss_ratio'][1],
            full_suffix_full=row['full_suffix_secondary']['full'],full_suffix_loss=row['full_suffix_secondary']['loss']))
        per_series[-1].update({f'full_suffix_{key}':value for key,value in row['full_suffix_secondary'].items()})
        curves.extend(dict(identity,**r) for r in row['curves']);tokens.extend(dict(identity,**r) for r in row['tokens'])
        laws.append(dict(identity,four_law_IUT_p=row['four_law_IUT_p'],same_token_control_p=row['same_token_control']['p'],
            residual_raw_p=row.get('residual_raw_test',{}).get('p',1.),
            **{t['law']+'_p':t['p'] for t in row['law_tests']},
            **{t['law']+'_B':t['statistic'] for t in row['law_tests']},
            **{t['law']+'_B_over_raw_total':t['statistic']/row['point']['total'] for t in row['law_tests']}))
    # Planned family includes all20 slots; missing slots remain p1.
    pvalues=np.ones(len(protocol['windows']));index={w['window_id']:i for i,w in enumerate(protocol['windows'])}
    for row in laws:pvalues[index[row['window_id']]]=row['four_law_IUT_p']
    order=np.argsort(pvalues,kind='stable');adjusted=np.empty(len(pvalues));adjusted[order]=np.minimum(1,np.maximum.accumulate((len(pvalues)-np.arange(len(pvalues)))*pvalues[order]))
    for row in laws:row['four_law_Holm_p']=float(adjusted[index[row['window_id']]])
    residual_p=np.ones(len(protocol['windows']))
    for row in laws:residual_p[index[row['window_id']]]=row['residual_raw_p']
    order=np.argsort(residual_p,kind='stable');residual_adjusted=np.empty(len(residual_p))
    residual_adjusted[order]=np.minimum(1,np.maximum.accumulate((len(residual_p)-np.arange(len(residual_p)))*residual_p[order]))
    for row in laws:row['residual_raw_Holm_p']=float(residual_adjusted[index[row['window_id']]])
    csv(out/'per_series.csv',per_series);csv(out/'partition_curves.csv',curves);csv(out/'token_inventory.csv',tokens)
    csv(out/'secondary_law_tests.csv',laws);csv(out/'resolution_by_dataset.csv',[flatten_ci(x) for x in resolution['datasets']])
    csv(out/'resolution_leave_one_dataset.csv',[flatten_ci(x) for x in resolution['leave_one_dataset']])
    csv(out/'resolution_leave_one_source_descriptive.csv',resolution['leave_one_source_descriptive'])
    partitions=partition_summary(rows,curves,protocol)
    csv(out/'partition_panel_summary.csv',partitions)
    save_json(out/'partition_uncertainty_scope.json',dict(scope='Secondary ratio of equal-dataset weighted means of Bcoarse/T and Bfull/T,not mean of per-source ratios. Paired source-bootstrap intervals only; no new model draws,no full conditional-MC intervals for every partition. Full aggregate denominator must be resolved by both original source and conditional-MC intervals to display retention; otherwise absolute loss/T is shown.',reference_cost='All reference paths reused; curves do not measure costs/precision of collecting a coarser partition.'))
    estimates,costs,used,repetitions,checks=load_benchmark(run,protocol,rows);benchmark=None
    if estimates is not None:
        ref0=np.array([r['references'][0]['value'] for r in used]);ref1=np.array([r['references'][1]['value'] for r in used])
        se0=np.array([r['references'][0]['SE'] for r in used]);se1=np.array([r['references'][1]['SE'] for r in used])
        datasets=np.array([r['window']['dataset_id'] for r in used])
        benchmark,boot=benchmark_summary(estimates,ref0,ref1,se0,se1,datasets,costs,protocol)
        csv(out/'benchmark_repetitions.csv',repetitions)
        csv(out/'benchmark_global.csv',[flatten_ci(x) for x in benchmark['global_methods']])
        csv(out/'benchmark_sensitivities.csv',[dict(mode=name,**flatten_ci(value)) for name,value in benchmark['sensitivities'].items()])
        csv(out/'benchmark_leave_one_dataset.csv',benchmark['leave_one_dataset'])
        csv(out/'benchmark_leave_one_source_descriptive.csv',
            [dict(removed_dataset=used[row['removed_source_index']]['window']['dataset_id'],
                  removed_series=used[row['removed_source_index']]['window']['series_id'],**row)
             for row in benchmark['leave_one_source_descriptive']])
        context_rows=[];dataset_rows=[]
        for j,r in enumerate(used):
            for i,method in enumerate(METHODS):
                values=estimates[i,j];naive=float(np.mean((values-(ref0[j]+ref1[j])/2)**2));correct=float(np.mean((values-ref0[j])*(values-ref1[j])))
                context_rows.append(dict(dataset_id=datasets[j],series_id=r['window']['series_id'],method=method,
                    corrected_MSE=correct,naive_RMSE=np.sqrt(naive),bias_estimate=values.mean()-(ref0[j]+ref1[j])/2,
                    variance=values.var(ddof=1),reference_mean_variance=(se0[j]**2+se1[j]**2)/4,
                    mean_seconds=float(costs[0 if i<3 else i-2,j].mean())))
        for r in benchmark['datasets']:
            for i,method in enumerate(METHODS):dataset_rows.append(dict(dataset_id=r['dataset_id'],sources=r['sources'],method=method,
                corrected_MSE=r['corrected_MSE'][i],naive_RMSE=float(np.sqrt(r['naive_MSE'][i])),
                naive_RMSE_CI95_low=r['naive_RMSE_CI95'][i][0],naive_RMSE_CI95_high=r['naive_RMSE_CI95'][i][1]))
        csv(out/'benchmark_by_context.csv',context_rows);csv(out/'benchmark_by_dataset.csv',dataset_rows)
        np.savez_compressed(out/'benchmark_bootstrap.npz',**{name+'_'+key:value for name,b in boot.items() for key,value in b.items()})
    save_json(out/'resolution_decision.json',resolution)
    save_json(out/'efficiency_decision.json',benchmark or dict(decision='indeterminate',reason='No complete paired benchmark contexts'))
    save_json(out/'raw_replay_validation.json',dict(status='pass',contexts=len(used),stream_checks=checks,
        estimates_recomputed_from_raw=True,reference_and_benchmark_objects_disjoint=True))
    figures(out,rows,benchmark)
    partition_figure(out,partitions,resolution)
    files={p.name:sha(p) for p in out.iterdir() if p.is_file()}
    save_json(out/'complete.json',dict(status='complete',utc=datetime.now(timezone.utc).isoformat(),files=files,
        protocol_sha256=sha(run/'protocol.json'),measurements_complete_sha256=sha(measurements/'complete.json'),
        reference_sources=len(rows),benchmark_sources=len(used),source_sha256=sha(Path(__file__))))
    print(json.dumps(dict(resolution=resolution['decision'],efficiency=None if benchmark is None else benchmark['decision'],
        reference_sources=len(rows),benchmark_sources=len(used)),indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True)
    p.add_argument('--measurements',required=True);p.add_argument('--output',required=True);main(p.parse_args())
