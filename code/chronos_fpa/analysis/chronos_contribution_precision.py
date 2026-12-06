"""Independent-pilot centering control for the natural HT energy estimator.

Kernel mean centering is established variance control, not new mathematics.
The pilot is independent of every fresh production repetition and is charged.
"""
import numpy as np
from chronos_consequence_information import rms,weights,anchored_kernel


def pilot_centered_ht(paths0,labels0,paths1,labels1,w,pilot):
    w=weights(w,len(w));l0=np.asarray(labels0,int);l1=np.asarray(labels1,int)
    if len(l0)!=len(paths0) or len(l1)!=len(paths1) or np.any(l0<0) or np.any(l1<0) or np.any(l0>=len(w)) or np.any(l1>=len(w)):raise ValueError('Valid coarse labels required')
    dx=rms(paths0,pilot).mean(1);dy=rms(paths1,pilot).mean(1);rr=rms(pilot,pilot).mean()
    kernel=.5*(dx[:,None]+dy[None,:]-rms(paths0,paths1)-rr)
    coefficient=np.where(l0[:,None]==l1[None,:],1/w[l0[:,None]],0.)-1.
    return float(2*np.mean(kernel*coefficient))


def natural_poststratified_energy(paths0,labels0,paths1,labels1,w,pilot=None):
    """Unbiased inclusion-adjusted poststratification of natural model draws.

    Conditional means divide by observed stratum counts, with zero-stratum
    correction pi_i=1-(1-w_i)^N. Independent block means make their products
    unbiased. No dropped repetitions, conditional-ratio bias or new draws.
    """
    w=weights(w,len(w));labels=[np.asarray(labels0,int),np.asarray(labels1,int)]
    paths=[np.asarray(paths0,float),np.asarray(paths1,float)];coeff=[]
    for z,label in zip(paths,labels):
        if len(z)!=len(label) or np.any(label<0) or np.any(label>=len(w)):raise ValueError('Valid coarse labels required')
        pi=1-(1-w)**len(z);counts=np.bincount(label,minlength=len(w));denominator=np.maximum(counts,1)*pi
        coeff.append((np.arange(len(w))[:,None]==label[None,:])/denominator[:,None])
    if pilot is None:kernel=anchored_kernel(*paths)
    else:
        kernel=.5*(rms(paths[0],pilot).mean(1)[:,None]+rms(paths[1],pilot).mean(1)[None,:]-rms(*paths)-rms(pilot,pilot).mean())
    matrix=coeff[0]@kernel@coeff[1].T
    return float(2*(w@np.diag(matrix)-w@matrix@w))
