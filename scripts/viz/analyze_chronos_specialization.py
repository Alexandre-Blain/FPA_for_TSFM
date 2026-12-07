"""Offline exhaustive numerical partition benchmark; never loads a model.

Write to a NEW output path. Raw C/R references must be atomically finalized.
--cached-from replays finalized compact matrices, without raw trajectories.
"""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib,json,os
from pathlib import Path
import shutil,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from chronos_consequence_information import rms,weights
from chronos_numerical_partitions import partition,score,coarsening_identity,scalar_dependence
from chronos_replication import partition_labels
from results_io import save_json,publish_directory
from measure_chronos_replication import checked_reference
from benchmark_chronos_methodological import complete_snapshot,clean

SUPPORTS={'strict22':np.arange(1,23),'full31':np.arange(1,32),'early8':np.arange(1,9),'late8':np.arange(15,23)}
FIXED=['prob_top','mass_balance','numeric_width','numeric_quantile','numeric_dp']
ORACLES=['oracle_contiguous','oracle_singletons']
SEED=2026120609
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,obj):save_json(p,clean(obj))
def csv(p,rows):pd.DataFrame(rows).to_csv(p,index=False,lineterminator='\n')


def references(cohort,custom_root=None):
    if cohort in ('R','P'):
        run=Path(custom_root).resolve() if cohort=='P' else ROOT/'result/replication_prospective_20261206'
        for w in load(run/'protocol.json')['windows']:yield run,w
    elif cohort=='C':
        run=ROOT/'result/contribution_sprint_20261204'
        for spec in load(run/'precision_gate.json')['contexts']:yield run,spec['window']
    else:raise ValueError(cohort)


def read_reference(cohort,run,w):
    if cohort!='C':
        d,marker,query,t,q,arrays,labels=checked_reference(run,w)
        paths=np.array([[a['values'][lab==i] for i in range(len(t))] for a,lab in zip(arrays,labels)])
        records=load(d/'ensembles'/'_scope.json')
        with np.load(d/'query.npz') as f:psel=f['p_sel'][0,t]
        greedy=query['greedy'];context=arrays[0]['context'];raw_ids=marker['object_ids']
    else:
        d=run/'full_token_reference'/w['window_id'];marker,records=complete_snapshot(d);design=load(d/'design.json')
        t=np.array(design['tokens'],int);q=np.array([design['q50'][str(i)] for i in t]);greedy=design['greedy']
        mapping={(m['identity']['token'],m['identity']['block']):(m,a) for m,a in records}
        if len(mapping)!=2*len(t):raise ValueError('Duplicate or missing exhaustive token block')
        paths=np.array([[mapping[(int(i),b)][1]['values'] for i in t] for b in (0,1)])
        context=records[0][1]['context'];raw_ids=marker['object_ids']
        for m,a in records:
            if not np.all(a['tokens'][:,0]==m['identity']['token']):raise ValueError('Forced token mismatch')
        with np.load(run/'queries'/w['window_id']/'query.npz') as f:psel=f['p_sel'][0,t]
    q=weights(q,len(t));v=paths[0,:,0,0].astype(float)
    if paths.ndim!=4 or paths.shape[0]!=2 or paths.shape[-1]!=32 or not np.isfinite(paths).all():raise ValueError('Two exhaustive H32 reference blocks required')
    if not np.all(paths[:,:,:,0]==v[None,:,None]):raise ValueError('Token decoded-value mapping is not fixed')
    if len(np.unique(t))!=len(t) or np.any(q<=0):raise ValueError('Unique exhaustive support required')
    if not np.isfinite(w['context_iqr']) or w['context_iqr']<=1e-12:raise ValueError('Invalid context-only IQR')
    if hashlib.sha256(context.tobytes()).hexdigest()!=w['context_sha256']:raise ValueError('Context checksum mismatch')
    return t,q,v,psel,paths,context,dict(reference_complete_sha256=sha(d/'complete.json'),object_ids=raw_ids,N_per_block_token=paths.shape[2],paths=int(np.prod(paths.shape[:3])))


