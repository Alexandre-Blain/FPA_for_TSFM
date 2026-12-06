"""Binary-event stratification diagnostics; no model or observed targets.

Classical iid-within-stratum formulae. Signed unbiased estimates are retained.
Cost formulae use continuous allocations and locally linear measured costs;
they do not guarantee finite-batch implementation performance.
"""
from __future__ import annotations

import numpy as np
import math


def binary_components(successes, counts, weights):
    k, n, w = map(lambda x: np.asarray(x, dtype=float), (successes, counts, weights))
    if k.shape != n.shape or k.shape != w.shape or k.ndim != 1 or not len(k):
        raise ValueError('Equal nonempty one-dimensional arrays required')
    if not np.isfinite(np.r_[k, n, w]).all() or (n < 2).any() or (k < 0).any() or (k > n).any() or (w <= 0).any() or not np.isclose(w.sum(), 1, atol=1e-12, rtol=0):
        raise ValueError('Invalid binary strata')
    ph = k / n
    s2 = ph * (1 - ph) * n / (n - 1)
    p = w @ ph
    between_plugin = w @ (ph - p)**2
    bias = (w * (1 - w)) @ (s2 / n)
    within = w @ s2
    between = between_plugin - bias
    total = p * (1 - p) + (w*w) @ (s2 / n)
    return dict(p=p, conditional_probability=ph, conditional_variance=s2,
                within=within, between=between, between_plugin=between_plugin,
                between_bias=bias, total=total,
                estimator_variance=(w*w) @ (s2/n))


def cost_potential(probabilities, weights, costs, natural_cost, budget,
                   overhead=0., natural_overhead=0.):
    """Last axis is strata; leading axes may be uncertainty draws.

    Optimal n_s = (B-h) w_s sqrt(v_s/c_s) / sum w_s sqrt(v_s c_s).
    Oracle variances are known without acquisition cost only for this bound.
    """
    p, w, c = map(lambda x: np.asarray(x, dtype=float), (probabilities, weights, costs))
    if p.shape[-1] != len(w) or c.shape != w.shape or (c <= 0).any() or not np.isfinite(c).all() or (p < 0).any() or (p > 1).any() or not np.isfinite(p).all() or (w <= 0).any() or not np.isclose(w.sum(), 1, atol=1e-12, rtol=0):
        raise ValueError('Invalid probabilities, weights or costs')
    if not np.isfinite([natural_cost, budget, overhead, natural_overhead]).all() or natural_cost <= 0 or min(overhead, natural_overhead) < 0 or budget <= max(overhead, natural_overhead):
        raise ValueError('Positive available budget required')
    v = p * (1-p)
    mu = p @ w
    total = mu * (1-mu)
    within = v @ w
    vmc = total * natural_cost / (budget-natural_overhead)
    vprop = within * (w @ c) / (budget-overhead)
    voracle = (np.sqrt(v*c) @ w)**2 / (budget-overhead)
    def divide(a, b):
        return np.divide(a, b, out=np.full(np.broadcast_shapes(np.shape(a), np.shape(b)), np.nan), where=b > 0)
    return dict(mc_variance=vmc, proportional_variance=vprop,
                oracle_variance=voracle, ideal_path_variance_ratio=divide(within, total),
                proportional_RMSE_ratio=np.sqrt(divide(vprop, vmc)),
                oracle_RMSE_ratio=np.sqrt(divide(voracle, vmc)),
                between=total-within, within=within, total=total)


def estimator_variance(weights, variances, counts):
    w, v, n = map(lambda x: np.asarray(x, float), (weights, variances, counts))
    if w.shape != v.shape or w.shape != n.shape or (n <= 0).any() or (v < 0).any() or not np.isfinite(np.r_[w, v, n]).all():
        raise ValueError('Finite positive counts and nonnegative variances required')
    return float(np.sum(w*w*v/n))


def shared_reference_delta_variance(p_a, p_b, reference_variance):
    """Conditional on production: random reference contribution to MSE delta.

    (a-r)^2-(b-r)^2 = a^2-b^2-2(a-b)r. Reference r^2 cancels.
    """
    return 4 * (np.asarray(p_a)-np.asarray(p_b))**2 * reference_variance


def clopper_pearson(successes, count, alpha=.05):
    """Two-sided exact binomial interval by stable CDF inversion, no SciPy.

    Individual coverage only; this does not supply simultaneous bounds across
    all sources/events/strata. Counts are independent whole-path event draws.
    """
    k,n=int(successes),int(count)
    if k!=successes or n!=count or n<1 or k<0 or k>n or not 0<alpha<1:
        raise ValueError('Valid integer binomial count required')
    def invert(j,target):
        z=np.arange(j+1,dtype=float)
        coefficients=np.array([math.lgamma(n+1)-math.lgamma(int(x)+1)-math.lgamma(n-int(x)+1) for x in z])
        left,right=0.,1.
        for _ in range(55):
            p=(left+right)/2
            terms=coefficients+z*math.log(p)+(n-z)*math.log1p(-p)
            maximum=float(terms.max())
            cdf=math.exp(maximum)*np.exp(terms-maximum).sum()
            if cdf>target:left=p
            else:right=p
        return (left+right)/2
    return (0. if k==0 else invert(k-1,1-alpha/2),
            1. if k==n else invert(k,alpha/2))
