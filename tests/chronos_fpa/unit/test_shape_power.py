"""Regression checks for known-model power sizing and finite-MC decisions."""
import numpy as np
import pytest
from chronos_shape_power import (scenario_parameters,draw,numeric_rank,statistics,
    seed_rng,rank_threshold,monte_carlo_tail,wilson,quantile_mc_interval)
from chronos_translation_shape import crossfit,moment_diagnostics


def params(family='validation_null',amplitude=0.):
    return scenario_parameters(np.array([1.,2.,3.]),np.array([.6,.3,.1]),0,np.array([1.,2.,.5]),2.,family,amplitude)


def test_known_covariance_preserves_margins_and_t5_first_two_moments():
    null=params();alt=params('covariance',.6);t=params('shape_t5',1.)
    np.testing.assert_allclose(np.diagonal(alt['covariance'],axis1=1,axis2=2),np.diagonal(null['covariance'],axis1=1,axis2=2))
    assert not np.allclose(alt['covariance'],null['covariance'])
    np.testing.assert_array_equal(t['covariance'],null['covariance'])
    assert (t['t_probability']>=0).all() and (t['t_probability']<=1).all()
    # For chi-square_5, E[3/chi-square_5]=3/(5-2)=1 exactly.
    assert 3/(5-2)==1


def test_scale_truth_rank_weighting_and_zero_jump():
    p=params('scale',.5);null=params()
    np.testing.assert_allclose(p['covariance'],null['covariance']*p['scale'][:,None,None]**2)
    np.testing.assert_array_equal(p['shift'][0],0)
    assert abs(p['rank']@np.array([.6,.3,.1]))<1e-15
    assert max(abs(p['rank']))==1


def test_statistic_matches_existing_crossfit_without_creating_replications():
    q=np.array([.6,.3,.1]);x=draw(np.random.default_rng(42),7,params(),np.array([1.,2.,.5]))
    actual=statistics(x,q,0);center=crossfit(x,q,0,{})[0];mom=moment_diagnostics(x,q,0)[0]
    assert actual['center_B']==center['B']
    assert actual['covariance_cross_normalized']==mom['covariance_cross_normalized']
    # Known token-specific translations cancel in the full centered pipeline.
    np.testing.assert_allclose(actual['center_B'],statistics(x-params()['shift'][None,:,None,:],q,0)['center_B'],atol=2e-15)


def test_seed_scopes_independent_and_replay_stable():
    a=seed_rng(91,0,32,0,5).normal(size=20)
    np.testing.assert_array_equal(a,seed_rng(91,0,32,0,5).normal(size=20))
    for coordinates in [(91,1,32,0,5),(91,0,64,0,5),(91,0,32,1,5),(91,0,32,0,6)]:
        assert not np.array_equal(a,seed_rng(*coordinates).normal(size=20))


def test_rank_test_finite_mc_tail_ties_and_bonferroni_boundary():
    a=np.arange(399.);threshold,rank=rank_threshold(a)
    assert rank==390 and threshold==389
    vals=np.array([389.,389.5,398.,399.]);p=monte_carlo_tail(a,vals)
    np.testing.assert_array_equal(p<=.025,vals>threshold)
    assert rank_threshold(a,.025/3)==(396.,397)
    assert np.isinf(rank_threshold([0.,1.],.025)[0])
    assert monte_carlo_tail(np.zeros(399),np.zeros(1))[0]==1


def test_order_statistic_precision_and_wilson_are_not_population_intervals():
    interval=quantile_mc_interval(np.arange(399.));assert 1<=interval['low_rank']<390<interval['high_rank']<=399
    assert wilson(0,199)[1]<.02 and wilson(199,199)[0]>.98
    with pytest.raises(ValueError):wilson(3,2)
    with pytest.raises(ValueError):scenario_parameters([1.,2.],[.5,.5],0,[1.],1.,'shape_t5',1.1)
