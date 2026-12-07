"""Deterministic checks for Gaussian energy and calibration uncertainty.

No sampled model/simulation paths. Quadrature evaluates expected RMS norms;
finite-sample centering bias is derived by Gaussian mean independence.
"""
from __future__ import annotations
from functools import lru_cache
import math
import numpy as np


@lru_cache(maxsize=8)
def nodes(order):
    if not isinstance(order,int) or order<16:raise ValueError('Quadrature order >=16 required')
    x,w=np.polynomial.legendre.leggauss(order)
    return (x+1)/2,w/2


def gaussian_rms_mean(covariances,order=256):
    """E||Z||/sqrt(d) for centered Gaussian Z, by Laplace-transform integral.

    Substitute t=u^2, u=s/(1-s) to integrate on [0,1] without singularities.
    The nonzero endpoint limits are finite; expm1 handles cancellation near0.
    """
    cov=np.asarray(covariances,float);scalar=cov.ndim==2
    if scalar:cov=cov[None]
    if cov.ndim!=3 or cov.shape[1]!=cov.shape[2] or not cov.shape[1] or not np.isfinite(cov).all():
        raise ValueError('Finite square covariance matrices required')
    if not np.allclose(cov,cov.swapaxes(-1,-2),rtol=1e-11,atol=1e-13):raise ValueError('Symmetric covariances required')
    eigen=np.linalg.eigvalsh(cov)
    tolerance=1e-11*np.maximum(np.max(abs(eigen),axis=1),1.)
    if np.any(eigen.min(1)<-tolerance):raise ValueError('Positive semidefinite covariance required')
    eigen=np.maximum(eigen,0);s,w=nodes(order);u2=(s/(1-s))**2;out=[]
    for start in range(0,len(eigen),64):
        eig=eigen[start:start+64]
        logdet=np.log1p(2*u2[None,:,None]*eig[:,None,:]).sum(2)
        integrand=-np.expm1(-.5*logdet)/s[None,:]**2
        out.extend((integrand@w/np.sqrt(np.pi*cov.shape[-1])).tolist())
    value=np.asarray(out)
    return float(value[0]) if scalar else value


def gaussian_distance_matrix(covariances,order=256):
    cov=np.asarray(covariances,float)
    if cov.ndim!=3:raise ValueError('Token x dimension x dimension covariances required')
    k=len(cov);i,j=np.triu_indices(k)
    values=gaussian_rms_mean(cov[i]+cov[j],order)
    result=np.empty((k,k));result[i,j]=values;result[j,i]=values
    return result


def expected_centered_energy(matrix,q,n):
    """Exact Gaussian expectation of the TWO-direction centered-U score.

    Inter-token mean distance inflates by sqrt(1+1/n); within-token
    differences cancel the fitted center and remain unchanged. Averaging
    dependent directions preserves this expectation, not independence.
    """
    m=np.asarray(matrix,float);q=np.asarray(q,float)
    if m.shape!=(len(q),len(q)) or np.any(q<=0) or not np.isclose(q.sum(),1) or not isinstance(n,int) or n<2 or not np.isfinite(m).all():
        raise ValueError('Finite matched matrix, q and N>=2 required')
    total=float(q@m@q);within=float(q@np.diag(m));offdiag=total-float((q*q)@np.diag(m))
    population=total-within;bias=(np.sqrt(1+1/n)-1)*offdiag
    return dict(population_B=population,population_T=total,centering_bias=bias,expected_centered_B=population+bias)


def log_binomial_mass(n,p):
    if not isinstance(n,int) or n<0 or not 0<p<1:raise ValueError('Integer n and interior p required')
    return np.array([math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)+k*math.log(p)+(n-k)*math.log1p(-p) for k in range(n+1)])


def binomial_upper(n,p,k):
    logs=log_binomial_mass(n,p)
    return float(np.exp(logs[k:]).sum())


def predictive_validation_upper(m,rank,trials,k):
    """Beta-binomial tail across repeated independent calibration samples.

    Continuous null: P(null statistic > order-rank threshold) ~
    Beta(m+1-rank,rank). This is NOT a posterior fitted to the observed6/99.
    """
    a=m+1-rank;b=rank
    if not 1<=rank<=m or not 0<=k<=trials:raise ValueError('Supported order and trial count required')
    logbeta=math.lgamma(a)+math.lgamma(b)-math.lgamma(a+b)
    logs=[]
    for j in range(k,trials+1):
        choose=math.lgamma(trials+1)-math.lgamma(j+1)-math.lgamma(trials-j+1)
        logs.append(choose+math.lgamma(j+a)+math.lgamma(trials-j+b)-math.lgamma(trials+a+b)-logbeta)
    return float(np.exp(logs).sum())


def conditional_null_risk_interval(m,rank):
    # Beta CDF identity: P(Beta(a,b)<=p)=P(Binomial(m,p)>=a).
    a=m+1-rank
    if not 1<=rank<=m:raise ValueError('Supported finite-MC rank required')
    def quantile(target):
        lo,hi=0.,1.
        for _ in range(70):
            mid=(lo+hi)/2
            if binomial_upper(m,mid,a)<target:lo=mid
            else:hi=mid
        return (lo+hi)/2
    return dict(beta_a=a,beta_b=rank,mean=a/(m+1),low=quantile(.025),high=quantile(.975))
