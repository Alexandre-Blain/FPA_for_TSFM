"""Exhaustive numerical-token partitions and energy coarsening.

Policies use all positive sampling-policy atoms. Oracles use a training matrix;
their assignments must be evaluated using independent paths. Weighted 1D DP
and the energy/kernel identities are established tools, not novel theorems.
"""
from __future__ import annotations
import numpy as np
from chronos_consequence_information import weights
from chronos_full_token_information import coarsen_matrix, between


def atoms(tokens, q, values):
    t=np.asarray(tokens); v=np.asarray(values,float); q=weights(q,len(t))
    if t.ndim!=1 or not len(t) or not np.issubdtype(t.dtype,np.integer) or len(np.unique(t))!=len(t):
        raise ValueError('Distinct integer token IDs required')
    if v.shape!=t.shape or not np.isfinite(v).all():
        raise ValueError('Aligned finite decoded values required')
    return t,q,v,np.lexsort((t,v))


def canonical_labels(labels):
    labels=np.asarray(labels)
    if labels.ndim!=1 or not len(labels) or not np.issubdtype(labels.dtype,np.integer) or np.any(labels<0):
        raise ValueError('Nonempty nonnegative integer partition labels required')
    return np.searchsorted(np.unique(labels),labels)


def interval_dp(cost, k):
    """Exact K nonempty intervals; deterministic smallest predecessor on ties."""
    c=np.asarray(cost,float); n=len(c); k=min(int(k),n)
    if c.shape!=(n,n+1) or not 1<=k<=n or any(not np.isfinite(c[i,i+1:]).all() for i in range(n)):
        raise ValueError('Finite upper-triangular interval costs and positive K required')
    dp=np.full((k+1,n+1),np.inf); parent=np.full((k+1,n+1),-1,int); dp[0,0]=0.
    for g in range(1,k+1):
        for end in range(g,n+1):
            starts=np.arange(g-1,end); z=dp[g-1,starts]+c[starts,end]
            best=int(np.argmin(z)); dp[g,end]=z[best]; parent[g,end]=starts[best]
    labels=np.empty(n,int); end=n
    for g in range(k,0,-1):
        begin=parent[g,end]; labels[begin:end]=g-1; end=begin
    return labels,float(dp[k,n])


def numeric_cost(q, values):
    q=weights(q,len(q)); v=np.asarray(values,float); v=v-v[0]
    c=np.full((len(q),len(q)+1),np.inf)
    for start in range(len(q)):
        mass=np.cumsum(q[start:]); mean=np.cumsum(q[start:]*v[start:]); second=np.cumsum(q[start:]*v[start:]**2)
        c[start,start+1:]=second-mean**2/mass
    return c


def energy_cost(matrix,q):
    q=weights(q,len(q)); m=np.asarray(matrix,float)
    if m.shape!=(len(q),len(q)) or not np.isfinite(m).all():raise ValueError('Finite aligned energy matrix required')
    m=(m+m.T)/2; c=np.full((len(q),len(q)+1),np.inf)
    for start in range(len(q)):
        for end in range(start+1,len(q)+1):
            p=q[start:end]; z=m[start:end,start:end]
            c[start,end]=p@z@p/p.sum()-p@np.diag(z)
    return c


def partition(policy,tokens,q,values,k,greedy=None,seed=0,matrix=None):
    t,q,v,order=atoms(tokens,q,values); n=len(t)
    if not isinstance(k,(int,np.integer)) or k<1:raise ValueError('Positive integer group budget required')
    k=min(k,n); labels=np.empty(n,int); rng=np.random.default_rng(seed)
    if k==1:return np.zeros(n,int)
    if k==n:return np.arange(n)
    if policy in ('prob_top','random_singletons','oracle_singletons'):
        if policy=='prob_top':
            if greedy is None or np.sum(t==greedy)!=1:raise ValueError('One supported greedy token required')
            g=int(np.flatnonzero(t==greedy)[0]); ranked=[g]+sorted((i for i in range(n) if i!=g),key=lambda i:(-q[i],t[i]))
        elif policy=='random_singletons':ranked=rng.permutation(n).tolist()
        else:
            if matrix is None:raise ValueError('Training energy matrix required')
            ranked=[]; remaining=list(range(n)); m=np.asarray(matrix,float)
            if m.shape!=(n,n) or not np.isfinite(m).all():raise ValueError('Finite aligned energy matrix required')
            for step in range(k-1):
                gains=[]
                for i in remaining:
                    trial=np.full(n,step+1,int)
                    for j,a in enumerate(ranked):trial[a]=j
                    trial[i]=step
                    gains.append(score(m,q,trial)['B_group'])
                i=min(range(len(remaining)),key=lambda j:(-gains[j],t[remaining[j]]))
                ranked.append(remaining.pop(i))
        labels.fill(k-1)
        for j,i in enumerate(ranked[:k-1]):labels[i]=j
    elif policy=='random_groups':
        labels[rng.permutation(n)]=np.arange(n)%k
    elif policy=='mass_balance':
        masses=np.zeros(k)
        for i in sorted(range(n),key=lambda i:(-q[i],t[i])):
            g=int(np.argmin(masses));labels[i]=g;masses[g]+=q[i]
    elif policy in ('numeric_width','numeric_quantile'):
        previous=0; sorted_v=v[order]; cumulative=np.r_[0,np.cumsum(q[order])]
        for g in range(1,k):
            choices=np.arange(previous+1,n-(k-g)+1)
            if policy=='numeric_width':
                target=sorted_v[0]+(sorted_v[-1]-sorted_v[0])*g/k
                # Boundary midpoint makes tie behavior explicit, even at duplicate values.
                difference=np.abs((sorted_v[choices-1]+sorted_v[choices])/2-target)
            else:difference=np.abs(cumulative[choices]-g/k)
            boundary=int(choices[np.argmin(difference)]);labels[order[previous:boundary]]=g-1;previous=boundary
        labels[order[previous:]]=k-1
    elif policy in ('numeric_dp','oracle_contiguous'):
        cost=numeric_cost(q[order],v[order]) if policy=='numeric_dp' else energy_cost(np.asarray(matrix)[np.ix_(order,order)],q[order])
        sorted_labels,_=interval_dp(cost,k);labels[order]=sorted_labels
    else:raise ValueError('Unknown partition policy: '+policy)
    labels=canonical_labels(labels)
    if len(np.unique(labels))!=k:raise AssertionError('Partition lost a nonempty group')
    return labels


