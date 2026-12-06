from itertools import product
from math import comb

import numpy as np
import pytest

from chronos_b1_mechanism import (binary_components, cost_potential,
    estimator_variance, shared_reference_delta_variance, clopper_pearson)


def test_unbiased_components_exact_binomial_enumeration():
    w = np.array([.3, .7]); p = np.array([.2, .8]); n = np.array([3, 4])
    means = dict.fromkeys(['between', 'within', 'total'], 0.)
    for k in product(range(4), range(5)):
        probability = np.prod([comb(int(ni), ki)*pi**ki*(1-pi)**(ni-ki) for ki, ni, pi in zip(k, n, p)])
        r = binary_components(k, n, w)
        assert r['between'] + r['within'] == pytest.approx(r['total'], abs=1e-15)
        for key in means: means[key] += probability*r[key]
    assert means['within'] == pytest.approx(.16)
    assert means['between'] == pytest.approx(.3*.7*.6**2)
    assert means['total'] == pytest.approx(.62*.38)


def test_negative_unbiased_between_is_retained():
    r = binary_components([1, 1], [2, 2], [.5, .5])
    assert r['between'] == pytest.approx(-.125)
    assert r['within'] == pytest.approx(.5)


def test_equal_cost_gain_and_overhead_break_even():
    r = cost_potential([0, 1], [.5, .5], [1, 1], 1, 100)
    assert r['proportional_variance'] == 0
    assert r['mc_variance'] == pytest.approx(.0025)
    r = cost_potential([.5, .5], [.5, .5], [2, 2], 1, 100, overhead=20)
    assert r['proportional_RMSE_ratio'] == pytest.approx(np.sqrt(2.5))


def test_cost_oracle_satisfies_cauchy_bound_and_allocation():
    w = np.array([.2, .8]); v = np.array([.09, .24]); c = np.array([2., 3.]); budget = 100.
    p = [.1, .4]
    n = budget*w*np.sqrt(v/c)/(w@np.sqrt(v*c))
    r = cost_potential(p, w, c, 2, budget)
    assert n@c == pytest.approx(budget)
    assert estimator_variance(w, v, n) == pytest.approx(r['oracle_variance'])
    assert r['oracle_variance'] <= r['proportional_variance']
    assert r['oracle_variance'] <= estimator_variance(w, v, [.5*budget/c[0], .5*budget/c[1]])


def test_shared_reference_is_not_two_independent_errors():
    assert shared_reference_delta_variance(.2, .3, .001) == pytest.approx(.00004)
    assert shared_reference_delta_variance(.2, .2, .001) == 0


@pytest.mark.parametrize('k,n,w', [([0],[1],[1]), ([3],[2],[1]), ([1,1],[2,2],[.4,.4])])
def test_invalid_components(k, n, w):
    with pytest.raises(ValueError): binary_components(k,n,w)


@pytest.mark.parametrize('k,expected',[(0,(0,1-np.sqrt(.025))),
    (1,(1-np.sqrt(.975),np.sqrt(.975))),(2,(np.sqrt(.025),1))])
def test_exact_binomial_boundaries_literal(k,expected):
    assert clopper_pearson(k,2)==pytest.approx(expected,abs=1e-13)


def test_exact_binomial_interval_inverts_independent_literal_cdf():
    lo,hi=clopper_pearson(5,20)
    cdf=lambda j,p:sum(comb(20,x)*p**x*(1-p)**(20-x) for x in range(j+1))
    assert cdf(4,lo)==pytest.approx(.975,abs=1e-12)
    assert cdf(5,hi)==pytest.approx(.025,abs=1e-12)
    assert clopper_pearson(0,2000)[1] > .0018
