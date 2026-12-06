"""Conditional Monte Carlo diagnostics, kept distinct from source heterogeneity."""
import numpy as np
from chronos_replication import distances,validate_labels
from chronos_consequence_information import weights
from chronos_full_token_information import between,coarsen_matrix


def reference_jackknife(paths,labels,q):
    """Independent-block U reference and exact stratified delete-one variance.

    The jackknife variance is a first-order diagnostic; it is not guaranteed
    calibrated at a degenerate energy boundary. Raw negative B is retained.
    """
    q=weights(q,len(q));labels=validate_labels(labels,len(paths),len(q))
    n=np.bincount(labels,minlength=len(q))
    if np.min(n)<3:raise ValueError('Jackknife reference needs>=3 paths per token')
    d=distances(paths,paths)
    assignment=(np.arange(len(q))[:,None]==labels[None,:])/n[:,None]
    means=d@assignment.T;matrix=assignment@means
    matrix[np.diag_indices(len(q))]*=n/(n-1)
    value=between(matrix,q);deleted=np.empty(len(paths));variance=0.
    for i in range(len(q)):
        ix=np.flatnonzero(labels==i);m=int(n[i])
        off_mean=matrix[i]@q-q[i]*matrix[i,i]
        off_path=means[ix]@q-q[i]*means[ix,i]
        self_mean=means[ix,i]*m/(m-1)
        delta=2*q[i]*(off_mean-off_path)/(m-1) - 2*q[i]*(1-q[i])*(matrix[i,i]-self_mean)/(m-2)
        deleted[ix]=value+delta
        variance+=(m-1)/m*float(np.sum((delta-delta.mean())**2))
    return dict(value=value,variance=variance,SE=float(np.sqrt(variance)),
                delete_one_values=deleted,matrix=matrix)


def bootstrap_cross_resolution(groups0,groups1,q,labels,repeats,rng):
    """Resample original paths separately by token/block; shared full/coarse draws."""
    q=weights(q,len(groups0));labels=np.asarray(labels,int);k=len(q)
    n=len(groups0[0])
    if any(len(g)!=n for g in groups0+groups1):raise ValueError('Equal-size token blocks required')
    d=distances(np.concatenate(groups0),np.concatenate(groups1))
    f0=rng.multinomial(n,np.full(n,1/n),size=(repeats,k))/n
    f1=rng.multinomial(n,np.full(n,1/n),size=(repeats,k))/n
    wa=(f0*q[None,:,None]).reshape(repeats,-1)
    wb=(f1*q[None,:,None]).reshape(repeats,-1)
    total=np.sum((wa@d)*wb,axis=1);within=np.zeros(repeats);coarse_within=np.zeros(repeats)
    for i in range(k):
        value=np.sum((f0[:,i,:]@d[i*n:(i+1)*n,i*n:(i+1)*n])*f1[:,i,:],axis=1)
        within+=q[i]*value
    for label in np.unique(labels):
        ix=np.repeat(labels==label,n);mass=q[labels==label].sum()
        coarse_within+=np.sum((wa[:,ix]@d[np.ix_(ix,ix)])*wb[:,ix],axis=1)/mass
    return np.column_stack((total-within,total-coarse_within,coarse_within-within,total))
