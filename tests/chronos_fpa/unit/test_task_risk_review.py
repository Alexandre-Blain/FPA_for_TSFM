import itertools
import numpy as np
import pytest
from chronos_task_risk_review import stable_between,stable_loss_components,passive_control_variate
from chronos_task_risk import fixed_dataset_bootstrap


def test_scalar_large_offset_cancellation_regression_and_invariance():
    a=np.array([1e8,1e8+1.]);q=np.array([.5,.5])
    assert stable_between(a,a,q)==.25
    assert stable_between(a-1e8,a-1e8,q)==.25
    r=stable_loss_components([[[v,v],[v,v]] for v in a],q)
    assert r['between']==.25
    assert r['legacy_between']==0


def test_passive_control_variate_exact_expectation_nonuniform_missing_groups():
    q=np.array([.2,.8]);mu=np.array([1.,4.]);baseline=2.3;mean=np.zeros(2)
    for labels in itertools.product(range(2),repeat=4):
        p=float(np.prod(q[list(labels)]));a=np.array(labels[:2]);b=np.array(labels[2:])
        r=passive_control_variate(mu[a],a,mu[b],b,q,baseline)
        mean+=p*np.array([r['r_q'],r['between']])
    np.testing.assert_allclose(mean,[q@mu,q@(mu**2)-(q@mu)**2],atol=1e-13)


def test_zero_signal_constant_loss_has_zero_control_variate_noise():
    r=passive_control_variate([3.,3.],np.array([0,0]),[3.,3.],np.array([1,1]),[.2,.8],3.)
    assert r['between']==0
    assert r['r_q']==3 and r['total']==0 and r['r_q_SE']==0
    np.testing.assert_array_equal(r['r_g_HT'],[3,3])
    assert r['missing_mass_A']==.8 and r['missing_mass_B']==.2
    assert np.isnan(r['S_loss'])


def test_paired_bootstrap_identical_scores_has_degenerate_zero_difference():
    r=fixed_dataset_bootstrap(np.arange(8.),np.arange(8.),[2,1,3,7,5,4,8,6],['a']*4+['b']*4,repeats=19)
    assert r['delta_AURC_CI95']==[0,0]
    assert r['delta_NEAURC_CI95']==[0,0]
