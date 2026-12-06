import numpy as np
import pytest

from chronos_temporal_propagation import (temporal_supports, context_phi,
    checked_groups, compare_block, prediction, selected_candidate,
    permutation_statistics, intersection_holm, paired_bootstrap)
from chronos_offline_precision import permutation_distances


def arrays(branch=4,jump=2.,response=None):
    r=np.zeros((20,32));a=r.copy();n=r.copy();a[:,branch]=jump
    coords=np.arange(branch+1,32)
    if response is not None:a[:,coords]=np.asarray(response)
    return r,a,n


@pytest.mark.parametrize('b',[0,4,9])
def test_strict_fixed_support_and_distinct_full_suffix(b):
    s=temporal_supports(b)
    np.testing.assert_array_equal(s['fixed22'],np.arange(b+1,b+23))
    assert len(s['fixed22'])==22 and len(s['full'])==31-b
    assert b not in s['fixed22'] and 31 in s['final8']
    if b==9:np.testing.assert_array_equal(s['fixed22'],s['full'])


def test_last_branch_without_22_steps_is_not_silently_truncated():
    with pytest.raises(ValueError):temporal_supports(10)


def test_signed_jump_is_forced_dequantized_value_not_suffix_displacement():
    r,a,n=arrays(jump=-3,response=np.ones(27)*8)
    assert checked_groups(r,a,n,4)[3]==-3
    a[0,3]=1
    with pytest.raises(AssertionError):checked_groups(r,a,n,4)


def test_mismatched_N40_and_N20_control_is_rejected():
    r,a,n=arrays()
    with pytest.raises(ValueError):compare_block(np.repeat(r,2,axis=0),a,n,4,.5,1)
    with pytest.raises(ValueError):compare_block(r,a,np.repeat(n,2,axis=0),4,.5,1)


def test_negative_context_phi_and_unstable_baseline_rejection():
    assert context_phi(np.tile([-1.,1.],256))==pytest.approx(-1)
    with pytest.raises(ValueError):context_phi(np.ones(512))
    with pytest.raises(ValueError):prediction(np.zeros((20,32)),4,2,1.1,np.arange(5,27),'ar1')
    np.testing.assert_allclose(prediction(np.zeros((20,32)),4,2,-.5,np.array([5,6,24]),'ar1')[0],[ -1,.5,2*(-.5)**20])


def test_known_persistent_law_direct_distance_is_zero():
    r,a,n=arrays(response=np.ones(27)*2)
    d,p=compare_block(r,a,n,4,.5,1)
    assert d['fixed22_persistent_w1']==pytest.approx(0)
    assert d['fixed22_persistent_ed']==pytest.approx(0)
    assert d['fixed22_greedy_w1']==pytest.approx(2)
    assert d['fixed22_greedy_ed']==pytest.approx(4)
    assert d['fixed22_null_w1']==0


def test_known_ar1_law_uses_absolute_lag_on_final_support():
    response=2*.5**np.arange(1,28)
    r,a,n=arrays(response=response)
    d,_=compare_block(r,a,n,4,.5,1)
    assert d['fixed22_ar1_w1']==pytest.approx(0)
    assert d['final8_ar1_w1']==pytest.approx(0)
    assert d['fixed22_persistent_w1']>1


def test_identical_degenerate_laws_have_non_rejection_not_equality_proof():
    r,a,n=arrays(jump=0,response=np.zeros(27))
    d,_=compare_block(r,a,n,4,.5,1)
    assert d['fixed22_greedy_ed']==0
    p=permutation_statistics(a[:,5:27],r[:,5:27],99,np.random.default_rng(1))
    assert p['p_ed']==1 and p['p_w1']==1


def test_reversal_and_delayed_effect_are_region_definitions():
    response=np.r_[np.ones(8),np.zeros(6),-np.ones(8),np.zeros(5)]
    r,a,n=arrays(jump=1,response=response)
    d,_=compare_block(r,a,n,4,.8,1)
    assert d['early8_delta_mean']==1 and d['late8_delta_mean']==-1
    p=permutation_statistics(a[:,5:27],r[:,5:27],999,np.random.default_rng(4),reversal_signs=[1,-1])
    assert p['p_reversal']<=.01
    delayed=np.r_[np.zeros(8),np.ones(19)]
    r,a,n=arrays(jump=1,response=delayed);d,_=compare_block(r,a,n,4,.8,1)
    assert d['early8_greedy_w1']==0 and d['late8_greedy_w1']==1


def test_cached_geometry_reproduces_old_whole_path_permutations():
    a=np.array([[0.,1.],[2.,4.],[1.,2.]])
    b=np.array([[1.,0.],[3.,5.],[2.,2.]])
    old=permutation_distances(a,b,137,np.random.default_rng(23))
    new=permutation_statistics(a,b,137,np.random.default_rng(23),chunk=7)
    assert new['p_w1']==old['p_w1']
    assert new['p_ed']==old['p_ed']


def test_rescaling_and_offset_preserve_normalized_distances():
    r,a,n=arrays(response=np.linspace(0,4,27));r[:,5:]+=np.arange(20)[:,None]/20
    a[:,5:]+=np.arange(20)[:,None]/10;n[:,5:]+=np.arange(20)[:,None]/30
    d,p=compare_block(r,a,n,4,.7,2)
    d2,p2=compare_block(10*r+100,10*a+100,10*n+100,4,.7,20)
    for key in d:assert d[key]==pytest.approx(d2[key],abs=1e-12)
    np.testing.assert_allclose(p,p2,atol=1e-12)


def test_shared_reference_bootstrap_keeps_exact_alternative_null_cancellation():
    r,a,n=arrays(jump=0)
    n[:,5:]=np.arange(20)[:,None]/10;a[:]=n
    rng=np.random.default_rng(9);ia=rng.integers(20,size=(101,20));ig=rng.integers(20,size=(101,20))
    d,_,_=paired_bootstrap(r,a,n,4,.5,1,ia,ig,ia)
    for metric in ('w1','ed'):
        assert d['greedy_'+metric+'_minus_null_low']==pytest.approx(0,abs=1e-12)
        assert d['greedy_'+metric+'_minus_null_high']==pytest.approx(0,abs=1e-12)


def test_discovery_ignores_block1_and_requires_all_three_discrepancies():
    rows=[dict(block=0,b=0,token=2,fixed22_greedy_ed=1,fixed22_persistent_ed=2,fixed22_ar1_ed=3),
          dict(block=0,b=4,token=3,fixed22_greedy_ed=10,fixed22_persistent_ed=.1,fixed22_ar1_ed=10),
          dict(block=1,b=9,token=7,fixed22_greedy_ed=100,fixed22_persistent_ed=100,fixed22_ar1_ed=100)]
    assert selected_candidate(rows)['token']==2
    rows[-1]['fixed22_greedy_ed']=-100
    assert selected_candidate(rows)['token']==2


def test_intersection_union_uses_max_and_fixed_planned_holm_family():
    raw,adjusted=intersection_holm([[.001,.002,.003],[.01,.02,.9]],planned=3)
    np.testing.assert_allclose(raw,[.003,.9]);np.testing.assert_allclose(adjusted,[.009,1])
    raw,adjusted=intersection_holm([[.00005,.00005,.00005]],planned=320)
    assert adjusted[0]==pytest.approx(.016)
