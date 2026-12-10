"""Exact scalar variance controls for the finite-law validation grid."""
from __future__ import annotations
import numpy as np
from chronos_sequential_validation import anova_variance


def paired_difference_variance(z_a,p_a,z_b,p_b,coupling):
    ma=float(p_a@z_a);mb=float(p_b@z_b)
    if coupling=='independent':
        return float(p_a@(z_a-ma)**2+p_b@(z_b-mb)**2)
    if coupling!='common':raise ValueError('Unsupported exact coupling')
    ca=np.cumsum(p_a);cb=np.cumsum(p_b);ca[-1]=cb[-1]=1.
    boundaries=np.unique(np.r_[0.,ca,cb]);u=(boundaries[:-1]+boundaries[1:])/2
    delta=z_a[np.searchsorted(ca,u)]-z_b[np.searchsorted(cb,u)]
    return float(np.diff(boundaries)@(delta-(ma-mb))**2)


def scalar_cross_moments(law,s,t,n,coupling):
    mean=0.;conditional=0.;signal_second=0.
    labels=law.labels(t)
    for _,ix,mass in law.groups(s):
        branches=np.unique(labels[ix])
        for a in branches:
            ia=np.flatnonzero(labels==a);pa=law.probability[ia];qa=float(pa.sum());pa=pa/qa;za=law.outcome[ia]
            for b in branches:
                ib=np.flatnonzero(labels==b);pb=law.probability[ib];qb=float(pb.sum());pb=pb/qb;zb=law.outcome[ib]
                weight=qa*qb/mass;delta=float(pa@za-pb@zb)
                variance=paired_difference_variance(za,pa,zb,pb,coupling)/n
                mean+=weight*delta**2/2
                signal_second+=weight*delta**4/4
                conditional+=weight*(variance**2+2*variance*delta**2)/4
    signal=signal_second-mean**2
    return dict(mean=mean,variance=conditional+signal,mean_conditional_variance=conditional,
                outer_signal_variance=signal)


def branch_moments(law,method,n,k=32):
    q=[];mu=[];v=[]
    for _,ix,mass in law.groups(1):
        p=law.probability[ix]/mass;z=law.outcome[ix];m=float(p@z)
        q.append(mass);mu.append(m);v.append(float(p@(z-m)**2))
    q=np.asarray(q);mu=np.asarray(mu);v=np.asarray(v);center=float(q@mu);tau=mu-center
    b=float(q@tau**2);a=np.diag(q)-np.outer(q,q)
    if method=='anova':
        variance=anova_variance(k,n,b,float(q@v),float(q@tau**4-b*b),float(q@(tau*tau*v)),float(q@(v*v)))
    elif method=='natural_risk':
        return dict(mean=center,variance=float(law.profile()[0]/(4*n)))
    elif method=='dense_crossfit':
        cov=np.diag(v/n)
        variance=float(2*mu@a@cov@a@mu+np.trace(a@cov@a@cov))
    elif method in ['passive_HT','passive_HT_centered']:
        baseline=center if method=='passive_HT_centered' else 0.
        diff=mu-baseline
        cov=(np.diag((v+diff*diff)/q)-np.outer(diff,diff))/(2*n)
        variance=float(2*mu@a@cov@a@mu+np.trace(a@cov@a@cov))
    else:raise ValueError('No certified variance formula for this method')
    return dict(mean=b,variance=variance)
