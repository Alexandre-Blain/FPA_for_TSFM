"""Task-unit conditional loss estimators and small raw-risk calibrators.

No observed futures or model I/O enter these feature functions. Signed
between-group estimates are preserved. Passive HT uses all declared strata,
including unobserved ones, rather than silently changing the mixture target.
"""
from __future__ import annotations

import numpy as np
from chronos_methodological import probability_weights, ranking_metrics


def labels_checked(labels, size, groups):
    a = np.asarray(labels)
    if a.shape != (size,) or not np.issubdtype(a.dtype, np.integer):
        raise ValueError('One integer group label per path required')
    if (a < 0).any() or (a >= groups).any():
        raise ValueError('Group label outside exhaustive support')
    return a.astype(np.int64, copy=False)


def functional_loss(paths, forecast, denominator, start=0):
    a, f = np.asarray(paths, float), np.asarray(forecast, float)
    if a.ndim != 2 or f.shape != (a.shape[1],) or not np.isfinite(a).all() or not np.isfinite(f).all():
        raise ValueError('Finite paths and fixed matching forecast required')
    if not np.isfinite(denominator) or denominator <= 1e-12 or not 0 <= start < a.shape[1]:
        raise ValueError('Positive context-only denominator and valid suffix required')
    return np.mean(abs(a[:, start:] - f[start:]), axis=1) / denominator


def cross_between(ma,mb,q):
    """Stable weighted cross covariance; large common levels cancel first."""
    a=np.asarray(ma,float);b=np.asarray(mb,float)
    a=a-a[0];b=b-b[0]
    return float(q@(a*b)-(q@a)*(q@b))


def conditional_loss_components(blocks, masses):
    """Independent A/B within each exact mixture group; fixed common forecast."""
    q = probability_weights(masses, len(blocks))
    pairs = [[np.asarray(z, float) for z in pair] for pair in blocks]
    if any(len(pair) != 2 or any(z.ndim != 1 or len(z) < 2 or not np.isfinite(z).all() for z in pair) for pair in pairs):
        raise ValueError('Two independent finite blocks, N>=2 in every group')
    ma = np.array([a.mean() for a, _ in pairs]); mb = np.array([b.mean() for _, b in pairs])
    rg = (ma + mb) / 2; ra, rb = float(q @ ma), float(q @ mb)
    between = cross_between(ma,mb,q)
    within = float(sum(w * np.concatenate(pair).var(ddof=1) for w, pair in zip(q, pairs)))
    total = between + within
    # Equal A/B group counts are required for the simple pooled precision.
    if any(len(a) != len(b) for a, b in pairs):
        raise ValueError('Frozen equal A/B group counts required')
    variance_r = float(sum(w*w*np.concatenate(pair).var(ddof=1)/sum(map(len,pair)) for w,pair in zip(q,pairs)))
    return dict(r_q=(ra+rb)/2, between=between, within=within, total=total,
                S_loss=between/total if total > 1e-12 else np.nan,
                r_q_SE=np.sqrt(variance_r), r_g=rg, r_g_A=ma, r_g_B=mb,
                counts_A=np.array([len(a) for a,_ in pairs]), counts_B=np.array([len(b) for _,b in pairs]))


def passive_loss_components(values_a, labels_a, values_b, labels_b, masses):
    """HT group means from independent natural blocks, even with missing groups.

    m_g^HT = mean(1{G=g} Z/q_g); weighted sum equals the natural mean.
    Independent-block products unbiasedly estimate population between variance.
    Zero contribution when a stratum is absent is an HT random estimate, not
    a statement that its conditional mean is zero. Counts are always exported.
    """
    q = probability_weights(masses, len(masses))
    a, b = np.asarray(values_a, float), np.asarray(values_b, float)
    if any(z.ndim != 1 or len(z) < 2 or not np.isfinite(z).all() for z in (a,b)):
        raise ValueError('Independent finite natural blocks N>=2 required')
    la, lb = labels_checked(labels_a,len(a),len(q)), labels_checked(labels_b,len(b),len(q))
    ca, cb = np.bincount(la,minlength=len(q)), np.bincount(lb,minlength=len(q))
    ma = np.bincount(la,weights=a,minlength=len(q))/(len(a)*q)
    mb = np.bincount(lb,weights=b,minlength=len(q))/(len(b)*q)
    ra, rb = float(a.mean()), float(b.mean())
    between = cross_between(ma,mb,q)
    total = float(np.concatenate([a,b]).var(ddof=1))
    return dict(r_q=(ra+rb)/2,between=between,total=total,within=total-between,
                S_loss=between/total if total>1e-12 else np.nan,
                r_g_HT=(ma+mb)/2,counts_A=ca,counts_B=cb,
                missing_groups_A=int((ca==0).sum()),missing_groups_B=int((cb==0).sum()),
                missing_mass_A=float(q[ca==0].sum()),missing_mass_B=float(q[cb==0].sum()))


