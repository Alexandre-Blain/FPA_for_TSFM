import itertools
import numpy as np
import pytest
from validate_chronos_replication_variance import finite_ipw


def test_two_sample_ipw_hoeffding_variance_matches_complete_enumeration():
    result=finite_ipw([.8,.2],[.1,.9],2);p=result['probabilities'];h=result['kernel']
    mean=0.;second=0.
    for states in itertools.product(range(4),repeat=4):
        a=np.array(states[:2]);b=np.array(states[2:]);probability=float(np.prod(p[list(states)]))
        value=h[a[:,None],b[None,:]].mean()
        mean+=probability*value;second+=probability*value**2
    assert mean==pytest.approx(result['mean'],abs=1e-14)
    assert second-mean**2==pytest.approx(result['variance'],abs=1e-14)
