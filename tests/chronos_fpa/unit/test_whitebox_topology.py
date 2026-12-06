import numpy as np
import pytest
from chronos_whitebox_topology import (pair_distances, rips_barcodes, mst_lengths,
    cloud_descriptors, fixed_ridge, q50_numpy, numeric_w1_and_js, layer_product_metric)


def test_square_has_one_known_loop_and_three_known_merges():
    x = np.array([[0, 0], [1, 0], [1, 1], [0, 1]])
    bars = rips_barcodes(pair_distances(x))
    np.testing.assert_allclose(bars[0], [[0, 1]] * 3)
    np.testing.assert_allclose(bars[1], [[1, np.sqrt(2)]])


def test_line_and_triangle_have_no_positive_lifetime_loop():
    for x in (np.arange(5)[:, None], np.array([[0, 0], [1, 0], [.5, np.sqrt(.75)]])):
        assert rips_barcodes(pair_distances(x))[1].shape == (0, 2)


def test_h0_matches_independent_kruskal_for_distinct_clouds():
    rng = np.random.default_rng(42)
    for n in range(3, 10):
        d = pair_distances(rng.normal(size=(n, 4)))
        np.testing.assert_allclose(np.sort(rips_barcodes(d)[0][:, 1]), mst_lengths(d))


def test_barcodes_invariant_to_order_rigid_motion_and_scale_covariant():
    x = np.random.default_rng(3).normal(size=(7, 3))
    q, _ = np.linalg.qr(np.random.default_rng(4).normal(size=(3, 3)))
    a = rips_barcodes(pair_distances(x))
    b = rips_barcodes(pair_distances(3 * x[::-1] @ q + 20))
    for k in (0, 1):
        np.testing.assert_allclose(b[k], 3 * a[k], atol=1e-12)


def test_deletion_uses_common_scale_and_candidate_not_global_features():
    x = np.array([[1., 1], [2, 1], [2, 2], [1, 2], [9, 8]])
    a, _ = cloud_descriptors(x, 0)
    b, _ = cloud_descriptors(4 * x, 0)
    for i in range(len(x)):
        for key in ('h0_delete_total', 'h1_delete_total', 'neighbor_1', 'relative_l2', 'unit_chord', 'norm_ratio'):
            assert a[i][key] == pytest.approx(b[i][key])
    assert a[4]['h0_delete_total'] > a[1]['h0_delete_total']


def test_duplicate_points_ties_and_size_guard():
    d = pair_distances([[0, 0], [0, 0], [1, 0]])
    np.testing.assert_array_equal(rips_barcodes(d)[0], [[0, 1]])
    with pytest.raises(ValueError):
        rips_barcodes(np.zeros((13, 13)))
    with pytest.raises(ValueError):
        rips_barcodes([[0, 1], [2, 0]])


def test_q50_mask_and_cutoff_ties_preserved():
    logits = np.arange(102, dtype=float)
    logits[:2] = 10000
    logits[51:53] = 52
    p = q50_numpy(logits)
    assert p[:2].sum() == 0
    assert np.count_nonzero(p) == 51
    assert p[51] == p[52]
    assert p.sum() == pytest.approx(1.)


def test_numeric_w1_known_shift_and_js_disjoint():
    w, js = numeric_w1_and_js([1., 0, 0], [0., 0, 1], .25)
    assert w == pytest.approx(.5)
    assert js == pytest.approx(np.log(2))
    # Distinct output IDs can decode to the same numerical center.
    w, _ = numeric_w1_and_js([1., 0, 0], [0., 1, 0], [0., 0, 2])
    assert w == 0


def test_ridge_training_only_and_zero_feature_does_not_change_fit():
    x = np.array([[0., 1], [1, 1], [2, 1]])
    test = np.array([[10., 1], [20, 1]])
    p, fit = fixed_ridge(x, [0, 2, 4], test)
    other, fit2 = fixed_ridge(x, [0, 2, 4], test + 100)
    assert fit == fit2
    assert fit['mean'] == [1., 1.]
    extra, _ = fixed_ridge(np.c_[x, np.zeros(3)], [0, 2, 4], np.c_[test, np.zeros(2)])
    np.testing.assert_allclose(p, extra)
    assert not np.array_equal(p, other)


def test_layer_metric_does_not_require_cross_layer_coordinate_alignment():
    rng = np.random.default_rng(108)
    x = rng.normal(size=(5, 4, 3))
    original, scales = layer_product_metric(x)
    transformed = x.copy()
    for l in range(4):
        q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        transformed[:, l] = (l + 2) * x[:, l] @ q + rng.normal(size=3)
    changed, new_scales = layer_product_metric(transformed)
    np.testing.assert_allclose(original, changed, atol=1e-12)
    np.testing.assert_allclose(new_scales, scales * np.arange(2, 6), atol=1e-12)
    np.testing.assert_array_equal(np.diag(original), np.zeros(5))
    for i in range(5):
        assert np.all(original <= original[:, i, None] + original[i, None, :] + 1e-12)


def test_layer_metric_rejects_unidentifiable_zero_scale_layer():
    with pytest.raises(ValueError, match='positive cloud scale'):
        layer_product_metric(np.zeros((5, 4, 3)))
