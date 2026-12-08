"""Versioned offline sprint estimators; no model, targets or acquisition I/O.

Representation, acquisition replay and statistical estimation are separate
interfaces. These are classical estimators, not claims of a new FPA method.
The historical incremental modules are deliberately left unchanged.
"""
from __future__ import annotations

import numpy as np


def probability_weights(weights, size):
    w = np.asarray(weights, float)
    if w.shape != (size,) or not np.isfinite(w).all() or (w <= 0).any() or not np.isclose(w.sum(), 1, atol=1e-12, rtol=0):
        raise ValueError('Positive exhaustive weights summing to one required')
    return w


def variance_components(blocks, weights):
    """Unbiased *group* between/within variance of a scalar outcome.

    Each group supplies two independent production blocks. B = sum w m1 m2
    - (sum w m1)(sum w m2); W = sum w sample_variance(pooled group).
    The residual is a group, not a single token. B may be negative; never clip.
    """
    w = probability_weights(weights, len(blocks))
    arrays = [[np.asarray(a, float) for a in pair] for pair in blocks]
    if any(len(pair) != 2 or any(a.ndim != 1 or len(a) < 2 or not np.isfinite(a).all() for a in pair) for pair in arrays):
        raise ValueError('Two independent finite scalar blocks per group required')
    m1 = np.array([a.mean() for a, _ in arrays]); m2 = np.array([a.mean() for _, a in arrays])
    pooled = [np.concatenate(pair) for pair in arrays]
    within = sum(v * a.var(ddof=1) for v, a in zip(w, pooled))
    # Remove arbitrary large origins before products; the covariance is unchanged.
    d1,d2=m1-m1[0],m2-m2[0]
    between = float(w @ (d1*d2) - (w @ d1)*(w @ d2))
    naive_means = np.array([a.mean() for a in pooled])
    delta=naive_means-naive_means[0]
    naive = float(w @ delta**2 - (w @ delta)**2)
    bias = float(sum(v*(1-v)*a.var(ddof=1)/len(a) for v, a in zip(w, pooled)))
    return {'between': between, 'within': float(within), 'total': between+float(within),
            'between_plugin': naive, 'between_plugin_corrected': naive-bias}


def fit_ridge(x_train, y_train, x_validation, y_validation, x_predict,
              alphas=(.1, 1., 10., 100.), target='raw', clip_z=None):
    """Squared loss estimates E[L|features] for target=raw.

    Test outcomes are absent from this interface. Standardization and optional
    fixed z clipping use training features only; intercept is unpenalized.
    Numerical raw-risk scores may be negative (reported, not silently clipped).
    Brier calibration may project the final raw score onto [0,1] externally.
    """
    xt, xv, xp = [np.asarray(a, float) for a in (x_train, x_validation, x_predict)]
    yt, yv = [np.asarray(a, float) for a in (y_train, y_validation)]
    if target not in ('raw', 'log1p') or any(a.ndim != 2 for a in (xt, xv, xp)):
        raise ValueError('Matrices and raw/log1p target required')
    if xt.shape[1] != xv.shape[1] or xt.shape[1] != xp.shape[1] or min(len(xt), len(xv)) < 2:
        raise ValueError('Consistent features and training/validation rows required')
    if yt.shape != (len(xt),) or yv.shape != (len(xv),) or not all(np.isfinite(a).all() for a in (xt,xv,xp,yt,yv)) or min(yt.min(), yv.min()) < 0:
        raise ValueError('Finite nonnegative train/validation outcomes required')
    grid = np.asarray(alphas, float)
    if grid.ndim != 1 or len(grid) == 0 or not np.isfinite(grid).all() or (grid <= 0).any():
        raise ValueError('Positive regularization grid required')
    if clip_z is not None and (not np.isfinite(clip_z) or clip_z <= 0):
        raise ValueError('Positive fixed training-z bound required')
    if target == 'log1p': yt, yv = np.log1p(yt), np.log1p(yv)
    mean = xt.mean(0); scale = xt.std(0); scale = np.where(scale > 1e-12, scale, 1.)
    zt, zv, zp = [(a-mean)/scale for a in (xt,xv,xp)]
    if clip_z is not None: zt, zv, zp = [np.clip(a, -clip_z, clip_z) for a in (zt,zv,zp)]
    # Clipping destroys the exact centering of zt. Recenter after clipping so
    # that the intercept remains the least-squares unpenalized intercept.
    zmean = zt.mean(0); zt, zv, zp = [a-zmean for a in (zt,zv,zp)]
    center = yt.mean(); gram = zt.T@zt; rhs = zt.T@(yt-center)
    candidates = []
    for alpha in grid:
        coef = np.linalg.solve(gram+alpha*np.eye(gram.shape[0]), rhs)
        mse = float(np.mean((center+zv@coef-yv)**2))
        candidates.append((mse, -float(alpha), coef))
    mse, neg_alpha, coef = min(candidates, key=lambda a:(a[0],a[1]))
    return {'prediction': center+zp@coef, 'mean': mean, 'scale': scale,
            'z_center_after_clipping':zmean, 'coefficient':coef, 'intercept':float(center),
            'alpha':-neg_alpha, 'validation_MSE':mse, 'target':target, 'clip_z':clip_z,
            'grid':[{'alpha':-a,'validation_MSE':m} for m,a,_ in candidates]}


