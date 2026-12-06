"""Offline scientific review, independent of bounded local model collection."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from chronos_consequence_information import (LAWS,energy_cross,conditional_label_test,context_impulse,transform,natural_ht_energy,fitted_response_kernel)
from chronos_temporal_propagation import context_phi,temporal_supports,permutation_statistics,seed_for
from chronos_methodological_features import grouped_records
from chronos_offline_precision import holm,distances
from benchmark_chronos_methodological import complete_snapshot,load,save,digest,csv,clean
from results_io import publish_directory


def archive(out):
    paths=[Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_consequence_information.py']
    hashes={p.relative_to(ROOT).as_posix():digest(p) for p in paths}
    for p in paths:
        dest=out/'source_used'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists() and digest(dest)!=digest(p):raise ValueError('Analysis source changed on resume')
        if not dest.exists():shutil.copyfile(p,dest)
    return hashes


def finalize(path):
    save(path/'complete.json',dict(status='complete',files={p.relative_to(path).as_posix():digest(p) for p in path.rglob('*') if p.is_file() and p.name!='complete.json'}))


def validate_reduction(path):
    marker=load(path/'complete.json')
    for name,value in marker['files'].items():
        if digest(path/name)!=value:raise ValueError('Reduction changed: '+name)


def historical(root,perms):
    started=time.perf_counter();old=ROOT/'result/incremental_campaign_20261126T132759Z';out=root/'historical'
    if out.exists():raise FileExistsError(out)
    pending=out.with_suffix('.pending');pending.mkdir(exist_ok=True);hashes=archive(pending)
    windows=[w for w in load(old/'cohort.json')['windows'] if w['study']=='H1'];rows=[];pairs=[];receipts=[]
    for wi,w in enumerate(windows):
        dest=pending/'windows'/w['window_id']
        if dest.exists():
            validate_reduction(dest);d=load(dest/'data.json')
            if d['sources']!=hashes:raise ValueError('Reduction source mismatch')
        else:
            marker,records=complete_snapshot(old/'H1'/w['window_id']);forks=load(old/'H1'/w['window_id']/'forks.json')
            c=records[0][1]['context'];g=records[0][1]['greedy_values'];iqr=float(np.subtract(*np.percentile(c,[75,25])));phi=context_phi(c);fit=context_impulse(c,w['lag'])
            r=[];pair_rows=[]
            for f in (f for f in forks if f['b'] in (0,4,9)):
                b=f['b'];tokens,weights,groups=grouped_records(records,f);gi=tokens.index(f['greedy'])
                arrays=[[a['values'] for m,a in group] for group in groups]
                for support,coords in temporal_supports(b).items():
                    for law in LAWS:
                        z=[[transform(a,b,coords,g[b],iqr,phi,fit['impulse'],law,center=c[-1]) for a in group] for group in arrays]
                        left=[a[0] for a in z];right=[a[1] for a in z];energy=energy_cross(left,right,weights)
                        row=dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],b=b,support=support,law=law,
                            prefix_mass=f['greedy_prefix_mass'],residual_mass=f['residual_mass'],phi=phi,arp_p=fit['p'],arp_radius=fit['spectral_radius'],arp_unstable=fit['unstable'],
                            **{k:v for k,v in energy.items() if k!='matrix'})
                        if support=='fixed22':
                            test=conditional_label_test(left,right,weights,perms,np.random.default_rng(seed_for(f'weighted:{w["window_id"]}:{b}',2026120401)))
                            np.testing.assert_allclose(test['statistic'],energy['between_energy'],atol=1e-10)
                            row.update(p=test['p'],permutations=perms)
                            m=energy['matrix'];diag=np.diag(m)
                            for i in range(len(tokens)):
                                for j in range(i+1,len(tokens)):
                                    ed=m[i,j]+m[j,i]-diag[i]-diag[j]
                                    pair_rows.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],b=b,law=law,
                                        token_i=tokens[i],token_j=tokens[j],wi=weights[i],wj=weights[j],ED_cross=ed,contribution=weights[i]*weights[j]*ed,
                                        includes_extreme=(len(f['selected_tokens'])==5 and (tokens[i]==f['selected_tokens'][-1] or tokens[j]==f['selected_tokens'][-1])),includes_residual=tokens[i] is None or tokens[j] is None))
                        r.append(row)
                null=[a['values'] for m,a in records if m['identity']['role']=='null' and m['identity']['position']==b]
                if len(null)!=1 or len(null[0])!=20:raise ValueError('Single historical N20 null required')
                coords=temporal_supports(b)['fixed22'];left=[arrays[gi][0][:,coords]/iqr,null[0][:10,coords]/iqr];right=[arrays[gi][1][:,coords]/iqr,null[0][10:,coords]/iqr]
                test=conditional_label_test(left,right,[.5,.5],perms,np.random.default_rng(seed_for(f'null:{w["window_id"]}:{b}',2026120401)))
                r.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],b=b,support='fixed22_null_N20_vs_N10',law='same_token',
                    between_energy=energy_cross(left,right,[.5,.5])['between_energy'],p=test['p'],permutations=perms))
            d=dict(sources=hashes,rows=r,pairs=pair_rows,receipt=dict(window_id=w['window_id'],snapshot_id=marker['snapshot_id'],complete_sha256=digest(old/'H1'/w['window_id']/'complete.json'),
                ensembles=marker['ensembles'],paths=marker['paths'],context_sha256=w['context_sha256'],arp=clean(fit)))
            temp=dest.with_name('.pending-'+w['window_id']);temp.mkdir(parents=True,exist_ok=False);save(temp/'data.json',d);finalize(temp);publish_directory(temp,dest)
        rows.extend(d['rows']);pairs.extend(d['pairs']);receipts.append(d['receipt'])
        print('WEIGHTED',wi+1,len(windows),w['dataset_id'],w['series_id'],flush=True)
    df=pd.DataFrame(rows);primary=df[df.support.eq('fixed22')].copy();tests=[]
    for b in (0,4,9):
        block=primary[primary.b.eq(b)];p=block.pivot(index='window_id',columns='law',values='p').reindex(columns=LAWS)
        if len(p)!=320 or p.isna().any().any():raise ValueError('Full Holm320 family required')
        p['p_iut4']=p.max(axis=1);p['p_holm4']=holm(p.p_iut4.to_numpy());p['b']=b
        tests.extend(p.reset_index().to_dict('records'))
    tf=pd.DataFrame(tests);meta=pd.DataFrame(windows)[['window_id','dataset_id','series_id']];tf=tf.merge(meta,on='window_id')
    csv(pending/'measurements.csv',df);csv(pending/'pair_contributions.csv',pairs);csv(pending/'tests.csv',tf);save(pending/'raw_receipts.json',receipts)
    counts={str(b):int(((tf.b==b)&(tf.p_holm4<=.05)).sum()) for b in (0,4,9)}
    save(pending/'summary.json',dict(status='complete',windows=len(windows),positions=[0,4,9],primary_b0_rejections=counts['0'],separate_family_counts=counts,
        primary_positive_datasets=sorted(tf[(tf.b==0)&(tf.p_holm4<=.05)].dataset_id.unique()),permutations=perms,
        null_note='Each historical N20 null split disjoint N10/N10; greedy N20/N20. No artificial independent model draws.',wall_seconds=time.perf_counter()-started,
        observed_future_used=False,source_hashes=hashes,plan_sha256=digest(root/'sprint_plan.json')))
    finalize(pending);publish_directory(pending,out)


def pair_data(records,role,b,token=None):
    groups=sorted([(m,a) for m,a in records if m['identity']['role']==role and m['identity']['position']==b and (token is None or m['identity'].get('token')==token)],key=lambda p:p[0]['identity']['block'])
    if [m['identity']['block'] for m,a in groups]!=[0,1]:raise ValueError('Two actual independent blocks required')
    return [a['values'] for m,a in groups]


def common(root,perms,phase='prospective'):
    out=root/(phase+'_review')
    if out.exists():raise FileExistsError(out)
    pending=out.with_suffix('.pending');pending.mkdir();hashes=archive(pending);rows=[];profiles=[];weighted=[]
    planned=load(root/'eligibility.json')['initial' if phase=='prospective' else 'expansion'];family=10 if phase=='prospective' else 20
    for row in planned:
        w=row['window'];directory=root/phase/w['window_id']
        if not (directory/'complete.json').exists():continue
        marker,records=complete_snapshot(directory);design=load(directory/'design.json');b=0;g=design['greedy'];a=design['alternative']
        c=records[0][1]['context'];gv=records[0][1]['greedy_values'];iqr=float(np.subtract(*np.percentile(c,[75,25])));phi=context_phi(c)
        lag={'monash_london_smart_meters':48,'monash_weather':1}.get(w['dataset_id'],24);fit=context_impulse(c,lag)
        gg=pair_data(records,'conditional',b,g);aa=pair_data(records,'conditional',b,a);nn=pair_data(records,'null',b,g);rr=pair_data(records,'residual',b)
        jump=float(aa[0][0,b]-gg[0][0,b]);coords=temporal_supports(b)['fixed22'];result=dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],q50=row['q50'],token=a,J_iqr=jump/iqr,phi=phi,arp_radius=fit['spectral_radius'])
        alt=np.concatenate(aa);ref=np.concatenate(gg);null=np.concatenate(nn)
        for law in LAWS:
            z=transform(alt,b,coords,gv[b],iqr,phi,fit['impulse'],law,center=c[-1]);base=transform(ref,b,coords,gv[b],iqr,phi,fit['impulse'],law,center=c[-1])
            stats=permutation_statistics(z,base,perms,np.random.default_rng(seed_for(f'common:{w["window_id"]}:{law}',2026120401)))
            result.update({f'{law}_{k}':stats[k] for k in ('p_ed','p_w1')});result.update({f'{law}_{k}':v for k,v in distances(z,base).items()})
        nullstats=permutation_statistics(null[:,coords]/iqr,ref[:,coords]/iqr,perms,np.random.default_rng(seed_for(f'common_null:{w["window_id"]}',2026120401)))
        result['null_p_ed']=nullstats['p_ed'];result['null_p_w1']=nullstats['p_w1'];result['p_iut3']=max(result[f'{law}_p_ed'] for law in LAWS[:3]);result['p_iut4']=max(result[f'{law}_p_ed'] for law in LAWS)
        result['w1_iut3']=max(result[f'{law}_p_w1'] for law in LAWS[:3]);rows.append(result)
        for block in (0,1):
            for h in range(1,32):profiles.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],block=block,lag=h,J_iqr=jump/iqr,
                delta_mean=float((aa[block][:,h].mean()-gg[block][:,h].mean())/iqr),null_delta=float((nn[block][:,h].mean()-gg[block][:,h].mean())/iqr),
                sd_g=float(gg[block][:,h].std(ddof=1)/iqr),sd_a=float(aa[block][:,h].std(ddof=1)/iqr)))
        wts=np.array([load(directory/'forks.json')[0]['probabilities'][str(t)] for t in (g,a)]+[sum(load(directory/'forks.json')[0]['probabilities'][str(t)] for t in design['residual'])])
        for law in LAWS:
            z=[[transform(v,b,coords,gv[b],iqr,phi,fit['impulse'],law,center=c[-1]) for v in group] for group in (gg,aa,rr)]
            d=energy_cross([v[0] for v in z],[v[1] for v in z],wts);test=conditional_label_test([v[0] for v in z],[v[1] for v in z],wts,perms,np.random.default_rng(seed_for(f'common_weighted:{w["window_id"]}',2026120401)))
            weighted.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],law=law,p=test['p'],**{k:v for k,v in d.items() if k!='matrix'}))
        print('REVIEW',phase,w['dataset_id'],w['series_id'],'p_iut3',result['p_iut3'],flush=True)
    df=pd.DataFrame(rows)
    if len(df):
        for source,target in [('p_iut3','p_holm3'),('p_iut4','p_holm4'),('w1_iut3','w1_holm3')]:df[target]=holm(np.r_[df[source].to_numpy(),np.ones(family-len(df))])[:len(df)]
        pos=df[df.p_holm3<=.05];expand=len(pos)>=3 and pos.dataset_id.nunique()>=2
    else:pos=df;expand=False
    csv(pending/'tests.csv',df);csv(pending/'profiles.csv',profiles);csv(pending/'weighted.csv',weighted)
    save(pending/'summary.json',dict(status='complete',completed=len(df),planned_family=family,missing_slots_p1=family-len(df),ED3_rejections=len(pos),ED4_rejections=int((df.p_holm4<=.05).sum()) if len(df) else 0,
        positive_datasets=sorted(pos.dataset_id.unique()) if len(df) else [],expand=bool(expand),permutations=perms,source_hashes=hashes))
    finalize(pending);publish_directory(pending,out)
    if phase=='prospective':save(root/'common_gate.json',dict(expand=bool(expand),ED3_rejections=len(pos),positive_datasets=sorted(pos.dataset_id.unique()) if len(df) else [],review_sha256=digest(out/'complete.json'),frozen_rule='>=3/10 primary ED rejections across>=2 datasets; missing p1'))


def main(args):
    root=Path(args.root).resolve()
    if args.mode=='historical':historical(root,args.permutations)
    elif args.mode in ('prospective','expansion'):common(root,args.permutations,args.mode)
    else:raise ValueError('Unimplemented mode')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--mode',choices=['historical','prospective','expansion'],required=True);p.add_argument('--permutations',type=int,default=19999)
    main(p.parse_args())
