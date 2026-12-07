import numpy as np
import pytest
from chronos_grouped_sampling import group_distribution,group_tokens,frozen_counts,BudgetCoverageError


@pytest.mark.parametrize('labels',[[0,0,1],[0,1,2],[0,0,0]])
def test_exact_group_mixture_preserves_natural_law(labels):
    q=np.array([.899,.1,.001]);mass=group_distribution(q,labels);conditional=np.zeros((len(mass),len(q)))
    for g in range(len(mass)):
        ix=np.array(labels)==g;conditional[g,ix]=q[ix]/mass[g]
    np.testing.assert_allclose(mass@conditional,q,rtol=0,atol=1e-16)
    tokens,groups=group_tokens(np.array([2,4,8]),q,labels,np.full(len(mass),5),np.random.default_rng(42))
    lookup={t:g for t,g in zip([2,4,8],labels)}
    np.testing.assert_array_equal([lookup[t] for t in tokens],groups)


def test_exact_group_draws_statistical_known_finite_law_and_extreme_weights():
    t,g=group_tokens(np.array([10,20,30]),[.6,.3,.1],[0,0,1],[60000,10000],np.random.default_rng(13))
    assert abs(np.mean(t[g==0]==10)-2/3)<.01
    assert np.all(t[g==1]==30)
    with pytest.raises(ValueError):group_tokens(np.array([10,10]),[.5,.5],[0,1],[2,2],np.random.default_rng(1))


def test_exact_minimum_partial_batch_ties_tiny_budget_and_frozen_counts():
    n,f=frozen_counts(3.2,.01,50);assert n.sum()==160 and np.min(n)>=2 and not f
    n,f=frozen_counts(1.7,.01,50);assert n.sum()==100 and np.min(n)==2 and f
    with pytest.raises(BudgetCoverageError):frozen_counts(-10.,.1,50)
    n,_=frozen_counts(.36,.01,9);assert n.sum()>=18
