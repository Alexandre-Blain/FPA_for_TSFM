"""Known-model sizing for full-q50 cross-fitted shape measurements, offline."""
from __future__ import annotations
import math
import numpy as np
from chronos_translation_shape import ar_vectors, crossfit, moment_diagnostics

SCENARIOS = (('validation_null', 0.), ('scale', .25), ('scale', .5),
             ('covariance', .3), ('covariance', .6), ('shape_t5', .5), ('shape_t5', 1.))
PRIMARY = ('center_B', 'covariance_cross_normalized', 'variance_cross_normalized')


def numeric_rank(values, q):
    values=np.asarray(values,float);q=np.asarray(q,float)
    if values.ndim!=1 or q.shape!=values.shape or len(q)<2 or np.any(q<=0) or not np.isfinite(values).all() or not np.isclose(q.sum(),1):
        raise ValueError('Aligned finite support and positive normalized q required')
    rank=np.argsort(np.argsort(values,kind='stable'),kind='stable')
    f=2*rank/(len(q)-1)-1.;f-=f@q
    return f/max(abs(f))


def scenario_parameters(values, q, greedy, sd, iqr, family, amplitude):
    q=np.asarray(q,float);sd=np.asarray(sd,float);v=np.asarray(values,float)
    if (family not in {'calibration_null','validation_null','scale','covariance','shape_t5'}
        or not np.isfinite(amplitude) or amplitude<0 or (family=='shape_t5' and amplitude>1)
        or sd.ndim!=1 or not len(sd) or not np.isfinite(sd).all() or np.any(sd<=0)
        or not np.isfinite(iqr) or iqr<=1e-12 or not 0<=greedy<len(q)):
        raise ValueError('Valid known scenario, scale and greedy required')
    f=numeric_rank(v,q);k=len(q);d=len(sd)
    rho=.7-amplitude*(f+1)/2 if family=='covariance' else np.full(k,.7)
    if np.any(abs(rho)>=1):raise ValueError('Stationary covariance required')
    scale=np.exp(amplitude*f) if family=='scale' else np.ones(k)
    probability=amplitude*(f+1)/2 if family=='shape_t5' else np.zeros(k)
    shift=((v-v[greedy])/iqr)[:,None]*np.exp(-np.arange(1,d+1)/8)[None,:]
    lag=abs(np.arange(d)[:,None]-np.arange(d)[None,:])
    cov=rho[:,None,None]**lag[None,:,:]*sd[None,:,None]*sd[None,None,:]*scale[:,None,None]**2
    return dict(rank=f,rho=rho,scale=scale,t_probability=probability,shift=shift,covariance=cov)


def draw(rng, n, parameters, sd):
    if not isinstance(n,int) or n<2:raise ValueError('At least two independent paths required')
    k=len(parameters['rho']);d=len(sd)
    x=ar_vectors(rng,(2,k,n,d),rho=parameters['rho'])
    x*=parameters['scale'][None,:,None,None]
    if np.any(parameters['t_probability']):
        use=rng.random(x.shape[:-1])<parameters['t_probability'][None,:,None]
        radial=np.sqrt(3/rng.chisquare(5,size=x.shape[:-1]))
        x*=np.where(use,radial,1.)[...,None]
    return x*np.asarray(sd)[None,None,None,:]+parameters['shift'][None,:,None,:]


def statistics(x,q,greedy):
    # Exact same centered-U estimator; only strict22, no new partition search.
    center=crossfit(x,q,greedy,{})[0]
    moments=moment_diagnostics(x,q,greedy)[0]
    return dict(center_B=center['B'],center_T=center['T'],center_greedy_ED=center['greedy_ED'],**moments)


def seed_rng(seed, context_index, n, family_index, rep):
    if min(seed,context_index,n,family_index,rep)<0:raise ValueError('Nonnegative seed coordinates required')
    return np.random.default_rng(np.random.SeedSequence([seed,context_index,n,family_index,rep]))


def rank_threshold(calibration,alpha=.025):
    a=np.sort(np.asarray(calibration,float))
    if a.ndim!=1 or not len(a) or not np.isfinite(a).all() or not 0<alpha<1:
        raise ValueError('Finite calibration and alpha in (0,1) required')
    # Strict exceedance with independent exchangeable validation. Ties are
    # conservative. Its unconditional tail is <=alpha under the specified law.
    rank=math.ceil((len(a)+1)*(1-alpha))
    return (float(a[rank-1]) if rank<=len(a) else math.inf),rank


def monte_carlo_tail(calibration, values):
    a=np.asarray(calibration,float);v=np.asarray(values,float)
    return (1+(a[:,None]>=v[None,:]).sum(0))/(len(a)+1)


def wilson(success,total):
    if total<1 or not 0<=success<=total:raise ValueError('Valid binomial count required')
    p=success/total;z=1.959963984540054;den=1+z*z/total
    mid=(p+z*z/(2*total))/den
    radius=z*np.sqrt(p*(1-p)/total+z*z/(4*total*total))/den
    return float(mid-radius),float(mid+radius)


def quantile_mc_interval(calibration,p=.975):
    """95% order-statistic interval for the population p-quantile.

    Binomial count probabilities are computed directly with log-gamma; no
    normal tail approximation and no resampled draws from a finite pool.
    """
    a=np.sort(np.asarray(calibration,float));m=len(a)
    if m<1 or not 0<p<1 or not np.isfinite(a).all():raise ValueError('Finite draws and interior quantile required')
    k=np.arange(m+1)
    logs=np.array([math.lgamma(m+1)-math.lgamma(int(i)+1)-math.lgamma(m-int(i)+1) for i in k])+k*np.log(p)+(m-k)*np.log1p(-p)
    mass=np.exp(logs-logs.max());cdf=np.cumsum(mass/mass.sum())
    lo=int(np.searchsorted(cdf,.025));hi=int(np.searchsorted(cdf,.975))+1
    return dict(low_rank=lo,high_rank=hi,low=float(a[lo-1]) if lo else -math.inf,
                high=float(a[hi-1]) if hi<=m else math.inf)
