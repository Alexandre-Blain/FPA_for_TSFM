import itertools
import json

import numpy as np
import pytest

from chronos_sequential_pilot_analysis import summarize_losses


def test_literal_cross_noise_and_variance_components_use_outer_pairs():
    z = np.arange(4*2*2*4, dtype=float).reshape(4, 2, 2, 4)/17
    z[1, 1, 0] += 2
    z[2, 0, 1] -= 3
    result = summarize_losses(z)
    means = z.mean(-1)
    d0, d1 = (means[:, :, 0]-means[:, :, 1]).T
    v0, v1 = (np.var(z, axis=-1, ddof=1).sum(-1)/4).T
    h = d0*d1/2
    noise = (v0*d1*d1+v1*d0*d0-v0*v1)/4
    assert result['D_cross_product'] == pytest.approx(h.mean())
    assert result['conditional_inner_noise_unbiased'] == pytest.approx(noise.mean())
    assert result['MC_SE_descriptive'] == pytest.approx(np.sqrt(h.var(ddof=1)/4))
    assert result['conditional_suffix_paths'] == 64
    assert result['outer_pairs'] == 4
    assert result['n_variance_reconstruction'] == pytest.approx(h.var(ddof=1))
    groups = np.stack([z[r, :, a].reshape(-1) for r in range(4) for a in range(2)])
    literal = np.var(groups.mean(-1), ddof=1)-np.var(groups, axis=-1, ddof=1).mean()/8
    assert result['anova_alternative']['D'] == pytest.approx(literal)
    json.dumps(result, allow_nan=False)


def test_noise_formula_unbiased_by_exhaustive_independent_rademacher_draws():
    # Enumerates ALL 2^8 observations, not a random Monte Carlo control.
    z = np.asarray(list(itertools.product((-1., 1.), repeat=8))).reshape(-1, 2, 2, 2)
    z[:, :, 0] = 3+2*z[:, :, 0]
    # Delta=3, sigma_A²=4, sigma_B²=1; each block-difference variance=5/2.
    result = summarize_losses(z)
    exact_conditional_variance = ((5/2)**2+2*(5/2)*3**2)/4
    assert result['D_cross_product'] == pytest.approx(3**2/2)
    assert result['conditional_inner_noise_unbiased'] == pytest.approx(exact_conditional_variance)
    # Population variance across the complete enumeration equals the formula;
    # the routine deliberately exports ddof=1 for a sampled real pilot.
    assert np.var([row['contribution'] for row in result['unit_rows']]) == pytest.approx(exact_conditional_variance)
    assert result['n_variance_coefficient_A'] == pytest.approx(5**2/4)
    assert result['n_variance_coefficient_B_signed'] == pytest.approx(5*3**2/2)


def test_negative_component_retained_and_no_optimistic_sizing():
    z = np.zeros((3, 2, 2, 4))
    z[:, 0, 0] = 1
    z[:, 1, 0] = -1
    result = summarize_losses(z)
    assert result['D_cross_product'] == -.5
    assert result['negative_contribution_fraction'] == 1
    assert result['n_extrapolation'] == []
    assert result['relative_MC_SE_descriptive'] is None
    zero = summarize_losses(np.ones((3, 2, 2, 4)))
    assert zero['D_cross_product'] == 0
    assert zero['MC_SE_descriptive'] == 0
    assert zero['conditional_noise_fraction_signed'] is None


def test_valid_sizing_costs_and_exact_coordinate_identity():
    prefix = np.zeros((4, 2, 2, 4))
    prefix[:, :, 0] = np.arange(1., 5.)[:, None, None]
    suffix = prefix*(-.5)
    result = summarize_losses(prefix+suffix, {'prefix': prefix, 'suffix': suffix})
    part = result['coordinate_decomposition']
    assert part['D_prefix'] == pytest.approx(np.mean(np.arange(1., 5.)**2)/2)
    assert part['twice_prefix_suffix_covariance'] < 0
    assert (part['D_prefix']+part['D_strict_suffix']+part['twice_prefix_suffix_covariance']) == pytest.approx(result['D_cross_product'])
    assert part['max_unit_identity_residual'] < 1e-14
    assert part['suffix_remaining_average_separate_estimand']['D_multiplier'] == pytest.approx((32/24)**2)
    assert [row['inner_draws_per_block_arm'] for row in result['n_extrapolation']] == [1, 4, 16, 32]
    assert result['n_extrapolation'][1]['decoded_positions_per_outer_pair_H32_t8'] == 400
    assert result['n_extrapolation'][1]['outer_unit_variance_plugin'] == pytest.approx(result['outer_unit_sample_variance'])
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize('bad', [np.zeros((2, 2, 4)), np.zeros((1, 2, 2, 4)), np.zeros((2, 2, 2, 1)), np.full((2, 2, 2, 4), np.nan)])
def test_reject_invalid_geometry_or_nonfinite(bad):
    with pytest.raises(ValueError):
        summarize_losses(bad)


def test_reject_changed_prefix_or_inconsistent_component_normalization():
    z = np.ones((2, 2, 2, 4))
    p = z*.25
    p[0, 1, 0, 0] += .1
    with pytest.raises(ValueError, match='Revealed-prefix'):
        summarize_losses(z, {'prefix': p, 'suffix': z-p})
    with pytest.raises(ValueError, match='sum'):
        summarize_losses(z, {'prefix': z*.2, 'suffix': z*.9})
