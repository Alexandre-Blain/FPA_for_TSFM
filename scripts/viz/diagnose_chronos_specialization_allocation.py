"""Bounded full-estimator variance oracle on finite held-out saved path pools.

No new model draws; finite-pool resampling never establishes deployment utility.
Moments from original block0 select allocations; block1 evaluates them. Both
use the first16 paths/token to bound kernel storage. Eight R contexts selected
by original balanced order, never by an outcome. No allocation model campaign.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from chronos_replication import kernel,integer_allocation,allocation_weights
from analyze_chronos_specialization import references,read_reference,save,csv,finalize
from results_io import publish_directory


def moments(pool,q):
    k,n,d=pool.shape;K=kernel(pool.reshape(-1,d),pool.reshape(-1,d));means=K.reshape(k*n,k,n).mean(-1);mixture=means@q
    s=np.empty(k);traces=np.empty((k,k))
    for i in range(k):
        # q_i already appears in v_i; do not multiply q again at allocation.
        s[i]=q[i]**2*np.var((means[:,i]-mixture)[i*n:(i+1)*n],ddof=0)
        for j in range(i,k):
            block=K[i*n:(i+1)*n,j*n:(j+1)*n];centered=block-block.mean(0)[None,:]-block.mean(1)[:,None]+block.mean()
            traces[i,j]=traces[j,i]=np.mean(centered**2)
    A=np.diag(q)-np.outer(q,q);D=A*A*traces
    return s,D,K


def variance(s,D,n):
    inv=1/np.asarray(n,float);return float(4*(2*s@inv+inv@D@inv))


def oracle_counts(s,D,total,minimum=2,uniform_floor=.25):
    k=len(s);extra=total-minimum*k
    if extra<0:raise ValueError('Insufficient allocation coverage')
    n=integer_allocation(minimum*k+int(extra*uniform_floor),np.ones(k)/k,minimum)
    while n.sum()<total:
        scores=[]
        for i in range(k):
            candidate=n.copy();candidate[i]+=1;scores.append(variance(s,D,candidate))
        n[int(np.argmin(scores))]+=1
    return n


def finite_pool_repetitions(K,q,n,repeats,rng,pool_count):
    k=len(q);f0=np.array([rng.multinomial(int(ni),np.full(pool_count,1/pool_count),size=repeats)/ni for ni in n]).transpose(1,0,2)
    f1=np.array([rng.multinomial(int(ni),np.full(pool_count,1/pool_count),size=repeats)/ni for ni in n]).transpose(1,0,2)
    a=(f0*q[None,:,None]).reshape(repeats,-1);b=(f1*q[None,:,None]).reshape(repeats,-1)
    total=np.sum((a@K)*b,axis=1);within=np.zeros(repeats)
    for i in range(k):
        within+=q[i]*np.sum((f0[:,i,:]@K[i*pool_count:(i+1)*pool_count,i*pool_count:(i+1)*pool_count])*f1[:,i,:],axis=1)
    return 2*(within-total)


def main(args):
    out=Path(args.output).resolve()
    if out.exists():raise FileExistsError(out)
    pending=Path(str(out)+'.pending');pending.mkdir(parents=True,exist_ok=False);rows=[];allocations=[];validation=[]
    for rank,(run,w) in enumerate(references('R')):
        if rank>=8:break
        t,q,v,p,paths,context,receipt=read_reference('R',run,w)
        z=(paths[:,:,:16,1:23].astype(float)-float(context[-1]))/w['context_iqr'];s,D,K0=moments(z[0],q);se,De,K1=moments(z[1],q);k=len(q);total=4*k
        pilot=z[0,:,:2,:].reshape(-1,22);labels=np.repeat(np.arange(k),2)
        designs={'uniform':integer_allocation(total,np.ones(k)/k),
            'q_proportional':integer_allocation(total,q),
            'existing_influence2':integer_allocation(total,allocation_weights(pilot,labels,q)),
            'full_variance_oracle':oracle_counts(s,D,total)}
        for mi,(name,n) in enumerate(designs.items()):
            draws=finite_pool_repetitions(K1,q,n,256,np.random.default_rng(2026120614+rank*10+mi),16)
            inv=1/n;linear=float(8*se@inv);quadratic=float(4*inv@De@inv)
            rows.append(dict(dataset_id=w['dataset_id'],series_id=w['series_id'],window_id=w['window_id'],method=name,paths_per_block=int(n.sum()),minimum_count=int(n.min()),maximum_count=int(n.max()),
                train_variance_prediction=variance(s,D,n),heldout_finite_pool_exact_variance=variance(se,De,n),
                heldout_linear=linear,heldout_quadratic=quadratic,empirical_resampling_variance=float(np.var(draws,ddof=1)),repeats=256,
                qualification='finite-pool oracle diagnostic; no fresh model draws or end-to-end gain;training block0 and evaluation block1'))
            for token,count in zip(t,n):allocations.append(dict(window_id=w['window_id'],token=int(token),method=name,count=int(count)))
            np.savez_compressed(pending/f'{rank}_{name}_resampling.npz',B=draws)
        # Audit leave-in influence pilot sensitivity without claiming a proven bug.
        validation.append(dict(window_id=w['window_id'],q_sd_floor='Existing score q*SD(mixture-distance minus within-distance),25% uniform floor;2-path self distances have identical within mean for the pair;heuristic pilot noise, not bias of independent final B estimator',reference_complete_sha256=receipt['reference_complete_sha256']))
        print('ALLOCATION',w['dataset_id'],w['series_id'],flush=True)
    csv(pending/'allocation_oracle.csv',rows);csv(pending/'allocation_counts.csv',allocations);save(pending/'allocation_audit.json',validation)
    frame=pd.DataFrame(rows);wide=frame.pivot(index=['dataset_id','series_id'],columns='method',values='heldout_finite_pool_exact_variance')
    gain=1-np.sqrt(wide.div(wide['uniform'],axis=0));gain.to_csv(pending/'heldout_RMSE_gain_vs_uniform.csv')
    save(pending/'summary.json',dict(contexts=8,pool_paths_each_token=16,model_draws=0,formula='Var/4 = 2 sum s_i^2/n_i + sum Aij^2 tr(Ci Cj)/(ni nj)',mean_gain_vs_uniform=gain.groupby(level=0).mean().mean().to_dict(),classification='exploratory finite empirical laws; no implementation/deployment cost proof'))
    finalize(pending);publish_directory(pending,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);main(p.parse_args())
