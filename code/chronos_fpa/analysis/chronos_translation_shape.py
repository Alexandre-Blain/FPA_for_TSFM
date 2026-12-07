"""Offline translation/shape diagnostics with honest cross-fitted centering.

Each block is token x independent path x strictly post-fork coordinate.
The two cross-fit directions are dependent and must be averaged within source.
Distance matrices use U diagonals, not cross-products of mutually centered
blocks. Signed finite-sample energy and moment contrasts are never truncated.
"""
from __future__ import annotations

import numpy as np
from chronos_consequence_information import weights
from chronos_numerical_partitions import score


def block(x):
    x = np.asarray(x, dtype=float)
    if x.ndim != 3 or min(x.shape[:2]) < 2 or not x.shape[2] or not np.isfinite(x).all():
        raise ValueError('Finite token x path x coordinate block, >=2 tokens and paths required')
    return x


def paired(x):
    x = np.asarray(x, dtype=float)
    if x.ndim != 4 or x.shape[0] != 2:
        raise ValueError('Exactly two complete independent blocks required')
    block(x[0]); block(x[1])
    return x


def normalize(paths, context, iqr, coords):
    paths = paired(paths); context = np.asarray(context, float); coords = np.asarray(coords)
    if (context.ndim != 1 or not len(context) or not np.isfinite(context).all()
            or not np.isfinite(iqr) or iqr <= 1e-12
            or coords.ndim != 1 or not np.issubdtype(coords.dtype, np.integer)
            or not len(coords) or np.any(coords <= 0) or np.any(coords >= paths.shape[-1])
            or len(np.unique(coords)) != len(coords)):
        raise ValueError('Positive context IQR and unique strictly post-fork coordinates required')
    return (paths[..., coords] - context[-1]) / iqr


def distance_matrix(x, other=None, chunk_tokens=4):
    """Mean RMS distances, bounded row chunks; remove self pairs on U diagonal.

    Cross-block mode has no self exclusion and may be nonsymmetric. A common
    origin limits cancellation in squared-distance matrix products. Clipping
    roundoff in squared Euclidean distances does NOT clip energy estimates.
    """
    x = block(x); within = other is None; y = x if within else block(other)
    k, n, d = x.shape; j, m, e = y.shape
    if d != e or not isinstance(chunk_tokens, int) or chunk_tokens < 1:
        raise ValueError('Matched coordinates and positive integer chunk size required')
    origin = x[0, 0].copy()
    a = (x-origin).reshape(k*n, d); b = (y-origin).reshape(j*m, d)
    bb = np.einsum('ij,ij->i', b, b)
    out = np.empty((k, j))
    for start in range(0, k, chunk_tokens):
        stop = min(k, start+chunk_tokens); z = a[start*n:stop*n]
        # Within-block symmetry lets later chunks omit completed token columns.
        # Keep whole diagonal token blocks so self-exclusion remains explicit.
        first = start if within else 0
        right = b[first*m:]; right_norm = bb[first*m:]
        norm_sum = np.einsum('ij,ij->i', z, z)[:, None] + right_norm[None, :]
        ds = norm_sum - 2*z@right.T
        # Gram subtraction loses precision for identical/nearby vectors far
        # from the common origin. Recompute only cancellation-prone pairs by
        # direct subtraction, in bounded chunks; do not zero true small jumps.
        ambiguous = (norm_sum > 0) & (ds <= 8*(d+4)*np.finfo(float).eps*norm_sum)
        if within:
            ambiguous[np.arange(len(z)), np.arange(len(z))] = False
        left_ids,right_ids=np.nonzero(ambiguous)
        for offset in range(0,len(left_ids),8192):
            li=left_ids[offset:offset+8192];ri=right_ids[offset:offset+8192]
            delta=z[li]-right[ri]
            ds[li,ri]=np.einsum('ij,ij->i',delta,delta)
        np.maximum(ds, 0., out=ds); np.sqrt(ds, out=ds); ds /= np.sqrt(d)
        if within:
            ds[np.arange(len(z)), np.arange(len(z))] = 0.
        values = ds.reshape(stop-start, n, j-first, m).sum(axis=(1, 3))/(n*m)
        out[start:stop, first:] = values
        if within:
            out[stop:, start:stop] = values[:, stop-start:].T
    if within:
        out = (out+out.T)/2
        out[np.diag_indices(k)] *= n/(n-1)
    return out


def fit_transform(train, evaluate, train_ids=None, eval_ids=None, standardize=False, floor=.01):
    """Learn nuisance parameters solely on train; optional identity leak guard."""
    train = block(train); evaluate = block(evaluate)
    if train.shape[::2] != evaluate.shape[::2] or not np.isfinite(floor) or floor <= 0:
        raise ValueError('Aligned token/coordinate blocks and positive scale floor required')
    if (train_ids is None) != (eval_ids is None):
        raise ValueError('Supply both identity arrays or neither')
    if train_ids is not None:
        a = np.asarray(train_ids); b = np.asarray(eval_ids)
        if (a.shape != train.shape[:2] or b.shape != evaluate.shape[:2]
                or len(np.unique(a)) != a.size or len(np.unique(b)) != b.size
                or np.intersect1d(a, b).size):
            raise ValueError('Disjoint, unique training/evaluation draw identities required')
    mean = train.mean(1); sd = train.std(1, ddof=1)
    scale = np.maximum(sd, floor) if standardize else np.ones_like(sd)
    return (evaluate-mean[:, None, :])/scale[:, None, :], mean, sd


