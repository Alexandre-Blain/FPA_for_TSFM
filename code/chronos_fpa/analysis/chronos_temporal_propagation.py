"""Versioned numerical propagation measurements on saved conditional paths.

No model imports. N20 is enforced for primary distances. All supports exclude
the forced coordinate. Statistical relabeling/bootstrap moves whole paths.
"""
from __future__ import annotations

import hashlib
import numpy as np
from chronos_distances import empirical_w1_by_horizon
from chronos_offline_precision import distances, bootstrap_distances, holm
from chronos_propagation_baselines import predicted_paths

MODELS=('greedy','persistent','ar1')
PROFILE_NAMES=('delta_mean','w1_greedy','w1_persistent','w1_ar1','null_w1',
               'reference_sd','alternative_sd','null_delta_mean')


def seed_for(label,root=20261203031):
    return int.from_bytes(hashlib.sha256(f'{root}:{label}'.encode()).digest()[:8],'big')


def temporal_supports(branch,horizon=32):
    if not isinstance(branch,(int,np.integer)) or not 0<=branch or branch+22>=horizon:
        raise ValueError('Complete 22-step strict post-fork support required')
    final=np.arange(horizon-8,horizon)
    if np.any(final<=branch):raise ValueError('Final eight must be strictly post-fork')
    return dict(fixed22=np.arange(branch+1,branch+23),full=np.arange(branch+1,horizon),
                early8=np.arange(branch+1,branch+9),late8=np.arange(branch+15,branch+23),final8=final)


def context_phi(context):
    x=np.asarray(context,float)
    if x.ndim!=1 or len(x)<3 or not np.isfinite(x).all() or min(x[:-1].std(),x[1:].std())<=0:
        raise ValueError('Finite nonconstant context required for lag1 Pearson correlation')
    phi=float(np.corrcoef(x[:-1],x[1:])[0,1])
    if not np.isfinite(phi) or abs(phi)>1:raise ValueError('Invalid context correlation')
    return phi


def checked_groups(reference,alternative,null,branch,count=20):
    r,a,n=map(lambda x:np.asarray(x,float),(reference,alternative,null))
    if r.shape!=a.shape or r.shape!=n.shape or r.ndim!=2 or len(r)!=count or not np.isfinite(np.r_[r,a,n]).all():
        raise ValueError('Matched complete finite N20 arrays required')
    temporal_supports(branch,r.shape[1])
    for x in (r,a,n):
        if not np.equal(x[:,branch],x[0,branch]).all():raise ValueError('Forced value must be constant')
        np.testing.assert_array_equal(x[:,:branch],np.tile(r[0,:branch],(len(r),1)))
    if r[0,branch]!=n[0,branch]:raise ValueError('Null must force the reference token value')
    return r,a,n,float(a[0,branch]-r[0,branch])


def prediction(reference,branch,jump,phi,coordinates,model):
    if model=='greedy':return np.asarray(reference,float)[:,coordinates]
    return predicted_paths(reference,branch,jump,phi,coordinates,model)


def compare_block(reference,alternative,null,branch,phi,scale):
    r,a,n,jump=checked_groups(reference,alternative,null,branch)
    if not np.isfinite(scale) or scale<=1e-12:raise ValueError('Positive context scale required')
    supports=temporal_supports(branch,r.shape[1]);full=supports['full']
    profile=np.zeros((len(full),len(PROFILE_NAMES)))
    profile[:,0]=(a[:,full].mean(0)-r[:,full].mean(0))/scale
    profile[:,4]=empirical_w1_by_horizon(r[:,full],n[:,full])/scale
    profile[:,5]=r[:,full].std(0,ddof=1)/scale;profile[:,6]=a[:,full].std(0,ddof=1)/scale
    profile[:,7]=(n[:,full].mean(0)-r[:,full].mean(0))/scale
    metrics={}
    for j,model in enumerate(MODELS):
        predicted=prediction(r,branch,jump,phi,full,model)
        profile[:,j+1]=empirical_w1_by_horizon(a[:,full],predicted)/scale
    for name,coords in supports.items():
        null_d=distances(r[:,coords],n[:,coords])
        metrics.update({f'{name}_null_{k}':null_d[k]/scale for k in ('w1','ed')})
        for model in MODELS:
            d=distances(a[:,coords],prediction(r,branch,jump,phi,coords,model))
            metrics.update({f'{name}_{model}_{k}':d[k]/scale for k in ('w1','ed')})
        metrics[f'{name}_delta_mean']=(a[:,coords].mean()-r[:,coords].mean())/scale
    coords=supports['fixed22'];ac=a[:,coords]-a[:,coords].mean(0);rc=r[:,coords]-r[:,coords].mean(0);nc=n[:,coords]-n[:,coords].mean(0)
    centered=distances(ac,rc);centered_null=distances(rc,nc)
    metrics.update({f'fixed22_centered_{k}':centered[k]/scale for k in ('w1','ed')})
    metrics.update({f'fixed22_centered_null_{k}':centered_null[k]/scale for k in ('w1','ed')})
    metrics['fixed22_variance_difference']=float((a[:,coords].var(0,ddof=1)-r[:,coords].var(0,ddof=1)).mean()/scale**2)
    metrics['fixed22_null_variance_difference']=float((n[:,coords].var(0,ddof=1)-r[:,coords].var(0,ddof=1)).mean()/scale**2)
    return metrics,profile