def geometry(z):
    """Token-pair chunks only; U diagonals omit same-path self distances."""
    _,k,n,_=z.shape;matrices={};row0=np.zeros((k,n,k));row1=np.zeros((k,n,k))
    for pair,name in [((0,1),'cross01'),((0,0),'U0'),((1,1),'U1')]:
        matrix=np.empty((k,k));b,c=pair
        for i in range(k):
            for j in range(k):
                if b==c and j<i:matrix[i,j]=matrix[j,i];continue
                d=rms(z[b,i],z[c,j]);matrix[i,j]=d.sum()/(n*(n-1)) if b==c and i==j else d.mean()
                if name=='cross01':row0[i,:,j]=d.mean(1);row1[j,:,i]=d.mean(0)
        matrices[name]=matrix
    return matrices,row0,row1


def coefficient(q,labels=None):
    q=np.asarray(q);c=np.outer(q,q)
    if labels is None:return c
    masses=np.bincount(labels,weights=q)
    return c-c*(labels[:,None]==labels[None,:])/masses[labels,None]


def conditional_se(matrix,row0,row1,q,numerator):
    """Stratum delete-one jackknife for a paired whole-path cross-block ratio."""
    total_coeff=np.outer(q,q);total=float(np.sum(total_coeff*matrix));value=float(np.sum(numerator*matrix))
    if total<=1e-14:return np.nan
    variance=0.
    for row,transpose in ((row0,False),(row1,True)):
        m=matrix.T if transpose else matrix;c=numerator.T if transpose else numerator
        for i in range(len(q)):
            n=len(row[i]);delta=(m[i,None,:]-row[i])/(n-1)
            db=delta@c[i];dt=delta@total_coeff[i];leaves=(value+db)/(total+dt)
            variance+=(n-1)/n*np.sum((leaves-leaves.mean())**2)
    return float(np.sqrt(variance))


def outcomes(paths,context,iqr):
    z=(paths[:,:,:,1:23].astype(float)-float(context[-1]))/iqr
    full=(paths[:,:,:,1:32].astype(float)-float(context[-1]))/iqr
    centered=np.arange(22)-10.5
    family={'early_mean':z[:,:,:,:8].mean(-1),'late_mean':z[:,:,:,14:22].mean(-1),
        'strict22_mean':z.mean(-1),'full31_mean':full.mean(-1),'signed_change':z[:,:,:,-1]-z[:,:,:,0],
        'slope':z@centered/(centered@centered),'cumulative_deviation':z.sum(-1),
        'q90_amplitude':np.quantile(z,.9,axis=-1),'q10_amplitude':np.quantile(z,.1,axis=-1),
        'duration_above':np.mean(z>.5,axis=-1),'duration_below':np.mean(z<-.5,axis=-1),
        'cross_above':np.any(z>.5,axis=-1).astype(float),'cross_below':np.any(z<-.5,axis=-1).astype(float)}
    diff=np.diff(z,axis=-1);pos=np.any(diff>.1,axis=-1);neg=np.any(diff<-.1,axis=-1)
    family['directional_reversal']=(pos&neg).astype(float)
    categorical={'argmax22':np.argmax(z,axis=-1),'argmin22':np.argmin(z,axis=-1)}
    for side in ('above','below'):
        crossed=z>.5 if side=='above' else z<-.5
        categorical['first_cross_'+side]=np.where(np.any(crossed,axis=-1),np.argmax(crossed,axis=-1),22)
    for name,value in categorical.items():family[name]=np.eye(23 if name.startswith('first') else 22)[value]
    sort=np.sort(z,axis=-1)
    diagnostics={'argmax_margin_le_.05':float(np.mean(sort[:,:,:,-1]-sort[:,:,:,-2]<=.05)),
        'argmin_margin_le_.05':float(np.mean(sort[:,:,:,1]-sort[:,:,:,0]<=.05)),
        'argmax_ties':float(np.mean(sort[:,:,:,-1]==sort[:,:,:,-2])),
        'argmin_ties':float(np.mean(sort[:,:,:,1]==sort[:,:,:,0]))}
    return family,diagnostics


