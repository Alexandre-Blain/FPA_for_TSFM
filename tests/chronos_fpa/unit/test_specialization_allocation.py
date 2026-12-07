import itertools
import numpy as np
import pytest
from diagnose_chronos_specialization_allocation import moments,variance,oracle_counts


@pytest.mark.parametrize('separated',[False,True])
def test_implicit_kernel_moments_predict_exact_energy_estimator_variance(separated):
    pool=np.array([[[-1.],[1.]],[[-1.],[1.]]]);pool[1]+=3. if separated else 0.
    q=np.array([.7,.3]);s,D,K=moments(pool,q);A=np.diag(q)-np.outer(q,q);draws=[]
    for ids in itertools.product(range(2),repeat=4):
        left=np.arange(2)*2+np.array(ids[:2]);right=np.arange(2)*2+np.array(ids[2:])
        draws.append(2*np.sum(A*K[np.ix_(left,right)]))
    assert variance(s,D,[1,1])==pytest.approx(np.var(draws),abs=1e-14)
    if not separated:assert np.max(abs(s))<1e-14 and variance(s,D,[1,1])>0


def test_integer_covariance_oracle_respects_coverage_and_total():
    s=np.array([.02,.1,.001]);D=np.diag([.01,.5,.001])
    n=oracle_counts(s,D,30)
    assert n.sum()==30 and n.min()>=2
    assert variance(s,D,n)<variance(s,D,np.full(3,10))
