"""Offline audit statistics: random rankings are not additional model draws."""
import numpy as np


def risk_area_weights(n, integration='trapezoid'):
    if not isinstance(n,(int,np.integer)) or n<2:raise ValueError('N>=2 required')
    if integration=='trapezoid':
        width=np.ones(n)/n;width[[0,-1]]/=2
    elif integration=='discrete':width=np.ones(n)/n
    else:raise ValueError('Unknown integration')
    return np.cumsum((width/np.arange(1,n+1))[::-1])[::-1]


def audit_metrics(score, loss, integration='trapezoid'):
    s,y=np.asarray(score,float),np.asarray(loss,float)
    if s.ndim!=1 or y.shape!=s.shape or len(y)<2 or not np.isfinite(s).all() or not np.isfinite(y).all() or (y<0).any():
        raise ValueError('Aligned finite scores/nonnegative losses, N>=2')
    n=len(y);ix=np.argsort(s,kind='stable');ordered=y[ix].copy();sorted_score=s[ix]
    _,starts,counts=np.unique(sorted_score,return_index=True,return_counts=True)
    ordered=np.repeat(np.add.reduceat(ordered,starts)/counts,counts)
    w=risk_area_weights(n,integration);area=float(w@ordered);oracle=float(w@np.sort(y));random=float(y.mean()*w.sum())
    d=random-oracle
    return dict(N=n,AURC=area,oracle_AURC=oracle,random_AURC=random,delta_from_random=area-random,
                NEAURC=(area-oracle)/d if d>1e-12 else np.nan)


def random_ranking_audit(score,loss,seed=2026120801,repeats=49999):
    """Conditional permutation reference under exchangeable assignment of ranks.

    It is not a population test robust to physical-channel dependence. No
    inversion/selection follows the diagnostic. Plus-one Monte Carlo p-values.
    """
    s,y=np.asarray(score,float),np.asarray(loss,float);observed=audit_metrics(s,y)
    if not isinstance(repeats,(int,np.integer)) or repeats<1:raise ValueError('Positive repeat count')
    rng=np.random.default_rng(seed);w=risk_area_weights(len(y));areas=np.empty(repeats)
    # Null permutations preserve the actual score tie pattern. Averaging the
    # corresponding rank weights integrates the expected tied permutation.
    _,starts,counts=np.unique(np.sort(s),return_index=True,return_counts=True)
    for start,count in zip(starts,counts):w[start:start+count]=w[start:start+count].mean()
    for j in range(repeats):areas[j]=w@y[rng.permutation(len(y))]
    return dict(**observed,permutations=repeats,seed=seed,random_AURC_empirical_mean=float(areas.mean()),
                random_AURC_interval95=np.quantile(areas,[.025,.975]).tolist(),
                p_worse_than_random=(1+int(np.sum(areas>=observed['AURC'])))/(repeats+1),
                p_better_than_random=(1+int(np.sum(areas<=observed['AURC'])))/(repeats+1),
                scope='Conditional finite-panel random rank assignment; channel exchangeability unverified; post-result diagnostic.')


def source_bootstrap_random_gap(score,loss,seed=2026120802,repeats=4999):
    s,y=np.asarray(score,float),np.asarray(loss,float);rng=np.random.default_rng(seed);rows=[]
    if not isinstance(repeats,(int,np.integer)) or repeats<1:raise ValueError('Positive repeat count')
    audit_metrics(s,y)
    for _ in range(repeats):
        ix=rng.integers(len(y),size=len(y));r=audit_metrics(s[ix],y[ix]);rows.append([r['delta_from_random'],r['NEAURC']])
    a=np.asarray(rows)
    return dict(repeats=repeats,seed=seed,delta_from_random_CI95=np.quantile(a[:,0],[.025,.975]).tolist(),
                NEAURC_CI95=np.nanquantile(a[:,1],[.025,.975]).tolist(),
                scope='Original source bootstrap on this fixed dataset, no model refit; unresolved correlated channels; post-result diagnostic.')