def analyze_matrices(meta,matrices,destination,conditional=None):
    t=np.array(meta['tokens'],int);q=np.array(meta['q']);v=np.array(meta['values']);g=meta['greedy']
    base={k:meta[k] for k in ('cohort','window_id','dataset_id','series_id')};rows=[];assignments={};proxy=[]
    for support,mats in matrices.items():
        cross=mats['cross01'];full_coeff=coefficient(q)-np.diag(q)
        sefull=conditional_se(cross,*conditional[support],q,full_coeff) if conditional else meta.get('conditional_full_SE',{}).get(support,np.nan)
        full=score(cross,q,np.arange(len(q)));flag=not np.isfinite(sefull) or full['B_full_over_T']-1.96*sefull<=0
        meta.setdefault('conditional_full_SE',{})[support]=sefull
        for k in [1,3,5,9,17,len(q)]:
            for policy in FIXED+['random_singletons','random_groups']+ORACLES:
                repeats=range(16) if policy.startswith('random') else [0]
                for rep in repeats:
                    directions=[0,1] if policy in ORACLES else [-1]
                    for direction in directions:
                        lab=partition(policy,t,q,v,k,greedy=g,seed=SEED+rep,matrix=mats['U'+str(direction)] if direction>=0 else None)
                        evaluation=mats['U'+str(1-direction)] if direction>=0 else cross
                        result=score(evaluation,q,lab)
                        if abs(result['loss']-coarsening_identity(evaluation,q,lab))>1e-9:raise AssertionError('Coarsening identity failed')
                        top=partition('prob_top',t,q,v,k,greedy=g)
                        baseline=score(evaluation,q,top);delta=result['B_group_over_T']-baseline['B_group_over_T']
                        info=dict(base,support=support,K=k,policy=policy,random_rep=rep,direction=direction,
                            estimator='heldout_U'+str(1-direction) if direction>=0 else 'independent_cross01',
                            **result,delta_vs_top=delta,delta_retention=delta/result['B_full_over_T'] if abs(result['B_full_over_T'])>1e-12 else np.nan,
                            denominator_unreliable=flag,conditional_full_SE=sefull,conditional_delta_SE=np.nan,
                            B_group_raw_units=result['B_group']*meta['iqr'],T_raw_units=result['T']*meta['iqr'],
                            N_each_block=meta['N_per_block_token'],reference_paths=meta['paths'],
                            within_group_numeric_spread=max(float(np.ptp(v[lab==a])) for a in np.unique(lab)),
                            explicit_mass=float(q[np.bincount(lab)[lab]==1].sum()) if policy in ('prob_top','random_singletons','oracle_singletons') else np.nan)
                        if k==9 and conditional is not None and policy in FIXED:
                            info['conditional_delta_SE']=conditional_se(cross,*conditional[support],q,coefficient(q,lab)-coefficient(q,top))
                        elif k==9 and policy in FIXED:
                            info['conditional_delta_SE']=meta.get('conditional_delta_SE',{}).get(support,{}).get(policy,np.nan)
                        if k==9 and policy in FIXED:meta.setdefault('conditional_delta_SE',{}).setdefault(support,{})[policy]=info['conditional_delta_SE']
                        rows.append(info)
                        assignments[f'{support}_{k}_{policy}_{rep}_{direction}']=lab
                        if support=='strict22' and direction<0:
                            numeric_var=float(q@(v-q@v)**2);within=0.
                            for a in np.unique(lab):
                                ix=lab==a;p=q[ix];within+=float(p@(v[ix]-p@v[ix]/p.sum())**2)
                            proxy.append(dict(base,K=k,policy=policy,random_rep=rep,forced_coordinate_variance_capture=1-within/numeric_var if numeric_var>0 else np.nan))
        # Exact historical G/A/residual anchor, not K=3 oracle or numeric groups.
        if support in ('strict22','full31'):
            legacy,_=partition_labels(t,q,g,explicit_count=2) if meta['cohort']!='C' else (np.array(meta['legacy_labels']),0.)
            rows.append(dict(base,support=support,K=3,policy='historical_GAR',random_rep=0,direction=-1,estimator='independent_cross01',**score(cross,q,legacy)))
    csv(destination/'partitions.csv',rows);csv(destination/'forced_proxy.csv',proxy)
    np.savez_compressed(destination/'assignments.npz',**assignments)
    save(destination/'metadata.json',meta)


