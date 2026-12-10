"""Finite-pilot diagnostics for independent two-block natural revelation.

No model calls are made here. Arrays have shape [outer pair, block, arm, draw].
Suffix draws share a natural prefix and are not independent outer units.
Signed variance-component estimates are retained, never silently truncated.
"""
from __future__ import annotations

import math
from collections.abc import Mapping

import numpy as np


def _checked(values):
    x = np.asarray(values, dtype=float)
    if (x.ndim != 4 or x.shape[1:3] != (2, 2) or x.shape[0] < 2
            or x.shape[3] < 2 or not np.isfinite(x).all()):
        raise ValueError('Finite [R>=2, two independent blocks, two arms, n>=2] required')
    return x


def _components(x):
    n = x.shape[-1]
    differences = x.mean(axis=-1)[:, :, 0] - x.mean(axis=-1)[:, :, 1]
    # Each block estimates Var(mean(A)-mean(B) | A/B prefixes).
    variance = x.var(axis=-1, ddof=1).sum(axis=-1) / n
    d0, d1 = differences.T
    v0, v1 = variance.T
    contribution = d0*d1/2
    noise = (v0*d1*d1 + v1*d0*d0 - v0*v1)/4
    return differences, variance, contribution, noise


def _mean_se(values):
    return float(np.sqrt(np.var(values, ddof=1)/len(values)))


def _summarize(x):
    r, _, _, n = x.shape
    differences, v, h, noise = _components(x)
    d0, d1 = differences.T
    v0, v1 = v.T
    point = float(h.mean())
    total = float(h.var(ddof=1))
    inner = float(noise.mean())
    component_c = total-inner
    component_a = float(n*n*np.mean(v0*v1)/4)
    component_b = float(n*np.mean(v0*d1*d1 + v1*d0*d0 - 2*v0*v1)/4)
    reconstructed = component_c + component_b/n + component_a/(n*n)
    # Each pair contributes two independent natural prefixes, each with 2n
    # suffixes. ANOVA reuses these data and is correlated with the cross-product.
    groups = x.transpose(0, 2, 1, 3).reshape(2*r, 2*n)
    group_within = groups.var(axis=-1, ddof=1)
    anova = float(groups.mean(axis=-1).var(ddof=1)-group_within.mean()/(2*n))
    # Keep uncertainty at R outer pairs even for the within-variance diagnostic.
    within_units = x.var(axis=-1, ddof=1).mean(axis=(1, 2))
    valid = (point > 0 and component_c >= 0 and component_b >= 0
             and component_a >= 0)
    extrapolations = []
    if valid:
        for candidate_n in (1, 4, 16, 32):
            variance = component_c + component_b/candidate_n + component_a/candidate_n**2
            extrapolations.append({
                'inner_draws_per_block_arm': candidate_n,
                'outer_unit_variance_plugin': float(variance),
                'relative_SE_at_observed_R': float(np.sqrt(variance/r)/point),
                'outer_pairs_for_25pct_SE_plugin': int(math.ceil(variance/(.25*point)**2)),
                'outer_pairs_for_50pct_SE_plugin': int(math.ceil(variance/(.5*point)**2)),
                'decoded_positions_per_outer_pair_H32_t8': 16+96*candidate_n,
            })
    out = {
        'estimand': 'D_0:8 = Var(E[fixed full-horizon loss | first 8 natural tokens])',
        'outer_pairs': r, 'natural_prefix_groups': 2*r,
        'independent_blocks_per_arm': 2, 'suffixes_per_block_arm': n,
        'conditional_suffix_paths': int(x.size),
        'D_cross_product': point,
        'outer_unit_sample_variance': total,
        'MC_SE_descriptive': float(np.sqrt(total/r)),
        'relative_MC_SE_descriptive': float(np.sqrt(total/r)/point) if point > 0 else None,
        'conditional_inner_noise_unbiased': inner,
        'conditional_inner_noise_mean_SE_descriptive': _mean_se(noise),
        'outer_signal_variance_C_signed': float(component_c),
        'n_variance_coefficient_A': component_a,
        'n_variance_coefficient_B_signed': component_b,
        'n_variance_reconstruction': float(reconstructed),
        'n_variance_reconstruction_residual': float(reconstructed-total),
        'conditional_noise_fraction_signed': float(inner/total) if total > 0 else None,
        'negative_contribution_fraction': float(np.mean(h < 0)),
        'negative_noise_estimate_fraction': float(np.mean(noise < 0)),
        'V8_within_variance': float(within_units.mean()),
        'V8_mean_SE_clustered_by_outer_pair': _mean_se(within_units),
        'total_variance_D_plus_V8_signed': float(point+within_units.mean()),
        'anova_alternative': {
            'D': anova, 'natural_prefix_groups': 2*r, 'suffixes_per_group': 2*n,
            'V8': float(group_within.mean()),
            'total_variance_D_plus_V8_signed': float(anova+group_within.mean()),
            'scope': 'Alternative estimator on the same samples; correlated, not independent validation',
        },
        'n_extrapolation_components_valid': bool(valid),
        'n_extrapolation': extrapolations,
        'n_extrapolation_scope': (
            'Exploratory plug-in only; uncertain components and mean estimated from this one context. '
            'No precision guarantee or automatic run extension. n=1 is a predicted estimator variance, '
            'not a variance-component analysis from one inner draw.'),
        'uncertainty_scope': (
            'R independent outer pairs, conditional suffix clusters retained. Standard errors are '
            'descriptive finite-pilot estimates; no calibrated normal confidence interval claimed.'),
        'unit_rows': [dict(outer_pair=i, difference_block0=float(d0[i]), difference_block1=float(d1[i]),
                           variance_difference_block0=float(v0[i]), variance_difference_block1=float(v1[i]),
                           contribution=float(h[i]), conditional_noise_signed=float(noise[i]),
                           V8_within_variance=float(within_units[i])) for i in range(r)],
    }
    return out