def robust_design(x, state=None):
    a = np.asarray(x,float)
    if a.ndim != 2 or np.isinf(a).any():
        raise ValueError('Feature matrix without infinities required')
    missing = np.isnan(a)
    if state is None:
        median=np.array([np.median(a[~missing[:,j],j]) if (~missing[:,j]).any() else 0. for j in range(a.shape[1])])
        fill=np.where(missing,median,a)
        scale=np.subtract(*np.percentile(fill,[75,25],axis=0))
        scale=np.where(scale>1e-12,scale,np.where(fill.std(0)>1e-12,fill.std(0),1.))
        state=dict(median=median.tolist(),scale=scale.tolist(),clip_z=8.)
    median,scale=np.asarray(state['median']),np.asarray(state['scale'])
    if a.shape[1]!=len(median):raise ValueError('Feature dimension changed')
    z=np.clip((np.where(missing,median,a)-median)/scale,-state['clip_z'],state['clip_z'])
    return np.column_stack([z,missing.astype(float)]),state


def predict_risk(model, x):
    z,_=robust_design(x,model['preprocessing'])
    raw=model['intercept']+(z-np.asarray(model['zmean']))@np.asarray(model['coefficient'])
    return np.maximum(raw,0.),raw


def fit_raw_risk(x_train,y_train,x_validation,y_validation,alphas=(.1,1.,10.,100.)):
    """Raw-loss squared error, train-only preprocessing, validation-only lambda.

    The nonnegative prediction rule and z-bound8 are fixed before validation.
    Test targets cannot be supplied to this fitting interface.
    """
    xt,xv=np.asarray(x_train,float),np.asarray(x_validation,float)
    yt,yv=np.asarray(y_train,float),np.asarray(y_validation,float)
    if min(len(xt),len(xv))<2 or yt.shape!=(len(xt),) or yv.shape!=(len(xv),) or not np.isfinite(yt).all() or not np.isfinite(yv).all() or min(yt.min(),yv.min())<0:
        raise ValueError('Finite nonnegative train/validation raw losses required')
    grid=np.asarray(alphas,float)
    if grid.ndim!=1 or not len(grid) or not np.isfinite(grid).all() or (grid<=0).any():raise ValueError('Positive fixed ridge grid required')
    z,state=robust_design(xt);zv,_=robust_design(xv,state);zm=z.mean(0);z=z-zm;zv=zv-zm
    center=float(yt.mean());gram=z.T@z;rhs=z.T@(yt-center);candidates=[]
    for alpha in grid:
        coef=np.linalg.solve(gram+alpha*np.eye(gram.shape[0]),rhs)
        prediction=np.maximum(center+zv@coef,0.)
        candidates.append((float(np.mean((prediction-yv)**2)),-float(alpha),coef))
    mse,na,coef=min(candidates,key=lambda v:(v[0],v[1]))
    return dict(preprocessing=state,zmean=zm.tolist(),intercept=center,coefficient=coef.tolist(),alpha=-na,
                validation_raw_MSE=mse,feature_count=xt.shape[1],design_columns=z.shape[1],target='raw_MASE',
                grid=[dict(alpha=-a,validation_raw_MSE=m) for m,a,_ in candidates])


def development_cdf(reference, values):
    """Inductive train empirical CDF, mid-distribution ties, endpoints0/1."""
    a=np.sort(np.asarray(reference,float));x=np.asarray(values,float)
    if not len(a) or not np.isfinite(a).all() or not np.isfinite(x).all():raise ValueError('Finite CDF reference and scores required')
    return (np.searchsorted(a,x,'left')+np.searchsorted(a,x,'right'))/(2*len(a))


def fixed_dataset_bootstrap(a,b,loss,datasets,seed=2026120701,repeats=1999):
    a,b,y=np.asarray(a,float),np.asarray(b,float),np.asarray(loss,float);g=np.asarray(datasets)
    rng=np.random.default_rng(seed);strata=[np.flatnonzero(g==s) for s in np.unique(g)];rows=[]
    for _ in range(repeats):
        ix=np.concatenate([rng.choice(s,len(s),replace=True) for s in strata])
        left,right=ranking_metrics(a[ix],y[ix]),ranking_metrics(b[ix],y[ix])
        rows.append([left['AURC']-right['AURC'],left['NEAURC']-right['NEAURC']])
    values=np.asarray(rows)
    return dict(delta_AURC_CI95=np.quantile(values[:,0],[.025,.975]).tolist(),
                delta_NEAURC_CI95=np.nanquantile(values[:,1],[.025,.975]).tolist(),
                replicates=repeats,seed=seed,bootstrap='original IDs within each fixed dataset; fitted models held fixed; channel dependence unresolved')