def analyze_context(cohort,run,w,out):
    started=time.perf_counter();t,q,v,psel,paths,context,receipt=read_reference(cohort,run,w)
    meta=dict(cohort=cohort,window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],
        tokens=t.tolist(),q=q.tolist(),values=v.tolist(),p_sel=psel.tolist(),iqr=w['context_iqr'],
        context_sha256=w['context_sha256'],greedy=int(t[np.argmin(abs(v-paths[0,:,0,0][np.argmax(q)]))]),**receipt)
    if cohort!='C':meta['greedy']=load(run/'reference'/w['window_id']/'query.json')['greedy']
    else:
        design=load(run/'full_token_reference'/w['window_id']/'design.json');meta['greedy']=design['greedy'];meta['legacy_labels']=[0 if x==design['greedy'] else 1 if x==design['alternative'] else 2 for x in t]
    matrix_dir=out/'matrices';matrix_dir.mkdir();matrices={};conditional={}
    for support,coords in SUPPORTS.items():
        z=(paths[:,:,:,coords].astype(float)-float(context[-1]))/w['context_iqr']
        mats,r0,r1=geometry(z);matrices[support]=mats;conditional[support]=(r0,r1)
        for block,m in mats.items():
            np.savez_compressed(matrix_dir/f'{support}_{block}.npz',matrix=m,tokens=t,q=q,decoded_values=v,
                context_iqr=w['context_iqr'],coordinates=coords,block=block,estimator='cross-block' if block=='cross01' else 'within-block U',N=paths.shape[2])
    analyze_matrices(meta,matrices,out,conditional)
    family,diagnostics=outcomes(paths,context,w['context_iqr']);outrows=[]
    for name,z in family.items():
        for policy in FIXED:
            lab=partition(policy,t,q,v,9,greedy=meta['greedy']);s=scalar_dependence(z[0],z[1],q,lab)
            outrows.append(dict(cohort=cohort,window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],outcome=name,policy=policy,
                kind='categorical_trace' if name.startswith(('arg','first')) else 'event' if name.startswith(('cross','directional')) else 'scalar',**s))
    csv(out/'outcomes.csv',outrows)
    for b in (0,1):
        profile=paths[b].mean(1);np.savez_compressed(out/f'profiles_block{b}.npz',conditional_mean=(profile-float(context[-1]))/w['context_iqr'],
            conditional_q10=(np.quantile(paths[b],.1,axis=1)-float(context[-1]))/w['context_iqr'],
            conditional_q90=(np.quantile(paths[b],.9,axis=1)-float(context[-1]))/w['context_iqr'],tokens=t,q=q)
    selected_features={k:w.get(k) for k in ('lag1','lag24','trend_iqr','diff_std_iqr','half_shift_iqr','zero_fraction','context_mean','context_std','context_iqr')}
    selected_features.update(q_entropy=float(-q@np.log(q)),q_max=float(q.max()),q_coverage_psel=float(psel.sum()),numeric_spread_IQR=float(np.ptp(v)/w['context_iqr']),**diagnostics)
    save(out/'context_features.json',selected_features)
    save(out/'receipt.json',dict(elapsed_seconds=time.perf_counter()-started,**receipt))


def balanced(frame,column):
    return float(frame.groupby('dataset_id')[column].mean().mean())