def summarize_losses(z, pieces=None, *, horizon=32, split=8):
    """Return JSON-safe diagnostics without treating suffixes as outer replicates.

    Optional ``pieces`` is ``{'prefix': J, 'suffix': S}``, with both pieces
    normalized by the SAME fixed full horizon and J+S=z for every path. The
    remaining-suffix average is exported separately and changes the estimand.
    """
    x = _checked(z)
    result = _summarize(x)
    if pieces is None:
        return result
    if not isinstance(pieces, Mapping) or set(pieces) != {'prefix', 'suffix'}:
        raise ValueError('pieces must contain exactly prefix and suffix with common full-horizon normalization')
    if not 0 < split < horizon:
        raise ValueError('Require 0 < split < horizon')
    prefix, suffix = (_checked(pieces[k]) for k in ('prefix', 'suffix'))
    if prefix.shape != x.shape or suffix.shape != x.shape:
        raise ValueError('Component shapes must match full losses')
    if not np.allclose(prefix+suffix, x, rtol=2e-12, atol=2e-12):
        raise ValueError('Fixed-horizon prefix and suffix losses must sum to full loss')
    # The revealed prefix is fixed within each arm across both blocks/draws.
    if not np.allclose(prefix, prefix[:, :1, :, :1], rtol=2e-12, atol=2e-12):
        raise ValueError('Revealed-prefix loss changed among suffix continuations')
    dj, _, hj, _ = _components(prefix)
    ds, _, hs, _ = _components(suffix)
    _, _, full, _ = _components(x)
    cross = (dj[:, 0]*ds[:, 1]+ds[:, 0]*dj[:, 1])/2
    residual = full-hj-hs-cross
    factor = horizon/(horizon-split)
    result['coordinate_decomposition'] = {
        'horizon': int(horizon), 'revealed_positions': int(split),
        'all_primary_pieces_use_full_horizon_denominator': True,
        'D_prefix': float(hj.mean()), 'D_strict_suffix': float(hs.mean()),
        'twice_prefix_suffix_covariance': float(cross.mean()),
        'cross_term_MC_SE_descriptive': _mean_se(cross),
        'max_unit_identity_residual': float(np.max(np.abs(residual))),
        'prefix_conditional_variance_max': float(np.max(prefix.var(axis=-1, ddof=1))),
        'suffix_remaining_average_separate_estimand': {
            'loss_multiplier': float(factor), 'D_multiplier': float(factor**2),
            'D': float(hs.mean()*factor**2),
            'scope': 'Loss averaged over remaining positions, not the fixed-outcome martingale profile',
        },
    }
    for row, j, s, c, e in zip(result['unit_rows'], hj, hs, cross, residual):
        row.update(prefix_contribution=float(j), strict_suffix_contribution=float(s),
                   twice_prefix_suffix_cross_contribution=float(c), identity_residual=float(e))
    return result
