"""Probability-weighted numerical trajectory-law information, no model imports.

Energy/DISCO and kernel mean identities are established statistical tools.
Independent model-draw blocks remove the plug-in between-law bias; negative
finite estimates are retained. Labels and coordinates have different roles.
"""
from __future__ import annotations
import numpy as np

LAWS=('unchanged','persistent','ar1','arp')


def weights(w,k):
    w=np.asarray(w,float)
    if w.shape!=(k,) or not np.isfinite(w).all() or np.any(w<=0) or not np.isclose(w.sum(),1,atol=1e-8):raise ValueError('Exhaustive positive probability weights required')
    return w/w.sum()


def rms(a,b):
    a,b=np.asarray(a,float),np.asarray(b,float)
    if a.ndim!=2 or b.ndim!=2 or a.shape[1]!=b.shape[1] or not a.shape[1] or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('Finite matched-coordinate paths required')
    return np.linalg.norm(a[:,None,:]-b[None,:,:],axis=-1)/np.sqrt(a.shape[1])


def energy_cross(groups0,groups1,w):
    if len(groups0)!=len(groups1):raise ValueError('Both independent blocks required')
    w=weights(w,len(groups0))
    m=np.asarray([[rms(a,b).mean() for b in groups1] for a in groups0])
    total=float(w@m@w);within=float(w@np.diag(m))
    mu0=np.asarray([np.mean(a,axis=0) for a in groups0]);mu1=np.asarray([np.mean(a,axis=0) for a in groups1])
    mean_between=float(np.mean(np.sum(w[:,None]*mu0*mu1,axis=0)-(w@mu0)*(w@mu1)))
    return dict(between_energy=total-within,total_energy=total,within_energy=within,between_mean_squared=mean_between,matrix=m)


def witness_scores(groups0,groups1,w):
    """Fixed block0 witnesses for a conditional whole-path block1 label test."""
    w=weights(w,len(groups0));pooled=np.concatenate(groups1)
    d=np.asarray([rms(a,pooled).mean(0) for a in groups0])
    n=np.asarray([len(a) for a in groups1]);labels=np.repeat(np.arange(len(w)),n)
    scores=(w[:,None]/n[:,None])*((w@d)[None,:]-d)
    return scores,labels


def label_statistics(scores,labels,orders):
    scores=np.asarray(scores,float);labels=np.asarray(labels,int);orders=np.asarray(orders,int)
    return scores[labels[None,:],orders].sum(1)


def conditional_label_test(groups0,groups1,w,permutations,rng,chunk=256):
    scores,labels=witness_scores(groups0,groups1,w)
    observed=float(scores[labels,np.arange(len(labels))].sum());exceed=0
    tolerance=1e-12*max(1.,abs(observed))
    for start in range(0,permutations,chunk):
        order=np.argsort(rng.random((min(chunk,permutations-start),len(labels))),axis=1)
        values=label_statistics(scores,labels,order);exceed+=int(np.sum(values>=observed-tolerance))
    return dict(statistic=observed,p=(exceed+1)/(permutations+1),permutations=permutations,block1_counts=[len(a) for a in groups1],conditioning='block0 fixed; permute whole block1 paths among fixed-count labels')


def context_impulse(context,seasonal_lag,horizon=32,ridge=.001):
    x=np.asarray(context,float);p=min(48,max(2,int(seasonal_lag)))
    if x.ndim!=1 or len(x)<=2*p or not np.isfinite(x).all() or x.std()<=1e-12:raise ValueError('Nonconstant finite context required')
    z=(x-x.mean())/x.std();design=np.column_stack([z[p-l:len(z)-l] for l in range(1,p+1)]);target=z[p:]
    design-=design.mean(0);target=target-target.mean()
    beta=np.linalg.solve(design.T@design+len(target)*ridge*np.eye(p),design.T@target)
    impulse=np.zeros(horizon);impulse[0]=1.
    for lag in range(1,horizon):impulse[lag]=sum(beta[j-1]*impulse[lag-j] for j in range(1,min(p,lag)+1))
    companion=np.zeros((p,p));companion[0]=beta;companion[1:,:-1]=np.eye(p-1)
    radius=float(np.max(np.abs(np.linalg.eigvals(companion))))
    return dict(p=p,ridge=ridge,beta=beta,impulse=impulse,spectral_radius=radius,unstable=radius>=1,context_only=True)


def transform(paths,b,coords,reference_forced,iqr,phi,impulse,law,center=0.):
    paths=np.asarray(paths,float);coords=np.asarray(coords,int)
    if law not in LAWS or np.any(coords<=b) or not np.isfinite(iqr) or iqr<=1e-12:raise ValueError('Strict post-fork positive-IQR numerical law required')
    lag=coords-b;jump=paths[:,b]-reference_forced
    multiplier=np.zeros(len(coords)) if law=='unchanged' else np.ones(len(coords)) if law=='persistent' else phi**lag if law=='ar1' else np.asarray(impulse)[lag]
    return (paths[:,coords]-jump[:,None]*multiplier[None,:]-center)/iqr


def anchored_kernel(a,b):
    """Fixed zero-anchor distance kernel; paths already centered by context."""
    a,b=np.asarray(a,float),np.asarray(b,float)
    norm_a=np.linalg.norm(a,axis=1)/np.sqrt(a.shape[1]);norm_b=np.linalg.norm(b,axis=1)/np.sqrt(b.shape[1])
    return .5*(norm_a[:,None]+norm_b[None,:]-rms(a,b))


def natural_ht_energy(paths0,labels0,paths1,labels1,w):
    """Unbiased same-estimand HT kernel estimator, including random mass terms.

    Missing strata are zeros, never conditional ratios or dropped repetitions.
    Anchor terms cannot be canceled when empirical HT masses are random.
    """
    w=weights(w,len(w));l0=np.asarray(labels0,int);l1=np.asarray(labels1,int)
    if len(l0)!=len(paths0) or len(l1)!=len(paths1) or np.any(l0<0) or np.any(l1<0) or np.any(l0>=len(w)) or np.any(l1>=len(w)):raise ValueError('Exhaustive coarse labels required')
    kernel=anchored_kernel(paths0,paths1);same=l0[:,None]==l1[None,:]
    coefficient=np.where(same,1/w[l0[:,None]],0.)-1.
    return float(2*np.mean(kernel*coefficient))


def fitted_response_kernel(training_jumps,training_responses):
    j=np.asarray(training_jumps,float);r=np.asarray(training_responses,float)
    if r.ndim!=2 or len(j)!=len(r) or len(j)<1 or j@j<=1e-14:raise ValueError('Nonzero training jumps required')
    return j@r/(j@j)