def ranking_metrics(score, loss, integration='trapezoid'):
    """Expected tied ranking; author-code and published discrete conventions.

    Code: trapz over 1/n..1, random area mean(loss)*(1-1/n).
    Paper equation: mean over n coverages, random area mean(loss).
    Both normalize against an oracle computed with the SAME integration.
    """
    u, y = np.asarray(score,float), np.asarray(loss,float)
    if u.ndim != 1 or y.shape != u.shape or len(y)<2 or not np.isfinite(u).all() or not np.isfinite(y).all() or (y<0).any():
        raise ValueError('At least two finite nonnegative risk pairs required')
    order = np.argsort(u,kind='stable'); v = y[order].copy(); s = u[order]
    _, first, counts = np.unique(s, return_index=True, return_counts=True)
    sums = np.add.reduceat(v, first); v = np.repeat(sums/counts, counts)
    n = len(v); risk = np.cumsum(v)/np.arange(1,n+1)
    oracle = np.cumsum(np.sort(y))/np.arange(1,n+1)
    if integration == 'trapezoid':
        x = np.arange(1,n+1)/n; area = float(np.trapezoid(risk,x)); best = float(np.trapezoid(oracle,x)); random = float(y.mean()*(1-1/n))
    elif integration == 'discrete':
        area, best, random = float(risk.mean()), float(oracle.mean()), float(y.mean())
    else: raise ValueError('Unknown integration convention')
    denominator = random-best
    return {'N':n,'AURC':area,'NEAURC':(area-best)/denominator if denominator>1e-12 else np.nan,
            'oracle_AURC':best,'random_AURC':random,'risk25':float(risk[int(np.ceil(n*.25))-1]),
            'risk50':float(risk[int(np.ceil(n*.5))-1]),'risk75':float(risk[int(np.ceil(n*.75))-1])}


def weighted_crps(values, weights, observation):
    """Exact CRPS of a discrete empirical predictive distribution (V form).

    This scores the supplied distribution. It is not an unbiased estimator of
    infinite-sample model CRPS; finite-ensemble bias must be reported separately.
    """
    a = np.asarray(values,float); w = probability_weights(weights,len(a)); y = float(observation)
    if a.ndim != 1 or not np.isfinite(a).all() or not np.isfinite(y):
        raise ValueError('Finite scalar samples and observation required')
    order=np.argsort(a); x=a[order]; p=w[order]; cumulative=np.cumsum(p)
    half_pair=float(np.sum(p*x*(2*cumulative-p-1)))
    return float(w@abs(a-y)-half_pair)


