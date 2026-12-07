"""Deterministic reference identities; no stochastic campaign."""
import math
import numpy as np
import pytest
from chronos_gaussian_audit import (gaussian_rms_mean,gaussian_distance_matrix,
    expected_centered_energy,conditional_null_risk_interval,predictive_validation_upper,binomial_upper)


def test_expected_norm_matches_scalar_isotropic_and_singular_closed_forms():
    for d in (1,2,7,22):
        exact=np.sqrt(2/d)*math.exp(math.lgamma((d+1)/2)-math.lgamma(d/2))
        assert gaussian_rms_mean(np.eye(d))==pytest.approx(exact,rel=2e-12)
    assert gaussian_rms_mean(np.zeros((3,3)))==0
    assert gaussian_rms_mean(np.diag([4.,0.,0.]))==pytest.approx(2*np.sqrt(2/(3*np.pi)),rel=1e-12)


def test_quadrature_scaling_and_gaussian_energy_identity():
    cov=np.array([[[1.,.2],[.2,2.]],[[2.,.1],[.1,1.]]]);q=np.array([.7,.3])
    m=gaussian_distance_matrix(cov);assert np.array_equal(m,m.T)
    np.testing.assert_allclose(gaussian_distance_matrix(cov*9),m*3,rtol=2e-12)
    pop=float(q@m@q-q@np.diag(m));assert pop>0
    for n in (2,32,128):
        exact=expected_centered_energy(m,q,n)
        transformed=m*np.sqrt(1+1/n);np.fill_diagonal(transformed,np.diag(m))
        assert exact['expected_centered_B']==pytest.approx(q@transformed@q-q@np.diag(transformed),abs=1e-15)


def test_pure_translation_population_zero_but_center_noise_positive():
    q=np.array([.6,.3,.1]);m=np.full((3,3),2.)
    for n in (32,64,128):
        actual=expected_centered_energy(m,q,n)
        assert actual['population_B']==pytest.approx(0,abs=1e-15)
        assert actual['centering_bias']==pytest.approx(2*(1-q@q)*(np.sqrt(1+1/n)-1))


def test_calibration_risk_beta_uniform_and_extreme_order_closed_forms():
    a=conditional_null_risk_interval(1,1)
    assert a['low']==pytest.approx(.025) and a['high']==pytest.approx(.975)
    b=conditional_null_risk_interval(199,199)
    assert b['low']==pytest.approx(1-.975**(1/199),abs=1e-14)
    assert b['high']==pytest.approx(1-.025**(1/199),abs=1e-14)
    c=conditional_null_risk_interval(199,195)
    assert c['mean']==.025 and c['low']<.025<c['high']


def test_predictive_beta_binomial_uniform_reference_and_fixed_binomial():
    # Uniform risk -> uniform count on0..n, exact beta-binomial identity.
    assert predictive_validation_upper(1,1,9,6)==pytest.approx(.4,abs=1e-14)
    assert binomial_upper(2,.5,1)==pytest.approx(.75)
    assert predictive_validation_upper(199,195,99,6)>binomial_upper(99,.025,6)
    with pytest.raises(ValueError):gaussian_rms_mean(np.diag([-1.,2.]))
