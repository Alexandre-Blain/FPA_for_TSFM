"""Held-out whole-path tests and descriptive characterization; saved H1 only."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from chronos_temporal_propagation import (MODELS, seed_for, prediction,
    temporal_supports, permutation_statistics, intersection_holm, paired_bootstrap)
from chronos_offline_precision import holm
from benchmark_chronos_methodological import load,save,digest,csv
from results_io import publish_directory


def verify(directory):
    marker=load(directory/'complete.json')
    if marker['status']!='complete':raise ValueError('Finalized input required')
    for name,value in marker['files'].items():
        if digest(directory/name)!=value:raise ValueError('Changed input: '+name)
    return marker


def source_mean(frame,columns,groups):
    """One original series contributes once within each requested cell."""
    one=frame.groupby([*groups,'window_id'],as_index=False)[columns].mean()
    return one.groupby(groups,as_index=False)[columns].mean()


def rank_correlation(x,y):
    # Average ranks handle ties without the optional scipy dependency.
    x=pd.Series(np.asarray(x,float));y=pd.Series(np.asarray(y,float))
    return float(x.rank(method='average').corr(y.rank(method='average'))) if min(x.std(),y.std())>1e-12 else None


def characterize(frame,out):
    frame=frame.copy()
    frame['min3_ed']=frame[[f'fixed22_{m}_ed' for m in MODELS]].min(axis=1)
    frame['min3_ed_minus_null']=frame.min3_ed-frame.fixed22_null_ed
    frame['centered_ed_minus_null']=frame.fixed22_centered_ed-frame.fixed22_centered_null_ed
    frame['conditional_weighted_residual']=frame.q50*frame.min3_ed_minus_null
    frame['joint_weighted_residual']=frame.joint_prefix_token_probability*frame.min3_ed_minus_null
    frame['raw_w1_growth']=frame.late8_greedy_w1-frame.early8_greedy_w1
    frame['null_w1_growth']=frame.late8_null_w1-frame.early8_null_w1
    frame['excess_w1_growth']=frame.raw_w1_growth-frame.null_w1_growth
    for scale in ('std','raw'):
        factor=frame.iqr/frame.context_std if scale=='std' else frame.iqr
        frame[f'min3_ed_minus_null_{scale}']=frame.min3_ed_minus_null*factor
    keys=['window_id','dataset_id','series_id','b','token']
    quantities=['min3_ed','min3_ed_minus_null','centered_ed_minus_null','raw_w1_growth','null_w1_growth','excess_w1_growth',
        'early8_delta_mean','late8_delta_mean','fixed22_variance_difference','conditional_weighted_residual','joint_weighted_residual']
    quantities += [f'{s}_{m}_{d}' for s in ('fixed22','full','early8','late8','final8') for m in (*MODELS,'null') for d in ('ed','w1')]
    tables=[]
    for group in (['dataset_id','block'],['dataset_id','b','block'],['b','block']):
        table=source_mean(frame,quantities,group)
        table['sources']=frame.groupby(group).window_id.nunique().to_numpy()
        name='_'.join(group)
        csv(out/f'summary_{name}.csv',table)
        tables.append(name)
    a=frame[frame.block.eq(0)].set_index(keys);b=frame[frame.block.eq(1)].set_index(keys).loc[a.index]
    repeat=[]
    for key,aa in a.groupby(level=0,sort=False):
        bb=b.loc[aa.index]
        rho=rank_correlation
        repeat.append(dict(window_id=key,dataset_id=aa.index[0][1],candidates=len(aa),
            rank_rho_min3_ed=rho(aa.min3_ed,bb.min3_ed),rank_rho_residual=rho(aa.min3_ed_minus_null,bb.min3_ed_minus_null),
            rank_rho_abs_jump=rho(aa.abs_J_iqr,bb.min3_ed_minus_null),
            mean_residual_block0=aa.min3_ed_minus_null.mean(),mean_residual_block1=bb.min3_ed_minus_null.mean(),
            positive_residual_both=float(((aa.min3_ed_minus_null>0)&(bb.min3_ed_minus_null>0)).mean()),
            raw_growth_positive_both=float(((aa.raw_w1_growth>0)&(bb.raw_w1_growth>0)).mean()),
            excess_growth_positive_both=float(((aa.excess_w1_growth>0)&(bb.excess_w1_growth>0)).mean()),
            mean_sign_reversal_block0=float((aa.early8_delta_mean*aa.late8_delta_mean<0).mean()),
            mean_sign_reversal_both=float(((aa.early8_delta_mean*aa.late8_delta_mean<0)&(bb.early8_delta_mean*bb.late8_delta_mean<0)).mean())))
    csv(out/'within_source_replication.csv',repeat)
    controls=[]
    for wid,g in frame[frame.block.eq(1)].groupby('window_id',sort=False):
        controls.append(dict(window_id=wid,dataset_id=g.dataset_id.iloc[0],series_id=g.series_id.iloc[0],
            distinct_abs_jump_rounded12=int(g.abs_J_iqr.round(12).nunique()),distinct_bin_width_rounded12=int(g.bin_width_iqr.round(12).nunique()),
            min_q50=float(g.q50.min()),max_q50=float(g.q50.max()),min_prefix=float(g.prefix_probability.min()),
            rho_q50_residual=rank_correlation(g.q50,g.min3_ed_minus_null),
            rho_abs_J_residual=rank_correlation(g.abs_J_iqr,g.min3_ed_minus_null),
            median_residual=float(g.min3_ed_minus_null.median())))
    csv(out/'source_quantization_and_controls.csv',controls)
    # Explicitly descriptive candidate counts: none is an independent-series test.
    descriptions=[]
    for (ds,block),g in frame.groupby(['dataset_id','block'],sort=False):
        descriptions.append(dict(dataset_id=ds,block=int(block),sources=g.window_id.nunique(),candidates=len(g),
            residual_positive=int((g.min3_ed_minus_null>0).sum()),raw_growth_positive=int((g.raw_w1_growth>0).sum()),
            null_growth_positive=int((g.null_w1_growth>0).sum()),excess_growth_positive=int((g.excess_w1_growth>0).sum()),
            sign_reversal=int((g.early8_delta_mean*g.late8_delta_mean<0).sum()),
            median_residual=float(g.min3_ed_minus_null.median()),median_centered_residual=float(g.centered_ed_minus_null.median())))
    csv(out/'descriptive_candidate_counts.csv',descriptions)
    # Model controls were frozen; outcome and transforms are recorded here before fitting.
    core=['log_abs_J','sign_J','b4','b9','phi','std_iqr']
    extra=['log_q50','entropy_q50','log_prefix','log_bin_width']
    frame['log_abs_J']=np.log1p(frame.abs_J_iqr);frame['sign_J']=np.sign(frame.J_iqr)
    frame['b4']=frame.b.eq(4).astype(float);frame['b9']=frame.b.eq(9).astype(float)
    frame['std_iqr']=frame.context_std/frame.iqr;frame['log_q50']=np.log(frame.q50)
    frame['log_prefix']=np.log(frame.prefix_probability);frame['log_bin_width']=np.log1p(frame.bin_width_iqr)
    scores=[];coefficients=[]
    for normalization in ('iqr','std','raw'):
        target='min3_ed_minus_null'+('' if normalization=='iqr' else '_'+normalization)
        for heldout in sorted(frame.dataset_id.unique()):
            train=frame[frame.block.eq(0)&frame.dataset_id.ne(heldout)]
            test=frame[frame.block.eq(1)&frame.dataset_id.eq(heldout)]
            wt=(1/train.groupby('window_id').window_id.transform('size')).to_numpy();wt=wt/wt.sum()
            wv=(1/test.groupby('window_id').window_id.transform('size')).to_numpy();wv=wv/wv.sum()
            y=train[target].to_numpy();yv=test[target].to_numpy()
            for name,features in [('intercept',[]),('numerical_controls',core),('plus_probabilities',core+extra)]:
                xt=train[features].to_numpy();xv=test[features].to_numpy()
                mean=np.sum(wt[:,None]*xt,axis=0);sd=np.sqrt(np.sum(wt[:,None]*(xt-mean)**2,axis=0));sd=np.where(sd>1e-12,sd,1)
                design=np.column_stack((np.ones(len(train)),(xt-mean)/sd));validation=np.column_stack((np.ones(len(test)),(xv-mean)/sd))
                coef,_,rank,sing=np.linalg.lstsq(design*np.sqrt(wt[:,None]),y*np.sqrt(wt),rcond=None)
                pred=validation@coef
                scores.append(dict(normalization=normalization,heldout_dataset=heldout,model=name,train_sources=train.window_id.nunique(),test_sources=test.window_id.nunique(),
                    mse=float(np.sum(wv*(pred-yv)**2)),mae=float(np.sum(wv*np.abs(pred-yv))),rank=int(rank),
                    condition_number=float(sing.max()/sing.min()) if sing.min()>0 else None))
                for j,feature in enumerate(['intercept',*features]):
                    coefficients.append(dict(normalization=normalization,heldout_dataset=heldout,model=name,feature=feature,coefficient=float(coef[j]),
                        train_mean=0. if j==0 else float(mean[j-1]),train_sd=1. if j==0 else float(sd[j-1])))
    csv(out/'C2_leave_dataset_out_scores.csv',scores);csv(out/'C2_coefficients.csv',coefficients)
    save(out/'C2_definition.json',dict(target='min over three direct fixed22 ED distances minus matched N20 null ED; descriptive biased finite-sample distance residual',
        controls=core,extra=extra,training='block0 other four datasets, source-balanced least squares, train-only standardization, no regularization/search',
        validation='block1 omitted dataset; fixed previously inspected cohort, not prospective validation',normalizations=['IQR','std','raw'],
        dependence='Source weights balance correlated candidates; coefficients are not population inference. Separate MC blocks share the same one N20 null in the target.'))
    return frame


def main(args):
    start=time.perf_counter();cpu=time.process_time();data=Path(args.data);out=Path(args.output)
    if out.exists():raise FileExistsError(out)
    input_marker=verify(data);plan=load(Path(args.plan))
    if digest(Path(args.plan))!=load(data/'manifest.json')['plan_sha256']:raise ValueError('Plan changed')
    pending=out.with_name(out.name+'.pending');pending.mkdir(parents=True,exist_ok=True)
    source_files=[Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_temporal_propagation.py']
    source_hashes={str(p.relative_to(ROOT)):digest(p) for p in source_files}
    used=pending/'source_used';used.mkdir(exist_ok=True)
    for p in source_files:
        target=used/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() and digest(target)!=digest(p):raise ValueError('Executed source changed on resume')
        if not target.exists():target.write_bytes(p.read_bytes())
    selections=pd.read_csv(data/'selections_block0.csv');all_rows=pd.read_csv(data/'candidate_blocks.csv')
    if len(selections)!=320 or selections.window_id.nunique()!=320:raise ValueError('One selection per planned source required')
    (pending/'windows').mkdir(exist_ok=True)
    tests=[];boot=[];profile_ci=[];index=[]
    for number,s in selections.iterrows():
        wid=s.window_id;branch=int(s.b);token=int(s.token);scale=float(s.iqr);phi=float(s.phi);jump=float(s.J_raw)
        destination=(Path(args.reuse_checkpoints) if args.reuse_checkpoints else pending)/'windows'/wid
        if destination.exists():
            verify(destination);payload=load(destination/'tests.json')
            if args.reuse_checkpoints:
                cache=Path(args.reuse_checkpoints)/'source_used'
                for name,value in payload['source_hashes'].items():
                    if digest(cache/name)!=value:raise ValueError('Cached executed source changed')
                math_name=str((ROOT/'code/chronos_fpa/analysis/chronos_temporal_propagation.py').relative_to(ROOT))
                if payload['source_hashes'][math_name]!=source_hashes[math_name]:raise ValueError('Cached mathematical source differs')
                if any(t['permutations']!=plan['permutations'] or t['group_size']!=20 for t in payload['tests']):raise ValueError('Cached test scope differs')
            elif payload['source_hashes']!=source_hashes:raise ValueError('Changed review code')
        elif args.reuse_checkpoints:
            raise ValueError('Requested reusable finalized checkpoint absent')
        else:
            with np.load(data/'windows'/wid/'selected_paths.npz',allow_pickle=False) as archive:paths={k:archive[k].astype(float) for k in archive.files}
            coords=temporal_supports(branch)['fixed22'];candidate=all_rows[all_rows.window_id.eq(wid)&all_rows.b.eq(branch)&all_rows.token.eq(token)].set_index('block')
            discovery=candidate.loc[0];signs=np.sign([discovery.early8_delta_mean,discovery.late8_delta_mean])
            reversal=signs if np.prod(signs)<0 else None
            result=[]
            for model in MODELS:
                label=f'{wid}:{branch}:{token}:{model}:heldout';seed=seed_for(label,plan['seed'])
                predicted=prediction(paths['G1'],branch,jump,phi,coords,model)/scale
                stat=permutation_statistics(paths['A1'][:,coords]/scale,predicted,plan['permutations'],np.random.default_rng(seed),
                    chunk=plan['permutation_chunk'],reversal_signs=reversal if model=='greedy' else None)
                result.append(dict(window_id=wid,dataset_id=s.dataset_id,series_id=s.series_id,b=branch,token=token,model=model,seed=seed,**stat))
            # Null is descriptive in the frozen plan: no additional control-testing family.
            rng=np.random.default_rng(seed_for(f'{wid}:paired_bootstrap',plan['seed']));repeats=plan['bootstrap_repeats']
            inn=rng.integers(0,20,(repeats,20));br=[];ci=[]
            for block in (0,1):
                ia=rng.integers(0,20,(repeats,20));ig=rng.integers(0,20,(repeats,20))
                bs,interval,response=paired_bootstrap(paths[f'G{block}'],paths[f'A{block}'],paths['N'],branch,phi,scale,ia,ig,inn)
                br.append(dict(window_id=wid,dataset_id=s.dataset_id,series_id=s.series_id,b=branch,token=token,block=block,**bs));ci.append(np.column_stack((response,interval)))
            temporary=destination.with_name('.pending-'+wid);temporary.mkdir(exist_ok=False)
            payload=dict(source_hashes=source_hashes,tests=result,bootstrap=br,reversal_discovery=bool(reversal is not None))
            save(temporary/'tests.json',payload)
            with (temporary/'mean_ci.npz').open('wb') as stream:np.savez_compressed(stream,profile=np.stack(ci))
            save(temporary/'complete.json',dict(status='complete',files={p.name:digest(p) for p in temporary.iterdir() if p.is_file()}));publish_directory(temporary,destination)
        tests.extend(payload['tests']);boot.extend(payload['bootstrap']);index.append(dict(window_id=wid,dataset_id=s.dataset_id,series_id=s.series_id,b=branch,token=token))
        with np.load(destination/'mean_ci.npz',allow_pickle=False) as archive:profile_ci.append(archive['profile'])
        print(f'Validated {number+1}/320: {s.dataset_id} {s.series_id}',flush=True)
    table=pd.DataFrame(tests);csv(pending/'whole_path_tests.csv',table);csv(pending/'paired_bootstrap_intervals.csv',boot)
    decisions=selections.copy()
    for metric in ('ed','w1'):
        p=table.pivot(index='window_id',columns='model',values='p_'+metric).loc[selections.window_id,list(MODELS)].to_numpy()
        raw,adjusted=intersection_holm(p,320);decisions['iut_'+metric]=raw;decisions['holm_iut_'+metric]=adjusted
        decisions['reject_'+metric]=adjusted<=.05
    gre=table[table.model.eq('greedy')].set_index('window_id').loc[selections.window_id]
    decisions['reversal_p']=gre.get('p_reversal',pd.Series(1.,index=gre.index)).fillna(1).to_numpy()
    decisions['reversal_holm']=holm(decisions.reversal_p.to_numpy());decisions['reject_reversal']=decisions.reversal_holm<=.05
    metrics=all_rows.set_index(['window_id','b','token','block'])
    selected_columns={}
    for block in (0,1):
        selected=metrics.loc[[(s.window_id,int(s.b),int(s.token),block) for s in selections.itertuples()]]
        for col in selected.columns:
            if col.startswith(('fixed22_','early8_','late8_','full_','final8_')):selected_columns[f'{col}_block{block}']=selected[col].to_numpy()
    decisions=pd.concat([decisions,pd.DataFrame(selected_columns,index=decisions.index)],axis=1)
    csv(pending/'selected_source_decisions.csv',decisions)
    group=decisions.groupby('dataset_id',sort=False)
    summary=group.agg(sources=('window_id','size'),ED_IUT_rejections=('reject_ed','sum'),W1_IUT_rejections=('reject_w1','sum'),reversal_rejections=('reject_reversal','sum')).reset_index()
    csv(pending/'selected_dataset_tests.csv',summary)
    characterized=characterize(all_rows,pending)
    csv(pending/'mean_ci_index.csv',index)
    with (pending/'selected_mean_profiles.npz').open('wb') as stream:np.savez_compressed(stream,profiles=np.stack(profile_ci),columns=np.array(['mean','lower95','upper95']))
    save(pending/'manifest.json',dict(status='complete',sources=320,tests=len(tests),permutations_per_test=plan['permutations'],bootstrap_repeats=plan['bootstrap_repeats'],
        primary_ED_rejections=int(decisions.reject_ed.sum()),secondary_W1_rejections=int(decisions.reject_w1.sum()),secondary_reversal_rejections=int(decisions.reject_reversal.sum()),
        reversal_scope='Directional exchangeability diagnostics; not exact tests of general equal-mean nulls. Bootstrap CIs pointwise; no controlled reversal/phase classification claim.',
        reused_finalized_checkpoints=str(args.reuse_checkpoints) if args.reuse_checkpoints else None,
        reused_complete_hashes={s.window_id:digest(Path(args.reuse_checkpoints)/'windows'/s.window_id/'complete.json') for s in selections.itertuples()} if args.reuse_checkpoints else {},
        input_complete_sha256=digest(data/'complete.json'),source_hashes=source_hashes,plan_sha256=digest(Path(args.plan)),
        whole_paths=True,shared_single_null=True,observed_futures_read=False,new_model_draws=0,wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu))
    save(pending/'complete.json',dict(status='complete',files={p.relative_to(pending).as_posix():digest(p) for p in pending.rglob('*') if p.is_file()}))
    publish_directory(pending,out);print('Held-out review complete',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',required=True);p.add_argument('--output',required=True);p.add_argument('--plan',required=True)
    p.add_argument('--reuse-checkpoints',help='Read only atomically finalized per-window test checkpoints from an interrupted outer summary')
    main(p.parse_args())