def choose_cost_endpoint(counts, seconds, budget):
    """Largest whole completed pool endpoint within budget; never reads values.

    Historical timing-based replay is descriptive: timings of the saved draws
    were not guaranteed statistically independent of their outcomes.
    """
    n, t = np.asarray(counts), np.asarray(seconds,float)
    if n.ndim!=1 or n.shape!=t.shape or len(n)==0 or not np.issubdtype(n.dtype,np.integer) or (n<2).any() or (np.diff(n)<=0).any() or (t<=0).any() or (np.diff(t)<=0).any() or not np.isfinite(t).all() or not np.isfinite(budget) or budget<=0:
        raise ValueError('Increasing completed count/time endpoints required')
    feasible = np.flatnonzero(t <= budget+1e-12)
    return int(feasible[-1]) if len(feasible) else None


def allocate_recorded_batches(weights, pilot_variance, chunks, budget, pilot_seconds):
    """Conservative task-specific acquisition replay; charge full touched batches.

    chunks[j] = [{count,seconds}, ...], in original acquisition order. Start
    with a complete first batch from every stratum; add a next batch maximizing
    pilot-predicted variance reduction per measured second. Outcomes and the
    independent reference are absent. No repeated samples or synthetic draws.
    """
    w = probability_weights(weights,len(chunks)); v=np.asarray(pilot_variance,float)
    if v.shape!=w.shape or not np.isfinite(v).all() or (v<0).any() or not np.isfinite(budget) or not np.isfinite(pilot_seconds) or pilot_seconds<0 or budget<=0:
        raise ValueError('Finite positive budget and pilot variances required')
    for row in chunks:
        if not row or row[0]['count']<2 or any(int(a['count']) != a['count'] or a['count']<1 or not np.isfinite(a['seconds']) or a['seconds']<=0 for a in row):
            raise ValueError('Positive-cost batches; at least two initial draws per group required')
    selected=np.ones(len(w),int); n=np.array([row[0]['count'] for row in chunks],int)
    spent=float(pilot_seconds+sum(row[0]['seconds'] for row in chunks))
    if spent>budget+1e-12:return None
    while True:
        options=[]
        for j,row in enumerate(chunks):
            if selected[j]>=len(row):continue
            nxt=row[selected[j]]
            if spent+nxt['seconds']>budget+1e-12:continue
            gain=w[j]**2*v[j]*(1/n[j]-1/(n[j]+nxt['count']))
            options.append((gain/nxt['seconds'],-j,j,nxt))
        if not options:break
        _,_,j,nxt=max(options,key=lambda a:(a[0],a[1]))
        selected[j]+=1;n[j]+=nxt['count'];spent+=nxt['seconds']
    return {'selected_batches':selected,'counts':n,'variable_seconds':spent,
            'pilot_seconds':float(pilot_seconds),'unspent_seconds':float(budget-spent)}


def gray_selector(forks, policy, seed):
    """Select ONE available position using logits/numeric jumps only."""
    if not forks:raise ValueError('No available forks')
    if policy=='random':return int(np.random.default_rng(seed).integers(len(forks)))
    if policy=='first':return min(range(len(forks)),key=lambda i:forks[i]['b'])
    if policy=='entropy':scores=[f['entropy_q50'] for f in forks]
    elif policy=='mass_jump':
        scores=[f['greedy_prefix_mass']*sum(f['probabilities'][str(t)]*abs(f['candidate_values'][str(t)]-f['candidate_values'][str(f['greedy'])]) for t in f['selected_tokens']) for f in forks]
    else:raise ValueError('Unknown gray-box selector')
    if not np.isfinite(scores).all():raise ValueError('Nonfinite selector input')
    return max(range(len(forks)),key=lambda i:(scores[i],-forks[i]['b']))


def hidden_state_selector(reference, candidates):
    """Local b+1 decoder state displacement; proxy, not a causal explanation.

    Caller must supply the first query AFTER consuming the candidate token,
    for the same context and prefix. Full sampled suffix states are forbidden.
    """
    r,c=np.asarray(reference,float),np.asarray(candidates,float)
    if r.ndim!=1 or c.ndim!=2 or c.shape[1:]!=r.shape or not np.isfinite(r).all() or not np.isfinite(c).all():
        raise ValueError('Matching finite local decoder states required')
    distances=np.linalg.norm(c-r,axis=1)
    return {'selected':int(np.argmax(distances)),'local_state_displacement':distances}
