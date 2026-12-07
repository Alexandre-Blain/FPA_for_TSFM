"""Exact probability coarsening of cross-block singleton distance geometry."""
import numpy as np
from chronos_consequence_information import weights,rms


def coarsen_matrix(matrix,probabilities,labels):
    q=weights(probabilities,len(probabilities));labels=np.asarray(labels);m=np.asarray(matrix,float)
    if (not len(q) or m.shape!=(len(q),len(q)) or not np.isfinite(m).all()
        or labels.shape!=q.shape or not np.issubdtype(labels.dtype,np.integer)
        or np.any(labels<0) or not np.array_equal(np.unique(labels),np.arange(labels.max()+1))):
        raise ValueError('Finite matrix and complete dense integer coarse labels required')
    w=np.bincount(labels,weights=q);assignment=(np.arange(len(w))[:,None]==labels[None,:])*q[None,:]/w[:,None]
    return assignment@m@assignment.T,w


def between(matrix,q):
    q=weights(q,len(q));m=np.asarray(matrix,float)
    if m.shape!=(len(q),len(q)) or not np.isfinite(m).all():raise ValueError('Finite aligned energy matrix required')
    return float(q@m@q-q@np.diag(m))


def bootstrap_full_coarse(groups0,groups1,q,labels,repeats,rng):
    """Finite-ensemble conditional uncertainty, not independent new model draws.

    Both blocks and every original token stratum are resampled separately.
    The same resampled paths enter full/coarse estimates, retaining covariance.
    """
    q=weights(q,len(groups0));labels=np.asarray(labels,int);n=len(groups0[0]);k=len(q)
    if any(len(a)!=n for a in groups0+groups1):raise ValueError('Equal per-token sample sizes required')
    left=np.concatenate(groups0);right=np.concatenate(groups1);d=np.empty((len(left),len(right)))
    for start in range(0,len(left),64):d[start:start+64]=rms(left[start:start+64],right)
    f0=rng.multinomial(n,np.ones(n)/n,size=(repeats,k))/n;f1=rng.multinomial(n,np.ones(n)/n,size=(repeats,k))/n
    wa=(f0*q[None,:,None]).reshape(repeats,-1);wb=(f1*q[None,:,None]).reshape(repeats,-1)
    total=np.sum((wa@d)*wb,axis=1);within=np.zeros(repeats);coarse_within=np.zeros(repeats)
    for i in range(k):
        value=np.sum((f0[:,i,:]@d[i*n:(i+1)*n,i*n:(i+1)*n])*f1[:,i,:],axis=1)
        within+=q[i]*value
    # Exact mixture frequencies: the residual has its full token probability
    # weights. Equal forced sample counts are never treated as natural weights.
    for label in np.unique(labels):
        ix=np.repeat(labels==label,n);mass=q[labels==label].sum()
        coarse_within+=np.sum((wa[:,ix]@d[np.ix_(ix,ix)])*wb[:,ix],axis=1)/mass
    return np.column_stack((total-within,total-coarse_within,coarse_within-within))
