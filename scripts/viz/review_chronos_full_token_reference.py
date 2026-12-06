"""Direct full-token resolution at five fixed contexts; exploratory extension."""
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
from chronos_consequence_information import LAWS,energy_cross,conditional_label_test,context_impulse,transform
from chronos_full_token_information import coarsen_matrix,between,bootstrap_full_coarse
from chronos_temporal_propagation import context_phi,temporal_supports,seed_for
from chronos_offline_precision import holm
from benchmark_chronos_methodological import complete_snapshot,load,save,digest,csv
from analyze_chronos_contribution import finalize
from results_io import publish_directory


def main(args):
    root=Path(args.root);out=root/'full_token_review'
    if out.exists():raise FileExistsError(out)
    temp=out.with_suffix('.pending');temp.mkdir();sources={}
    for path in [Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_consequence_information.py',ROOT/'code/chronos_fpa/analysis/chronos_full_token_information.py']:
        name=path.relative_to(ROOT).as_posix();dest=temp/'source_used'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,dest);sources[name]=digest(path)
    rows=[];tokens=[];profiles=[];tests=[];halves=[];intervals=[];receipts=[]
    lagmap={'monash_london_smart_meters':48,'monash_electricity_hourly':24,'monash_weather':1,'monash_pedestrian_counts':24,'monash_traffic':24}
    for spec in load(root/'precision_gate.json')['contexts']:
        w=spec['window'];directory=root/'full_token_reference'/w['window_id']
        if not (directory/'complete.json').exists():continue
        marker,records=complete_snapshot(directory);design=load(directory/'design.json');support=design['tokens'];q=np.array([design['q50'][str(t)] for t in support]);g=design['greedy'];a=design['alternative']
        groups=[]
        for token in support:
            pair=sorted([(m,v) for m,v in records if m['identity']['token']==token],key=lambda p:p[0]['identity']['block'])
            if [m['identity']['block'] for m,v in pair]!=[0,1] or any(len(v['values'])!=32 for m,v in pair):raise ValueError('Two independent full-token N32 blocks required')
            groups.append([v['values'] for m,v in pair])
        context=records[0][1]['context'];greedy=records[0][1]['greedy_values'];iqr=float(w['context_iqr']);phi=context_phi(context);fit=context_impulse(context,lagmap[w['dataset_id']]);labels=np.array([0 if t==g else 1 if t==a else 2 for t in support])
        query=root/'queries'/w['window_id'];qm=load(query/'complete.json')
        if digest(query/'query.npz')!=qm['query_sha256'] or digest(query/'forks.json')!=qm['forks_sha256']:raise ValueError('Fixed query probabilities changed')
        if load(directory/'forks.json')!=load(query/'forks.json'):raise ValueError('Full-token descriptor replay changed')
        with np.load(query/'query.npz') as data:psel=data['p_sel'][0].copy()
        for token,weight,pair in zip(support,q,groups):
            jump=float(pair[0][0,0]-greedy[0]);tokens.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],token=token,q50=weight,p_sel=psel[token],J_iqr=jump/iqr,coarse_label='G' if token==g else 'A' if token==a else 'residual'))
            for block in (0,1):
                reference=groups[support.index(g)][block]
                for h in range(1,32):profiles.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],token=token,q50=weight,J_iqr=jump/iqr,block=block,lag=h,delta_mean=float((pair[block][:,h].mean()-reference[:,h].mean())/iqr)))
        result=dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],token_support=len(support),paths=marker['paths'])
        for support_name,coords in temporal_supports(0).items():
            for law in LAWS if support_name=='fixed22' else ('unchanged',):
                z=[[transform(v,0,coords,greedy[0],iqr,phi,fit['impulse'],law,context[-1]) for v in group] for group in groups]
                left=[v[0] for v in z];right=[v[1] for v in z];energy=energy_cross(left,right,q);coarse,wc=coarsen_matrix(energy['matrix'],q,labels);cb=between(coarse,wc)
                row=dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],support=support_name,law=law,full_B=energy['between_energy'],coarse_B=cb,gap=energy['between_energy']-cb,total_energy=energy['total_energy'],mean_between_squared=energy['between_mean_squared'],
                    coarse_retention=cb/energy['between_energy'] if abs(energy['between_energy'])>1e-12 else None)
                if support_name=='fixed22':
                    test=conditional_label_test(left,right,q,args.permutations,np.random.default_rng(seed_for(f'full_reference:{w["window_id"]}:{law}',2026120401)));row['p']=test['p'];result[law+'_p']=test['p']
                    if law=='unchanged':
                        rr=np.flatnonzero(labels==2);qr=q[rr]/q[rr].sum();gaptest=conditional_label_test([left[i] for i in rr],[right[i] for i in rr],qr,args.permutations,np.random.default_rng(seed_for(f'residual_reference:{w["window_id"]}',2026120401)))
                        result['residual_raw_p']=gaptest['p']
                        draws=bootstrap_full_coarse(left,right,q,labels,499,np.random.default_rng(seed_for(f'full_bootstrap:{w["window_id"]}',2026120401)));lo,hi=np.quantile(draws,[.025,.975],axis=0)
                        for k,name in enumerate(('full_B','coarse_B','gap')):intervals.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],quantity=name,estimate=row[name],CI95_low=lo[k],CI95_high=hi[k],bootstrap_repeats=499,scope='descriptive finite-MC whole-path bootstrap separately within actual token/block; not new independent model draws; degenerate-boundary coverage not established'))
                        for half in (0,1):
                            sl=slice(half*16,(half+1)*16);d=energy_cross([v[sl] for v in left],[v[sl] for v in right],q);cm,cw=coarsen_matrix(d['matrix'],q,labels)
                            halves.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],half=half,N_per_token_block=16,full_B=d['between_energy'],coarse_B=between(cm,cw),gap=d['between_energy']-between(cm,cw),scope='two disjoint original-path halves; two actual independent model-draw subsets, no bootstrap replication claim'))
                rows.append(row)
        result['p_iut4']=max(result[law+'_p'] for law in LAWS);tests.append(result);receipts.append(dict(window_id=w['window_id'],snapshot_id=marker['snapshot_id'],ensembles=marker['ensembles'],paths=marker['paths'],complete_sha256=digest(directory/'complete.json')))
        print('FULL REFERENCE REVIEW',w['dataset_id'],w['series_id'],'p_iut4',result['p_iut4'],flush=True)
    df=pd.DataFrame(tests)
    if len(df):
        df['p_holm4']=holm(np.r_[df.p_iut4.to_numpy(),np.ones(5-len(df))])[:len(df)];df['residual_holm']=holm(np.r_[df.residual_raw_p.to_numpy(),np.ones(5-len(df))])[:len(df)]
    csv(temp/'measurements.csv',rows);csv(temp/'tests.csv',df);csv(temp/'tokens.csv',tokens);csv(temp/'profiles.csv',profiles);csv(temp/'disjoint_halves.csv',halves);csv(temp/'conditional_MC_intervals.csv',intervals);save(temp/'raw_receipts.json',receipts)
    save(temp/'summary.json',dict(status='complete',contexts=len(df),planned_family=5,missing_p1=5-len(df),paths=sum(r['paths'] for r in receipts),full_four_law_rejections=int((df.p_holm4<=.05).sum()) if len(df) else 0,
        residual_raw_rejections=int((df.residual_holm<=.05).sum()) if len(df) else 0,permutations=args.permutations,source_hashes=sources,addendum_sha256=digest(root/'full_token_reference_addendum.json'),
        classification='Adaptive five-fixed-context full-token measurement, fresh draws but not a new source cohort. No repeated-draw efficiency comparison for full-token estimand; coarse eight-repetition utility remains separate.'))
    finalize(temp);publish_directory(temp,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--permutations',type=int,default=19999);main(p.parse_args())