def energies(matrix, q, greedy, partitions):
    q = weights(q, len(matrix))
    if not isinstance(greedy, (int, np.integer)) or not 0 <= greedy < len(q):
        raise ValueError('Supported greedy index required')
    matrix = np.asarray(matrix, float)
    ed = matrix[:, greedy]+matrix[greedy, :]-np.diag(matrix)-matrix[greedy, greedy]
    full = score(matrix, q, np.arange(len(q)))
    return dict(B=full['B_full'], T=full['T'], greedy_ED=float(q@ed),
                **{'B_'+name: score(matrix, q, labels)['B_group'] for name, labels in partitions.items()})


def crossfit(x, q, greedy, partitions, standardize=False, floor=.01):
    x = paired(x); matrices = []; values = []
    for train in (0, 1):
        y, _, _ = fit_transform(x[train], x[1-train], standardize=standardize, floor=floor)
        matrix = distance_matrix(y); matrices.append(matrix)
        values.append(energies(matrix, q, greedy, partitions))
    return {key: float(np.mean([v[key] for v in values])) for key in values[0]}, matrices, values


def covariance(x):
    x = block(x); centered = x-x.mean(1, keepdims=True)
    return np.einsum('knd,kne->kde', centered, centered)/(x.shape[1]-1)


def moment_diagnostics(x, q, greedy):
    """Independent-block products remove squared sample-covariance noise.

    Denominator uses a pooled dispersion estimate, so the normalized ratio is
    descriptive; the signed unnormalized cross-products are also returned.
    """
    x = paired(x); q = weights(q, x.shape[1]); d = x.shape[-1]
    cov = np.array([covariance(a) for a in x]); var = np.diagonal(cov, axis1=-2, axis2=-1)
    delta = cov-cov[:, greedy:greedy+1]
    dv = var-var[:, greedy:greedy+1]
    frob = float(np.einsum('k,kij,kij->', q, delta[0], delta[1])/d**2)
    variance_cross = float(np.einsum('k,kh,kh->', q, dv[0], dv[1])/d)
    dispersion = float(np.einsum('k,bkh->', q, var)/(2*d))
    abs_sd = np.einsum('k,bkh->h', q, abs(np.sqrt(var)-np.sqrt(var[:, greedy:greedy+1])))/2
    result = dict(covariance_cross_frob_squared=frob, variance_cross_squared=variance_cross,
                  mean_within_variance=dispersion,
                  covariance_cross_normalized=frob/dispersion**2 if dispersion > 1e-12 else np.nan,
                  variance_cross_normalized=variance_cross/dispersion**2 if dispersion > 1e-12 else np.nan,
                  absolute_sd_difference=float(abs_sd.mean()))
    for lag in (1, 4, 8):
        if lag >= d: continue
        a = np.diagonal(delta[0], offset=lag, axis1=-2, axis2=-1)
        b = np.diagonal(delta[1], offset=lag, axis1=-2, axis2=-1)
        result['lag'+str(lag)+'_covariance_cross'] = float(np.einsum('k,kh,kh->', q, a, b)/(d-lag))
    return result, dict(covariance=cov, variance=var, absolute_sd_difference=abs_sd)


def flexible_features(jumps, context):
    """Fixed six-feature family; every column is zero when J=0."""
    j = np.asarray(jumps, float)
    c = np.asarray(context, float)
    if j.ndim != 1 or c.shape != (4,) or not np.isfinite(j).all() or not np.isfinite(c).all():
        raise ValueError('Finite jumps and four context features required')
    return np.column_stack((j, j*c[0], j*c[1], j*np.log1p(max(c[2], 0)), j*c[3], j*abs(j)))


def ridge_fit(features, responses, sample_weights, source_ids, excluded_sources=(), ridge=.01):
    """Weighted multioutput ridge, training-only RMS scaling and no intercept."""
    f = np.asarray(features, float); y = np.asarray(responses, float); w = np.asarray(sample_weights, float)
    ids = np.asarray(source_ids)
    if (f.ndim != 2 or y.ndim != 2 or len(f) != len(y) or w.shape != (len(f),)
            or ids.shape != w.shape or np.any(w <= 0) or not np.isfinite(f).all()
            or not np.isfinite(y).all() or not np.isfinite(w).all() or ridge <= 0
            or np.intersect1d(ids, np.asarray(excluded_sources)).size):
        raise ValueError('Finite aligned training data, positive weights/ridge, disjoint sources required')
    w = w/w.sum(); scale = np.maximum(np.sqrt(w@(f*f)), 1e-10); z = f/scale
    beta = np.linalg.solve((z*w[:, None]).T@z+ridge*np.eye(f.shape[1]), (z*w[:, None]).T@y)
    return dict(beta=beta, scale=scale, ridge=ridge, training_sources=np.unique(ids))


def ridge_predict(model, features):
    return (np.asarray(features, float)/model['scale'])@model['beta']


def ar_vectors(rng, shape, rho=.7, scale=None):
    """Gaussian vector draws with exact unit marginal variance and AR(1) rho."""
    z = rng.normal(size=shape); r = np.asarray(rho, float)
    if np.any(abs(r) >= 1): raise ValueError('Stationary correlation required')
    if r.ndim: r = r.reshape((1, shape[1], 1))
    for h in range(1, shape[-1]): z[..., h] = r*z[..., h-1]+np.sqrt(1-r*r)*z[..., h]
    if scale is not None: z *= np.asarray(scale)
    return z
