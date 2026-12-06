"""Exploratory cross-source characterization; signed estimates are retained."""
from __future__ import annotations
import argparse
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
import torch
from chronos_io import ChronosConfigLite,create_tokenizer_from_config
from chronos_decoding import decode_token_samples_to_values
from chronos_consequence_information import conditional_label_test,transform,context_impulse
from chronos_temporal_propagation import context_phi,temporal_supports,seed_for
from chronos_offline_precision import holm
from benchmark_chronos_methodological import complete_snapshot,load,save,digest,csv
from analyze_chronos_contribution import finalize,validate_reduction
from results_io import publish_directory


def ridge_predict(train,y,test):
    train,test=np.asarray(train,float),np.asarray(test,float);y=np.asarray(y,float)
    mu=train.mean(0);sd=train.std(0);sd=np.where(sd>1e-12,sd,1.)
    a=(train-mu)/sd;b=(test-mu)/sd;center=y.mean()
    coef=np.linalg.solve(a.T@a+np.eye(a.shape[1]),a.T@(y-center))
    return center+b@coef


def main(args):
    root=Path(args.root);out=root/'characterization'
    if out.exists():raise FileExistsError(out)
    validate_reduction(root/'historical');temp=out.with_suffix('.v2.pending');temp.mkdir();old=ROOT/'result/incremental_campaign_20261126T132759Z';prior=ROOT/'result/temporal_propagation_20261203'
    files=[Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_consequence_information.py'];sources={}
    for path in files:
        dest=temp/'source_used'/path.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,dest);sources[path.relative_to(ROOT).as_posix()]=digest(path)
    cache=load(old/'model_cache.json');config=load(Path(cache['snapshot'])/'config.json')
    from types import SimpleNamespace
    tokenizer=create_tokenizer_from_config(ChronosConfigLite.from_transformers_config(SimpleNamespace(chronos_config=config['chronos_config'])))
    torch.set_num_threads(1)
    contexts=np.load(old/'contexts.npz',allow_pickle=False)
    roles=pd.read_csv(prior/'candidate_design/candidate_roles.csv');candidates=pd.read_csv(prior/'h1_v1/candidate_blocks.csv')
    keys=['window_id','dataset_id','series_id','b','token'];frame=candidates.merge(roles[keys+['historical_role']],on=keys,validate='many_to_one')
    frame=frame[(frame.historical_role=='probability_ranked')&(frame.q50>=.05)&(frame.block==0)].copy()
    frame['selection_score']=frame[[f'fixed22_{m}_ed' for m in ('greedy','persistent','ar1')]].min(axis=1)
    chosen=frame.sort_values(['window_id','selection_score','b','token'],ascending=[True,False,True,True]).drop_duplicates('window_id')
    windows=[w for w in load(old/'cohort.json')['windows'] if w['study']=='H1'];lookup={w['window_id']:w for w in windows};tests=[];features=[]
    for index,w in enumerate(windows):
        directory=old/'H1'/w['window_id'];forks=load(directory/'forks.json');f=forks[0]
        # Numerical support moments use saved dequantized explicit values.
        # This is deliberately the frozen explicit+residual coarse partition;
        # residual jump moments are not invented as a singleton value.
        values=f['candidate_values'];g=f['greedy'];iqr=w['context_iqr'];j=np.array([(values[str(t)]-values[str(g)])/iqr for t in f['selected_tokens']]);weights=np.array([f['probabilities'][str(t)] for t in f['selected_tokens']])
        # Deterministic tokenizer only: no pretrained model load or forward.
        context=contexts[w['window_id']].copy();_,_,scale=tokenizer.context_input_transform(torch.from_numpy(context)[None]);support=sorted(map(int,f['probabilities']))
        numeric=decode_token_samples_to_values(tokenizer,torch.tensor(support)[:,None],scale).numpy()[:,0]
        for token in f['selected_tokens']:
            if float(numeric[support.index(token)])!=float(values[str(token)]):raise ValueError('Saved tokenizer dequantization parity failed')
        fullq=np.array([f['probabilities'][str(t)] for t in support]);fullj=(numeric.astype(float)-values[str(g)])/iqr
        feat={k:w[k] for k in ('window_id','dataset_id','series_id','context_iqr','context_std','trend_iqr','diff_std_iqr','lag1','lag24','half_shift_iqr','zero_fraction')}
        feat.update(explicit_q_abs_J=float(weights@abs(j)),explicit_q_J2=float(weights@(j*j)),max_abs_J=float(max(abs(j))),residual_mass=f['residual_mass'],
            entropy_q50=f['entropy_q50'],margin=f['margin'],q_greedy=f['probabilities'][str(g)])
        feat.update(full_q_abs_J=float(fullq@abs(fullj)),full_q_J2=float(fullq@(fullj*fullj)),full_q_J_mean=float(fullq@fullj),full_q_J_variance=float(fullq@(fullj*fullj)-(fullq@fullj)**2),full_support_width=float(np.ptp(fullj)))
        features.append(feat)
        hit=chosen[chosen.window_id.eq(w['window_id'])]
        if not len(hit):tests.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],available=False,p_iut3=1.));continue
        row=hit.iloc[0];b=int(row.b);token=int(row.token);marker,records=complete_snapshot(directory)
        pair=lambda t:sorted([(m,a) for m,a in records if m['identity']['role']=='conditional' and m['identity']['position']==b and m['identity']['token']==t],key=lambda x:x[0]['identity']['block'])
        aa=pair(token);gg=pair(forks[b]['greedy']);context=records[0][1]['context'];greedy=records[0][1]['greedy_values'];coords=temporal_supports(b)['fixed22'];fit=context_impulse(context,w['lag']);phi=context_phi(context)
        record=dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],available=True,b=b,token=token,q50=row.q50,J_iqr=row.J_iqr,selection_score=row.selection_score)
        for law in ('unchanged','persistent','ar1'):
            z=[[transform(a['values'],b,coords,greedy[b],iqr,phi,fit['impulse'],law,context[-1]) for m,a in pair] for pair in (aa,gg)]
            test=conditional_label_test([z[0][0],z[1][0]],[z[0][1],z[1][1]],[.5,.5],args.permutations,np.random.default_rng(seed_for(f'common_old:{w["window_id"]}:{law}',2026120401)))
            record[law+'_p']=test['p']
        record['p_iut3']=max(record[law+'_p'] for law in ('unchanged','persistent','ar1'));tests.append(record)
        if index%25==0:print('COMMON HISTORICAL',index+1,len(windows),flush=True)
    testdf=pd.DataFrame(tests);testdf['p_holm3']=holm(testdf.p_iut3.to_numpy());csv(temp/'historical_common_tests.csv',testdf)
    feat=pd.DataFrame(features);csv(temp/'context_local_features.csv',feat)
    measurement=pd.read_csv(root/'historical/measurements.csv');summaries=[];rng=np.random.default_rng(2026120401)
    for (b,support,law),part in measurement[~measurement.law.eq('same_token')].groupby(['b','support','law']):
        for ds,block in [('ALL',part),*list(part.groupby('dataset_id'))]:
            a=block.between_energy.to_numpy();t=block.total_energy.to_numpy();groups=block.dataset_id.to_numpy();bs=[]
            for _ in range(999):
                ix=np.concatenate([rng.choice(np.flatnonzero(groups==d),np.sum(groups==d),replace=True) for d in np.unique(groups)])
                bs.append((a[ix].mean(),a[ix].sum()/t[ix].sum()))
            lo,hi=np.quantile(bs,[.025,.975],axis=0)
            summaries.append(dict(b=b,support=support,law=law,dataset_id=ds,sources=len(block),mean_B=float(a.mean()),median_B=float(np.median(a)),negative_estimates=int((a<0).sum()),
                B_total_ratio=float(a.sum()/t.sum()),mean_B_CI95_low=lo[0],mean_B_CI95_high=hi[0],ratio_CI95_low=lo[1],ratio_CI95_high=hi[1],interval_scope='source bootstrap within fixed datasets, descriptive; no population sampling claim'))
    csv(temp/'weighted_summaries.csv',summaries)
    numeric=['trend_iqr','diff_std_iqr','lag1','lag24','half_shift_iqr','zero_fraction','full_q_abs_J','full_q_J2','full_q_J_mean','full_q_J_variance','full_support_width','residual_mass']
    local=['entropy_q50','margin','q_greedy'];predictions=[];metrics=[]
    base=measurement[(measurement.b==0)&measurement.support.eq('fixed22')].merge(feat,on=['window_id','dataset_id','series_id'],validate='many_to_one',suffixes=('','_feature'))
    for law,part in base.groupby('law'):
        for scale in ('iqr','std'):
            y=part.between_energy.to_numpy()*(part.context_iqr/part.context_std).to_numpy() if scale=='std' else part.between_energy.to_numpy()
            for ds in sorted(part.dataset_id.unique()):
                train=part.dataset_id.ne(ds).to_numpy();test=~train;truth=y[test];result={}
                for name,cols in [('numeric_context',numeric),('numeric_context_plus_local',numeric+local)]:
                    x=part[cols].to_numpy();pred=ridge_predict(x[train],y[train],x[test]);result[name]=pred
                    for wid,v,t in zip(part.loc[test,'window_id'],pred,truth):predictions.append(dict(window_id=wid,dataset_id=ds,law=law,scale=scale,model=name,prediction=v,target=t))
                a=(result['numeric_context']-truth)**2;b=(result['numeric_context_plus_local']-truth)**2;delta=b-a
                bs=[rng.choice(delta,len(delta),replace=True).mean() for _ in range(1999)]
                metrics.append(dict(dataset_id=ds,law=law,scale=scale,sources=len(truth),numeric_MSE=a.mean(),augmented_MSE=b.mean(),delta_MSE=delta.mean(),delta_CI95_low=np.quantile(bs,.025),delta_CI95_high=np.quantile(bs,.975),
                    numeric_rank_correlation=pd.Series(result['numeric_context']).rank().corr(pd.Series(truth).rank()),augmented_rank_correlation=pd.Series(result['numeric_context_plus_local']).rank().corr(pd.Series(truth).rank()),
                    scope='fixed ridge1; training-only scaling; held-out whole dataset; noisy signed model-law outcome, not forecasting error; fixed-score source bootstrap'))
    csv(temp/'descriptor_predictions.csv',predictions);csv(temp/'descriptor_transfer.csv',metrics)
    save(temp/'summary.json',dict(status='complete',historical_common_available=int(testdf.available.sum()),historical_common_ED3_rejections=int((testdf.p_holm3<=.05).sum()),historical_common_positive_datasets=sorted(testdf[testdf.p_holm3<=.05].dataset_id.unique()),
        source_hashes=sources,addendum_sha256=digest(root/'characterization_addendum.json'),note='Exploratory characterization of old inspected cohort. Full-q50 numerical moments use deterministic context tokenizer with exact saved explicit-value parity. No pretrained model calls or observed future.'))
    finalize(temp);publish_directory(temp,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--permutations',type=int,default=19999);main(p.parse_args())