def score(matrix,q,labels):
    q=weights(q,len(q)); m=np.asarray(matrix,float); coarse,mass=coarsen_matrix(m,q,labels)
    total=float(q@m@q); full=between(m,q); group=between(coarse,mass)
    return dict(B_group=group,B_full=full,T=total,loss=full-group,
        B_group_over_T=group/total if total>1e-14 else np.nan,
        B_full_over_T=full/total if total>1e-14 else np.nan,
        loss_over_T=(full-group)/total if total>1e-14 else np.nan,
        retention=group/full if abs(full)>1e-12 else np.nan,
        actual_K=len(mass),minimum_mass=float(mass.min()),maximum_mass=float(mass.max()))


def coarsening_identity(matrix,q,labels):
    q=weights(q,len(q)); m=np.asarray(matrix,float); m=(m+m.T)/2
    ed=2*m-np.diag(m)[:,None]-np.diag(m)[None,:]; labels=canonical_labels(labels)
    loss=0.
    for group in np.unique(labels):
        ix=np.flatnonzero(labels==group); p=q[ix]
        loss+=float(np.sum(np.triu(p[:,None]*p[None,:]*ed[np.ix_(ix,ix)],1))/p.sum())
    return loss


def scalar_dependence(z0,z1,q,labels=None):
    """Independent-block corrected between variance, unbiased total variance.

    Each input is token x independent paths x outcome dimensions. One-hot
    categorical outcomes use the summed coordinate variance (trace kernel).
    """
    a,b=np.asarray(z0,float),np.asarray(z1,float);q=weights(q,len(a))
    if a.ndim==2:a=a[:,:,None]
    if b.ndim==2:b=b[:,:,None]
    if a.ndim!=3 or b.ndim!=3 or a.shape[0]!=len(q) or b.shape[0]!=len(q) or a.shape[2]!=b.shape[2] or min(a.shape[1],b.shape[1])<2 or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('Two finite independent blocks, >=2 paths/token, required')
    ma,mb=a.mean(1),b.mean(1);marginal=float((q@ma)@(q@mb)); full=float(np.sum(q[:,None]*ma*mb)-marginal)
    second=float(np.sum(q[:,None]*(np.mean(a*a,axis=1)+np.mean(b*b,axis=1))/2));total=second-marginal
    if labels is None:group=full
    else:
        labels=canonical_labels(labels);group=-marginal
        for g in np.unique(labels):
            ix=labels==g;p=q[ix];group+=float((p@ma[ix])@(p@mb[ix])/p.sum())
    return dict(between=full,total=total,group_between=group,sensitivity=full/total if total>1e-12 else np.nan,group_sensitivity=group/total if total>1e-12 else np.nan,expectation=float(np.mean([q@ma[:,0],q@mb[:,0]])),undefined=bool(total<=1e-12))


def feature_variance(mu,cov,q,counts0,counts1):
    """Exact independent-block variance of Bhat=2 sum Aij<m_i0,m_j1>."""
    mu,cov=np.asarray(mu,float),np.asarray(cov,float);q=weights(q,len(mu));a=np.diag(q)-np.outer(q,q)
    n0,n1=np.asarray(counts0,float),np.asarray(counts1,float)
    if mu.ndim!=2 or cov.shape!=(len(q),mu.shape[1],mu.shape[1]) or n0.shape!=q.shape or n1.shape!=q.shape or np.any(n0<1) or np.any(n1<1):raise ValueError('Aligned moments and positive independent block counts required')
    v=a@mu;s=np.einsum('id,ide,ie->i',v,cov,v); traces=np.einsum('ide,jed->ij',cov,cov)
    first=float(np.sum(s*(1/n0+1/n1)));second=float(np.sum(a*a*traces/(n0[:,None]*n1[None,:])))
    return dict(variance=4*(first+second),linear=4*first,quadratic=4*second)
