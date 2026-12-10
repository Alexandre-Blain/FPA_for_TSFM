import numpy as np
import pytest
from validate_chronos_temporal_acquisition import reconstruct


@pytest.mark.parametrize('method',['dense','hierarchy_mean','hierarchy_ucb'])
def test_null_temporal_reconstruction_and_exact_frozen_outer_budget(method):
    class Counted:
        def __init__(self):self.rng=np.random.default_rng(42);self.draws=0
        def normal(self,mean,scale,size):self.draws+=size;return self.rng.normal(mean,scale,size)
    pilot=Counted();evaluation=Counted()
    estimate,cost,selected=reconstruct(np.zeros(32),method,pilot,evaluation)
    np.testing.assert_array_equal(estimate,np.zeros(32))
    assert pilot.draws+evaluation.draws==3*256
    assert cost>0


@pytest.mark.parametrize('method',['dense','hierarchy_mean','hierarchy_ucb'])
def test_variance_units_rescale_profile_without_changing_selection(method):
    d=np.zeros(32);d[[12,31]]=[.01,.99]
    first,c1,s1=reconstruct(d,method,np.random.default_rng(17),np.random.default_rng(18))
    second,c2,s2=reconstruct(4*d,method,np.random.default_rng(17),np.random.default_rng(18))
    np.testing.assert_allclose(second,4*first,atol=1e-12)
    assert c1==c2 and s1==s2
