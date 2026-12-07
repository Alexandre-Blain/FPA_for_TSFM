"""Literal mathematical checks for saved-path translation and shape analysis."""
import numpy as np
import pytest
from chronos_translation_shape import (distance_matrix, fit_transform, crossfit,
    energies, covariance, moment_diagnostics, normalize, flexible_features,
    ridge_fit, ridge_predict, ar_vectors)
from chronos_numerical_partitions import score


def literal(x, y=None):
    within = y is None; y = x if within else y
    out = np.zeros((len(x), len(y)))
    for i, a in enumerate(x):
        for j, b in enumerate(y):
            pairs = [np.linalg.norm(u-v)/np.sqrt(len(u)) for h, u in enumerate(a)
                     for l, v in enumerate(b) if not (within and i == j and h == l)]
            out[i, j] = np.mean(pairs)
    return out


def example():
    return np.random.default_rng(42).normal(size=(2, 4, 6, 3))


def test_gram_cancellation_does_not_zero_small_distances_in_offset_cloud():
    x=np.array([[[0.,0.,0.],[1.,1.,1.]],
                [[1e7,1e7,1e7],[1e7+.01,1e7+.01,1e7+.01]]])
    actual=distance_matrix(x)
    assert actual[1,1]>0
    np.testing.assert_allclose(actual,literal(x),rtol=2e-14,atol=1e-14)


def test_gram_cancellation_duplicate_vectors_and_cross_partial_chunks():
    x=np.array([[[0.,0.],[1.,1.],[2.,2.]],
                [[1e6,1e6],[1e6,1e6],[1e6+1e-3,1e6+1e-3]],
                [[3.,4.],[5.,6.],[7.,8.]]])
    for chunks in (1,2,4):
        np.testing.assert_allclose(distance_matrix(x,chunk_tokens=chunks),literal(x),rtol=2e-14,atol=1e-14)
        np.testing.assert_allclose(distance_matrix(x,x.copy(),chunk_tokens=chunks),literal(x,x.copy()),rtol=2e-14,atol=1e-14)


def test_distance_literal_u_cross_and_self_pairs():
    x = example()
    np.testing.assert_allclose(distance_matrix(x[0]), literal(x[0]), atol=1e-14)
    np.testing.assert_allclose(distance_matrix(x[0], x[1]), literal(x[0], x[1]), atol=1e-14)
    tiny = np.array([[[0.], [2.]], [[4.], [8.]]])
    assert distance_matrix(tiny)[0, 0] == 2  # NOT biased V value 1.


@pytest.mark.parametrize('chunk',[1,3,20])
def test_triangular_chunks_match_literal_for_partial_blocks(chunk):
    rng=np.random.default_rng(92);x=rng.normal(size=(7,5,4));y=rng.normal(size=(6,3,4))
    np.testing.assert_allclose(distance_matrix(x,chunk_tokens=chunk),literal(x),atol=1e-13)
    np.testing.assert_allclose(distance_matrix(x,y,chunk_tokens=chunk),literal(x,y),atol=1e-13)


def test_common_translation_and_permutation_invariance():
    x = example(); q = np.array([.1, .2, .3, .4]); lab = np.array([0, 0, 1, 1])
    m = distance_matrix(x[0]); perm = np.array([3, 0, 2, 1])
    np.testing.assert_allclose(m, distance_matrix(x[0]+np.array([12., -3., 22.])), atol=1e-12)
    a = energies(m, q, 0, {'group': lab})
    b = energies(distance_matrix(x[0][perm]), q[perm], int(np.flatnonzero(perm == 0)[0]), {'group': lab[perm]})
    for key in a: assert a[key] == pytest.approx(b[key], abs=1e-12)
    np.testing.assert_allclose(m, m.T)


def test_energy_factors_and_exact_mixtures():
    m = np.array([[0., 2., 4.], [2., 0., 3.], [4., 3., 0.]])
    q = np.array([.2, .3, .5]); full = energies(m, q, 0, {'one': np.zeros(3, int), 'full': np.arange(3)})
    assert full['B_one'] == pytest.approx(0.)
    assert full['B_full'] == pytest.approx(full['B'])
    assert full['greedy_ED'] == pytest.approx(.3*4+.5*8)
    labels = np.array([0, 0, 1]); a = score(m, q, labels)
    assert a['loss'] == pytest.approx(.2*.3/.5*4)


def test_signed_negative_energy_is_preserved():
    # U distances can make finite B negative even with valid Euclidean samples.
    x = np.array([[[-1.], [1.]], [[-1.], [1.]]]); q = np.array([.5, .5])
    a = energies(distance_matrix(x), q, 0, {})
    assert a['B'] == pytest.approx(-.5)
    assert a['greedy_ED'] < 0


def test_crossfit_learns_only_other_block_and_before_mixing():
    x = example(); q = np.array([.1, .2, .3, .4]); lab = {'g': np.array([0, 0, 1, 1])}
    out, matrices, directions = crossfit(x, q, 0, lab)
    for b in (0, 1):
        expected = literal(x[1-b]-x[b].mean(1)[:, None, :])
        np.testing.assert_allclose(matrices[b], expected, atol=1e-12)
    assert out['B'] == pytest.approx(np.mean([d['B'] for d in directions]))
    # Arbitrary per-token translations disappear exactly, before group mixture.
    shifts = np.array([0., 10., -30., 5.])[None, :, None, None]
    shifted, _, _ = crossfit(x+shifts, q, 0, lab)
    assert shifted['B_g'] == pytest.approx(out['B_g'], abs=1e-12)