def selected_candidate(rows):
    """Block0 only; a candidate must depart from all three simple laws."""
    first=[r for r in rows if r['block']==0]
    if not first:return None
    return min(first,key=lambda r:(-min(r[f'fixed22_{m}_ed'] for m in MODELS),r['b'],r['token']))


def permutation_statistics(a,b,permutations,rng,chunk=512,reversal_signs=None,return_values=False):
    """Cached CDF/RMS geometry: exact W1 and ED-V for whole-path relabelings.

    Marginal W1 integrates |CDF_A-CDF_B| over the sorted pooled coordinates.
    ED-V = -u' D u with signed empirical weights u. Timesteps stay together.
    Reversal directions are specified on an independent discovery block.
    """
    a,b=map(lambda x:np.asarray(x,float),(a,b))
    if a.ndim!=2 or a.shape!=b.shape or len(a)<2 or not a.shape[1] or not np.isfinite(np.r_[a,b]).all() or permutations<1:
        raise ValueError('Equal finite whole-path groups and positive permutations required')
    n=len(a);z=np.concatenate((a,b));length=z.shape[1]
    ordering=np.argsort(z,axis=0).T
    gaps=np.diff(np.sort(z,axis=0),axis=0).T
    dd=np.linalg.norm(z[:,None,:]-z[None,:,:],axis=-1)/np.sqrt(length)
    observed=distances(a,b);values={'w1':[],'ed':[]};means=[]
    regional=np.column_stack((z[:,:8].mean(1),z[:,14:22].mean(1))) if reversal_signs is not None else None
    if regional is not None and length!=22:raise ValueError('Reversal uses fixed22 early1..8 and late15..22')
    for start in range(0,permutations,chunk):
        count=min(chunk,permutations-start)
        order=np.argsort(rng.random((count,2*n)),axis=1)
        u=np.full((count,2*n),-1/n);u[np.arange(count)[:,None],order[:,:n]]=1/n
        values['ed'].append(-np.einsum('bi,ij,bj->b',u,dd,u,optimize=False))
        cdf=np.cumsum(u[:,ordering],axis=2)[:,:,:-1]
        values['w1'].append((np.abs(cdf)*gaps[None]).sum(2).mean(1))
        if regional is not None:means.append(u@regional)
    answer={'permutations':permutations,'group_size':n}
    for metric in ('ed','w1'):
        v=np.concatenate(values[metric]);exceed=int(np.sum(v>=observed[metric]-1e-12))
        answer.update({f'p_{metric}':(1+exceed)/(permutations+1),f'exceed_{metric}':exceed,
                       f'observed_{metric}':observed[metric],f'null95_{metric}':float(np.quantile(v,.95)),f'null99_{metric}':float(np.quantile(v,.99))})
        if return_values:answer[f'values_{metric}']=v
    if regional is not None:
        signs=np.asarray(reversal_signs,float)
        if signs.shape!=(2,) or not np.isin(signs,[-1,1]).all():raise ValueError('Two independent discovery signs required')
        observed_means=regional[:n].mean(0)-regional[n:].mean(0);v=np.concatenate(means)
        ps=(1+np.sum(signs*v>=signs*observed_means-1e-12,axis=0))/(permutations+1)
        answer.update(p_early=float(ps[0]),p_late=float(ps[1]),p_reversal=float(ps.max()),
                      mean_early=float(observed_means[0]),mean_late=float(observed_means[1]))
    return answer


def intersection_holm(p_values,planned=320):
    p=np.asarray(p_values,float)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)>planned or not np.isfinite(p).all() or (p<0).any() or (p>1).any():
        raise ValueError('Three law-test p values per selected source required')
    p_iut=p.max(1);padded=np.r_[p_iut,np.ones(planned-len(p))]
    return p_iut,holm(padded)[:len(p)]


def paired_bootstrap(reference,alternative,null,branch,phi,scale,ia,ig,inn):
    r,a,n,jump=checked_groups(reference,alternative,null,branch)
    if ia.shape!=ig.shape or ig.shape!=inn.shape or ia.ndim!=2 or ia.shape[1]!=20:
        raise ValueError('Explicit matched whole-path bootstrap indices required')
    coords=temporal_supports(branch)['fixed22'];r=r/scale;a=a/scale;n=n/scale;jump/=scale
    null_boot=bootstrap_distances(r[:,coords],n[:,coords],ig,inn)
    result={}
    for model in MODELS:
        d=bootstrap_distances(a[:,coords],prediction(r,branch,jump,phi,coords,model),ia,ig)
        for metric in ('w1','ed'):
            for name,v in [(f'{model}_{metric}',d[metric]),(f'{model}_{metric}_minus_null',d[metric]-null_boot[metric])]:
                result[name+'_low'],result[name+'_high']=np.quantile(v,[.025,.975])
    response=a[ia][:,:,coords].mean(1)-r[ig][:,:,coords].mean(1)
    ci=np.quantile(response,[.025,.975],axis=0).T
    for name,ix in [('early',slice(0,8)),('late',slice(14,22))]:
        result[name+'_low'],result[name+'_high']=np.quantile(response[:,ix].mean(1),[.025,.975])
    delta_mean=(a[:,coords]-r[:,coords]).mean(0)
    return result,ci,delta_mean
