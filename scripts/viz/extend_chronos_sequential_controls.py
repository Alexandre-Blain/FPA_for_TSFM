"""Finite optional controls: allocation, Rao-Blackwell, coarsening and MST."""
from __future__ import annotations
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from scientific_batch_store import ScientificBatchStore,atomic_json,seed_for,sha256
from chronos_sequential_validation import finite_laws,cross_product,summarize,FiniteLaw
from chronos_numerical_partitions import partition
from chronos_whitebox_topology import mst_lengths
from chronos_sga_audit import audit_metrics


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def mst_mean(distances):
    """Prim for an arbitrary finite complete cloud; no homology size limit."""
    d=np.asarray(distances,float)
    if d.ndim!=2 or len(d)<2 or d.shape!=(len(d),len(d)) or not np.isfinite(d).all() or np.any(d<0) or not np.allclose(d,d.T):
        raise ValueError('Finite symmetric nonnegative distance matrix required')
    chosen=np.zeros(len(d),bool);chosen[0]=True;best=d[0].copy();total=0.
    for _ in range(len(d)-1):
        index=int(np.argmin(np.where(chosen,np.inf,best)));total+=best[index]
        chosen[index]=True;best=np.minimum(best,d[index])
    return float(total/(len(d)-1))


def integer_allocation(score,total,minimum=2):
    score=np.asarray(score,float);k=len(score)
    allocation=np.full(k,minimum,int)
    remaining=total-int(allocation.sum())
    if remaining<0:raise ValueError('Insufficient frozen budget')
    proportions=score/score.sum() if score.sum()>0 else np.ones(k)/k
    continuous=remaining*proportions;allocation+=np.floor(continuous).astype(int)
    for i in np.argsort(-(continuous-np.floor(continuous)),kind='stable')[:total-allocation.sum()]:allocation[i]+=1
    return allocation


def optional_controls(root,config,store):
    rows=[];reps=config['repeats'];master=config['master_seed']
    for method in ['natural_rare','importance_rare','selfnormalized_rare','uniform','proportional','oracle','pilot_fresh']:
        key='B_extra_'+method;result=store.read(key)
        if result is None:
            values=[];analytic=[];cost=[];start=time.perf_counter()
            for rep in range(reps):
                rng=np.random.default_rng(seed_for(master,'B_extra',method,rep))
                if method.endswith('rare'):
                    proposal=.01 if method=='natural_rare' else .2;n=128
                    z=rng.random(n)<proposal
                    weight=np.where(z,.01/proposal,.99/(1-proposal))
                    estimate=float(np.mean(weight*z))
                    if method=='selfnormalized_rare':estimate=float(np.sum(weight*z)/weight.sum())
                    truth=.01;cost.append(n)
                    analytic.append(.01**2*(1/proposal-1)/n if method!='selfnormalized_rare' else None)
                else:
                    q=np.array([.01,.09,.3,.6]);mu=np.array([8.,1.,0.,-1.]);sigma=np.array([4.,2.,1.,.5])
                    truth=float(q@mu);budget=128
                    if method=='uniform':counts=np.repeat(32,4)
                    elif method=='proportional':counts=integer_allocation(q,budget)
                    elif method=='oracle':counts=integer_allocation(q*sigma,budget)
                    else:
                        pilot_rng=np.random.default_rng(seed_for(master,'independent_allocation_pilot',rep))
                        pilot=pilot_rng.normal(mu[:,None],sigma[:,None],(4,8))
                        counts=integer_allocation(q*pilot.std(1,ddof=1),budget-pilot.size)
                    estimate=float(sum(q[g]*rng.normal(mu[g],sigma[g],counts[g]).mean() for g in range(4)))
                    analytic.append(float(np.sum(q*q*sigma*sigma/counts)));cost.append(budget)
                values.append(estimate)
            result=dict(method=method,**summarize(values,truth),analytic_variance=float(np.mean(analytic)) if analytic[0] is not None else None,
                        samples_per_estimate=int(cost[0]),seconds=time.perf_counter()-start,
                        target='rare probability' if method.endswith('rare') else 'stratified marginal mean',
                        status='biased comparator' if method=='selfnormalized_rare' else 'fixed-budget fresh estimation')
            store.publish(key,result)
        rows.append(result)
    for law in [l for l in finite_laws() if l.name in ['spread','rare','event']]:
        key='B_RB_'+law.name;result=store.read(key)
        if result is None:
            q=law.probability;lab=law.labels(1);mu=np.array([q[ix]@law.outcome[ix]/mass for _,ix,mass in law.groups(1)])
            values=[];raw=[];truth=float(law.profile()[0]-law.profile()[1])
            for rep in range(reps):
                rng=np.random.default_rng(seed_for(master,'B_RB',law.name,rep))
                ext=law.draw(0,0,rng.random((32,2)));delta=mu[lab[ext[:,0]]]-mu[lab[ext[:,1]]]
                values.append(float(np.mean(delta**2/2)))
                raw.append(float(cross_product(law,0,1,32,1,rng).mean()))
            result=dict(method='exact_conditional_RB',law=law.name,**summarize(values,truth),
                        raw_variance=float(np.var(raw,ddof=1)),enumerated_conditional_leaves=8,
                        scope='known-law exact branch means; enumeration cost charged separately, no model speed claim')
            store.publish(key,result)
        rows.append(result)
    pd.DataFrame(rows).to_csv(root/'B_optional_controls.csv',index=False,lineterminator='\n')
    # Exact numerical coarsening on a fixed support. Nested intervals are built
    # explicitly; independently optimal DP partitions are not called nested.
    x=np.linspace(-2,2,16);q=np.exp(-x*x);q/=q.sum();m=np.sin(x)
    full=float(q@(m-q@m)**2);coarse=[]
    for k in [1,2,4,8,16]:
        for policy in ['numeric_dp','numeric_quantile','mass_balance','nested_index']:
            labels=np.arange(16)//(16//k) if policy=='nested_index' else partition(policy,np.arange(16),q,x,k)
            between=0.;bound=0.;reconstructed=np.zeros(16)
            for g in np.unique(labels):
                ix=labels==g;mass=q[ix].sum();mean=q[ix]@m[ix]/mass
                between+=mass*(mean-q@m)**2;bound+=float(q[ix]@(x[ix]-q[ix]@x[ix]/mass)**2)
                reconstructed[ix]=mass*(q[ix]/mass)
            if full-between>bound+1e-12:raise ValueError('Lipschitz coarsening bound failed')
            if not np.allclose(reconstructed,q,atol=1e-14):raise ValueError('Exact group-mixture law changed')
            coarse.append(dict(K=k,policy=policy,B_full=full,B_group=between,loss=full-between,L1_upper_bound=bound,
                               nested=policy=='nested_index',marginal_max_error=float(np.max(abs(reconstructed-q)))))
    pd.DataFrame(coarse).to_csv(root/'B_exact_coarsening.csv',index=False,lineterminator='\n')
    # Known independent innovations: actual narrow/late peaks, unlike a late
    # outcome whose early prefixes can be informative in a dependent tree.
    base=finite_laws()[0];profiles=[]
    for name,w in [('localized',[0,0,1,0]),('late',[0,0,0,1]),('spread',[1,1,1,1]),('delayed',[1,0,0,1])]:
        weight=np.asarray(w,float);law=FiniteLaw(name,base.bits,np.repeat(1/16,16),base.paths,base.bits@weight)
        profile=law.profile();d=-np.diff(profile);expected=weight**2/4
        np.testing.assert_allclose(d,expected,atol=1e-14)
        for t in range(4):profiles.append(dict(law=name,t=t,D=d[t],analytic_D=expected[t]))
    pd.DataFrame(profiles).to_csv(root/'B_known_temporal_profiles.csv',index=False,lineterminator='\n')