def test_disjoint_draw_identity_guard_and_training_only_sd():
    x = example(); ids = np.arange(24).reshape(4, 6)
    with pytest.raises(ValueError): fit_transform(x[0], x[1], ids, ids)
    with pytest.raises(ValueError): fit_transform(x[0], x[1], ids, None)
    y, mean, sd = fit_transform(x[0], x[1], ids, ids+24, standardize=True)
    np.testing.assert_allclose(y, (x[1]-mean[:, None])/sd[:, None])
    y2, m2, s2 = fit_transform(x[0], x[1]*100, standardize=True)
    np.testing.assert_equal(m2, mean); np.testing.assert_equal(s2, sd)


@pytest.mark.parametrize('bad', [np.zeros((1, 4, 3)), np.zeros((4, 1, 3)), np.zeros((4, 2, 0)), np.full((4, 2, 3), np.nan)])
def test_bad_blocks_rejected(bad):
    with pytest.raises(ValueError): distance_matrix(bad)


@pytest.mark.parametrize('q,lab', [([0., 1., 0., 0.], [0, 0, 1, 1]),
    ([.1, .2, .3, .3], [0, 0, 1, 1]), ([.1, .2, .3, .4], [.0, .0, 1., 1.]),
    ([.1, .2, .3, .4], [0, 0, 2, 2])])
def test_bad_q_fractional_and_empty_groups_rejected(q, lab):
    with pytest.raises(ValueError): energies(distance_matrix(example()[0]), q, 0, {'bad': np.array(lab)})


def test_scale_floor_zero_variance_and_normalization_threshold():
    x = np.ones((4, 6, 3)); y, _, sd = fit_transform(x, x, standardize=True)
    assert np.all(y == 0) and np.all(sd == 0)
    a = moment_diagnostics(np.stack((x, x)), [.1, .2, .3, .4], 0)[0]
    assert np.isnan(a['covariance_cross_normalized'])
    for iqr in (0., 1e-13, np.nan):
        with pytest.raises(ValueError): normalize(example(), np.arange(8.), iqr, np.array([1, 2]))
    for coords in (np.array([0, 1]), np.array([1., 2.]), np.array([1, 1])):
        with pytest.raises(ValueError): normalize(example(), np.arange(8.), 1., coords)
    with pytest.raises(ValueError): crossfit(example()[:1], [.1, .2, .3, .4], 0, {})


def test_covariance_cross_product_literal_signed():
    x = example(); q = np.array([.1, .2, .3, .4]); c = np.array([covariance(a) for a in x])
    for b in (0, 1):
        for i in range(4): np.testing.assert_allclose(c[b, i], np.cov(x[b, i].T), atol=1e-14)
    expected = sum(q[i]*np.sum((c[0, i]-c[0, 0])*(c[1, i]-c[1, 0])) for i in range(4))/9
    assert moment_diagnostics(x, q, 0)[0]['covariance_cross_frob_squared'] == pytest.approx(expected)
    a=np.array([[[-1.], [1.]], [[-2.], [2.]]])
    reversal=np.stack((a,a[::-1]))
    assert moment_diagnostics(reversal,[.5,.5],0)[0]['covariance_cross_frob_squared'] < 0


def test_studentization_location_scale_equivariance_and_floor_boundary():
    x=example();q=np.array([.1,.2,.3,.4]);labels={'two':np.array([0,0,1,1])}
    scales=np.array([[1.,2.,3.],[2.,1.,.5],[1.,.5,2.],[3.,1.,2.]])
    shifted=x*scales[None,:,None,:]+np.arange(4)[None,:,None,None]*10
    a=crossfit(x,q,0,labels,standardize=True)[0]
    b=crossfit(shifted,q,0,labels,standardize=True)[0]
    assert a['B']==pytest.approx(b['B'],abs=1e-12)
    tiny=x*1e-5
    clamped=crossfit(tiny,q,0,labels,standardize=True)[0]
    assert abs(clamped['B'])<abs(a['B'])/100


def test_flexible_zero_jump_and_heldout_source_guard():
    j = np.array([0., 1., -1., 2.]); f = flexible_features(j, [0.4, .2, .5, -.1])
    w = np.ones(4)/4; y = j[:, None]*np.array([[2., 4.]])
    with pytest.raises(ValueError): ridge_fit(f, y, w, ['a']*4, ['a'])
    model = ridge_fit(f, y, w, ['a']*4, ['b'])
    assert np.all(ridge_predict(model, f)[0] == 0)
    expected = np.linalg.solve((f/model['scale']).T@(f/model['scale'])/4+.01*np.eye(6),
                               (f/model['scale']).T@y/4)
    np.testing.assert_allclose(model['beta'], expected, atol=1e-12)


def test_synthetic_translation_scale_covariance_at_equal_margins():
    rng = np.random.default_rng(9); x = ar_vectors(rng, (2, 4, 300, 6), rho=.7)
    q = np.ones(4)/4; labels = {'two': np.array([0, 0, 1, 1])}
    a = crossfit(x, q, 0, labels)[0]
    b = crossfit(x+np.arange(4)[None, :, None, None]*12, q, 0, labels)[0]
    assert a['B'] == pytest.approx(b['B'], abs=1e-12)
    scale = x*np.array([1., 1., 2., 2.])[None, :, None, None]
    assert crossfit(scale, q, 0, labels)[0]['B'] > a['B']+.01
    cov = ar_vectors(rng, (2, 4, 500, 6), rho=np.array([.7, .7, -.7, -.7]))
    assert moment_diagnostics(cov, q, 0)[0]['covariance_cross_frob_squared'] > .1
    assert moment_diagnostics(cov, q, 0)[0]['variance_cross_squared'] < .05
