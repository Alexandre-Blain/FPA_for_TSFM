import numpy as np
import pytest
from chronos_sequential_validation import finite_laws,exact_cross_moments
from chronos_sequential_moments import scalar_cross_moments,paired_difference_variance,branch_moments


@pytest.mark.parametrize('name',['spread','rare','event'])
def test_conditional_moment_decomposition_matches_full_enumeration(name):
    law=next(l for l in finite_laws() if l.name==name)
    for s,t in [(0,1),(1,3),(3,4)]:
        direct=exact_cross_moments(law,s,t)
        moments=scalar_cross_moments(law,s,t,1,'independent')
        assert moments['mean']==pytest.approx(direct['mean'],abs=1e-12)
        assert moments['variance']==pytest.approx(direct['variance'],abs=1e-11)
        assert moments['mean_conditional_variance']+moments['outer_signal_variance']==pytest.approx(moments['variance'])


def test_quantile_coupling_can_increase_or_decrease_difference_variance():
    p=np.array([.5,.5]);a=np.array([-1.,1.])
    assert paired_difference_variance(a,p,a,p,'common')==0
    assert paired_difference_variance(a,p,a,p,'independent')==2
    assert paired_difference_variance(a,p,-a,p,'common')==4


def test_passive_and_anova_variance_nonnegative_and_target_preserved():
    law=next(l for l in finite_laws() if l.name=='rare')
    for method in ['anova','dense_crossfit','passive_HT','passive_HT_centered']:
        result=branch_moments(law,method,8)
        assert result['mean']==pytest.approx(law.profile()[0]-law.profile()[1])
        assert result['variance']>=0