def graph_controls(root,pair):
    graphs=pd.read_csv(root/'D_order_threshold_graphs.csv');cohort=pd.read_csv(root/'D_aurc_contributions.csv')
    rows=[];stability=[]
    for dataset,g in graphs.groupby('dataset'):
        selected=sorted(g.id.unique());loss=cohort[cohort.dataset.eq(dataset)].set_index('id').loc[selected].loss.to_numpy()
        frame=g.pivot(index=['multiplier','permutation'],columns='id',values='score')[selected]
        reference=frame.loc[(1.,0)].to_numpy();base_rank=pd.Series(reference).rank().to_numpy()
        for (threshold,permutation),values in frame.iterrows():
            score=values.to_numpy();rank=pd.Series(score).rank().to_numpy();count=max(1,int(np.ceil(.25*len(score))))
            a=set(np.argsort(reference)[:count]);b=set(np.argsort(score)[:count])
            stability.append(dict(dataset=dataset,multiplier=threshold,permutation=permutation,
                                  rank_spearman=float(np.corrcoef(base_rank,rank)[0,1]),
                                  accept25_jaccard=len(a&b)/len(a|b),**audit_metrics(score,loss)))
        job='traffic_seed455556' if dataset=='traffic' else 'fred_md_seed455555'
        native=pair/job/'work/output/main'/dataset/'amazon/chronos-t5-mini'
        captures={r['id']:r for r in (json.loads(l) for l in (native/'responses_data.jsonl').open()) if r['id'] in selected}
        meta={r['id']:r for r in (json.loads(l) for l in (native/'series_metadata.jsonl').open()) if r['id'] in selected}
        for sid in selected:
            paths=np.array([r['predicted series'] for r in captures[sid]['responses']])/max(float(meta[sid]['seasonal_error']),1e-4)
            distances=np.linalg.norm(paths[:,None]-paths[None,:],axis=-1)/np.sqrt(paths.shape[1])
            mst=mst_mean(distances);order=np.arange(len(paths))[::-1]
            np.testing.assert_allclose(mst_mean(distances[np.ix_(order,order)]),mst,atol=1e-12)
            rows.append(dict(dataset=dataset,id=sid,mst_mean=mst,sd=float(paths.std(0,ddof=1).mean())))
    pd.DataFrame(stability).to_csv(root/'D_panel_rank_stability.csv',index=False,lineterminator='\n')
    pd.DataFrame(rows).to_csv(root/'D_mst_passive.csv',index=False,lineterminator='\n')


def main(args):
    root=args.root.resolve();config=load(root/'protocol.json')['config'];store=ScientificBatchStore(root)
    if (root/'optional_complete.json').exists():raise FileExistsError('Optional controls already finalized; use a new root')
    protocol=dict(seed=config['master_seed'],repeats=config['repeats'],new_sampling='synthetic only',
                  optional_methods=['rare IS','independent-pilot mean allocation','exact RB','nested coarsening','known temporal peaks','MST'],
                  interpretation='different targets separated; development-only SGA panel',source_sha256=sha256(Path(__file__)))
    if (root/'optional_protocol.json').exists():
        if load(root/'optional_protocol.json')!=protocol:raise ValueError('Optional protocol changed')
    else:atomic_json(root/'optional_protocol.json',protocol)
    optional_controls(root,config,store);graph_controls(root,args.pair)
    atomic_json(root/'optional_complete.json',dict(status='complete',source_sha256=sha256(Path(__file__)),new_model_draws=0))
    print('OPTIONAL_CONTROLS_COMPLETE',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--pair',type=Path,default=ROOT/'result/sga_native_pair_20261209T111028Z');main(p.parse_args())
