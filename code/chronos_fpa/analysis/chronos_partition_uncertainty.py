"""Whole-path stratified U-reference covariance for fixed linear matrix targets."""
from __future__ import annotations
import numpy as np
from chronos_consequence_information import rms


def reference_covariance(groups,coefficients):
    """Exact delete-one-token-stratum jackknife, jointly across fixed partitions.

    Each M_ii is within-stratum U with n(n-1); removing a path changes BOTH
    occurrences. For n<3 its delete-one U reference is undefined. Groups remain
    original singleton strata, even when the target coarsens several tokens;
    pooling their unequal-q forced paths as iid group draws would be incorrect.
    """
    groups=[np.asarray(a,float) for a in groups];k=len(groups);c=np.asarray(coefficients,float)
    if c.ndim==2:c=c[None]
    if c.ndim!=3 or c.shape[1:]!=(k,k) or not np.isfinite(c).all() or any(len(a)<3 for a in groups):raise ValueError('Aligned finite coefficients and >=3 paths/original stratum required')
    matrix=np.empty((k,k));row=[]
    for i,a in enumerate(groups):
        ri=np.empty((len(a),k))
        for j,b in enumerate(groups):
            d=rms(a,b)
            if i==j:
                ri[:,j]=d.sum(1)/(len(a)-1);matrix[i,j]=d.sum()/(len(a)*(len(a)-1))
            else:ri[:,j]=d.mean(1);matrix[i,j]=d.mean()
        row.append(ri)
    points=np.einsum('tij,ij->t',c,matrix);covariance=np.zeros((len(c),len(c)));influences=[]
    for i,a in enumerate(groups):
        n=len(a);change=(matrix[i,None,:]-row[i])/(n-1)
        change[:,i]=0.
        delta=change@(c[:,i,:]+c[:,:,i]).T
        delta+=2*(matrix[i,i]-row[i][:,i,None])*c[:,i,i][None,:]/(n-2)
        # A ratio target must additionally transform these joint leave-one values;
        # this covariance is in the declared linear energy units only.
        centered=delta-delta.mean(0);covariance+=(n-1)/n*(centered.T@centered)
        influences.append(delta)
    return dict(values=points,covariance=covariance,SE=np.sqrt(np.maximum(np.diag(covariance),0.)),matrix=matrix,delete_one_changes=influences)