def aggregate(out):
    contexts=finalized_contexts(out);allp=pd.concat([pd.read_csv(d/'partitions.csv') for d in contexts],ignore_index=True)
    allp.to_csv(out/'per_series_partitions.csv',index=False,lineterminator='\n')
    allout=pd.concat([pd.read_csv(d/'outcomes.csv') for d in contexts],ignore_index=True);allout.to_csv(out/'per_series_outcomes.csv',index=False,lineterminator='\n')
    proxies=pd.concat([pd.read_csv(d/'forced_proxy.csv') for d in contexts]);proxies.to_csv(out/'forced_coordinate_proxy.csv',index=False,lineterminator='\n')
    # Average crossfit directions/random seeds within source before any source summaries.
    cols=['cohort','dataset_id','series_id','window_id','support','K','policy'];numeric=['B_group','B_full','T','B_group_over_T','B_full_over_T','loss_over_T','delta_vs_top','conditional_delta_SE']
    source=allp.groupby(cols,dropna=False)[numeric].mean().reset_index();summaries=[]
    for keys,frame in source.groupby(['cohort','support','K','policy']):
        row=dict(zip(['cohort','support','K','policy'],keys));row.update(sources=len(frame),datasets=frame.dataset_id.nunique())
        for name in numeric:row[name]=balanced(frame,name)
        row['panel_retention']=row['B_group_over_T']/row['B_full_over_T'] if abs(row['B_full_over_T'])>1e-12 else np.nan
        row['median_delta']=float(frame.delta_vs_top.median());row['delta_q25']=float(frame.delta_vs_top.quantile(.25));row['delta_q75']=float(frame.delta_vs_top.quantile(.75));row['positive_sources']=int((frame.delta_vs_top>0).sum())
        if keys[1]=='strict22' and keys[2]==9:
            rng=np.random.default_rng(2026120610);values=[]
            by=[f.delta_vs_top.to_numpy() for _,f in frame.groupby('dataset_id')]
            for _ in range(1999):values.append(np.mean([rng.choice(v,len(v),replace=True).mean() for v in by]))
            enough=min(map(len,by))>=2
            row['source_CI95_low'],row['source_CI95_high']=np.quantile(values,[.025,.975]) if enough else (np.nan,np.nan)
            row['source_interval_available']=enough
            ds=frame.groupby('dataset_id').delta_vs_top.mean();row['positive_datasets']=int((ds>0).sum())
            if len(ds)>1:row['leave_dataset_min']=min(float(ds.drop(i).mean()) for i in ds.index);row['leave_dataset_max']=max(float(ds.drop(i).mean()) for i in ds.index)
            drop=frame[~((frame.dataset_id=='monash_traffic')&frame.series_id.isin(['T000758','T000561']))]
            row['without_two_Traffic_delta']=balanced(drop,'delta_vs_top')
        summaries.append(row)
    panel=pd.DataFrame(summaries);panel.to_csv(out/'panel_summary.csv',index=False,lineterminator='\n')
    source.groupby(['cohort','dataset_id','support','K','policy'])[numeric].mean().reset_index().to_csv(out/'dataset_summary.csv',index=False,lineterminator='\n')
    source[(source.support=='strict22')&(source.K==9)].to_csv(out/'primary_source_results.csv',index=False,lineterminator='\n')
    features=[]
    for d in contexts:
        m=load(d/'metadata.json');features.append({k:m[k] for k in ('cohort','dataset_id','series_id','window_id')}|load(d/'context_features.json'))
    csv(out/'context_features.csv',features)
    outsummary=allout.groupby(['cohort','dataset_id','outcome','kind','policy'])[['sensitivity','group_sensitivity','between','total','expectation']].mean().reset_index()
    outsummary.groupby(['cohort','outcome','kind','policy'])[['sensitivity','group_sensitivity','between','total','expectation']].mean().reset_index().to_csv(out/'outcome_panel_summary.csv',index=False,lineterminator='\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4.2))
    plotted='R' if 'R' in panel.cohort.values else panel.cohort.iloc[0]
    for policy in FIXED+['random_singletons','random_groups']+ORACLES:
        f=panel[(panel.cohort==plotted)&(panel.support=='strict22')&(panel.policy==policy)&panel.K.isin([3,5,9,17])]
        axes[0].plot(f.K,100*f.panel_retention,marker='o',label=policy)
        axes[1].plot(f.K,100*f.loss_over_T,marker='o')
    axes[0].set(xlabel='Groups K',ylabel='Panel retained energy dependence (%)',title=plotted+' panel; oracles evaluated on independent U blocks')
    axes[1].set(xlabel='Groups K',ylabel='Loss / total energy (%)',title='Exact exhaustive mixtures; no runtime claim')
    axes[0].legend(fontsize=7);fig.tight_layout();fig.savefig(out/'quality_vs_K.png',dpi=180);fig.savefig(out/'quality_vs_K.pdf');plt.close(fig)
    heat=allout[(allout.cohort==plotted)&(allout.policy=='prob_top')].pivot(index='series_id',columns='outcome',values='sensitivity')
    fig,ax=plt.subplots(figsize=(12,6));im=ax.imshow(heat.values,aspect='auto',cmap='coolwarm',vmin=-.05,vmax=.5)
    ax.set_xticks(range(len(heat.columns)),heat.columns,rotation=70,ha='right',fontsize=8);ax.set_yticks(range(len(heat.index)),heat.index,fontsize=8);ax.set_title('Outcome-specific corrected dependence; different functionals, exploratory')
    fig.colorbar(im,ax=ax,label='Between / total variance (signed estimate)');fig.tight_layout();fig.savefig(out/'outcome_heatmap.png',dpi=180);plt.close(fig)
    # Profiles show all sources in a small-multiples grid; no favorable-case-only selection.
    rdirs=[d for d in contexts if load(d/'metadata.json')['cohort']==plotted];fig,axs=plt.subplots(4,5,figsize=(15,9),sharex=True)
    for ax,d in zip(axs.ravel(),rdirs):
        m=load(d/'metadata.json')
        with np.load(d/'profiles_block0.npz') as a:profile=a['conditional_mean'];q=a['q'];v=np.array(m['values']);order=np.argsort(v)
        for rank,i in enumerate(order):ax.plot(np.arange(1,23),profile[i,1:23],color=plt.cm.viridis(rank/max(1,len(q)-1)),alpha=.35,lw=.6)
        ax.set_title(m['dataset_id'].replace('monash_','')+' '+m['series_id'],fontsize=8);ax.axhline(0,color='grey',lw=.5)
    fig.suptitle(f'All {len(rdirs)} {plotted} sources: conditional means / context IQR; coordinate0 excluded');fig.tight_layout();fig.savefig(out/'conditional_profiles.png',dpi=160);plt.close(fig)
    save(out/'analysis_summary.json',dict(status='complete',classification='P:frozen candidate/source prospective comparison;other policies/outcomes secondary exploratory. C/R:exploratory development;cross-fit not prospective source validation',contexts=len(contexts),partition_rows=len(allp),outcome_rows=len(allout),source_units=source.window_id.nunique(),primary=panel[(panel.support=='strict22')&(panel.K==9)].to_dict('records')))


def finalize(directory):
    files={p.relative_to(directory).as_posix():sha(p) for p in directory.rglob('*') if p.is_file() and p.name!='complete.json'}
    save(directory/'complete.json',dict(status='complete',files=files,created_utc=datetime.now(timezone.utc).isoformat()))


def finalized_contexts(out):
    contexts=[]
    for d in sorted((out/'contexts').iterdir()):
        if not d.is_dir() or d.name.startswith('.pending-') or not (d/'complete.json').exists():continue
        marker=load(d/'complete.json')
        if marker['status']!='complete':continue
        if any(sha(d/name)!=digest for name,digest in marker['files'].items()):raise ValueError('Finalized context checksum mismatch')
        contexts.append(d)
    if not contexts:raise ValueError('No atomically finalized context available')
    return contexts


def main(args):
    output=Path(args.output).resolve()
    if output.exists():raise FileExistsError('Use a NEW analysis output path')
    pending=Path(str(output)+'.pending');pending.mkdir(parents=True,exist_ok=True);context_dir=pending/'contexts';context_dir.mkdir(exist_ok=True)
    if args.cached_from:
        previous=Path(args.cached_from).resolve();marker=load(previous/'complete.json')
        for name,digest in marker['files'].items():
            if sha(previous/name)!=digest:raise ValueError('Finalized cached analysis changed')
        for d in finalized_contexts(previous):
            if args.limit and len(list(context_dir.iterdir()))>=args.limit:break
            target=context_dir/d.name;shutil.copytree(d,target);meta=load(target/'metadata.json');matrices={}
            for support in SUPPORTS:
                matrices[support]={}
                for block in ('cross01','U0','U1'):
                    with np.load(target/'matrices'/f'{support}_{block}.npz') as f:matrices[support][block]=f['matrix']
            analyze_matrices(meta,matrices,target);finalize(target)
    else:
        count=0
        for cohort in args.cohorts:
            for run,w in references(cohort,args.run):
                if args.limit and count>=args.limit:break
                destination=context_dir/(cohort+'_'+w['window_id'])
                if not (destination/'complete.json').exists():
                    work=Path(tempfile.mkdtemp(prefix='.pending-',dir=context_dir));analyze_context(cohort,run,w,work);finalize(work);publish_directory(work,destination)
                count+=1;print('FINALIZED',cohort,w['dataset_id'],w['series_id'],flush=True)
    aggregate(pending)
    source_files=[Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_numerical_partitions.py',ROOT/'code/chronos_fpa/analysis/chronos_full_token_information.py',ROOT/'code/chronos_fpa/analysis/chronos_replication.py']
    save(pending/'analysis_sources.json',{p.relative_to(ROOT).as_posix():sha(p) for p in source_files})
    finalize(pending);publish_directory(pending,output)
    print('COMPLETE',output,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--cohorts',nargs='+',default=['R','C']);p.add_argument('--run');p.add_argument('--cached-from');p.add_argument('--limit',type=int);main(p.parse_args())
