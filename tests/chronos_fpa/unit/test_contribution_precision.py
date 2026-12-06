import itertools
import numpy as np
import pytest
from chronos_consequence_information import energy_cross
from chronos_contribution_precision import pilot_centered_ht,natural_poststratified_energy


def test_independent_fixed_pilot_centering_is_exactly_unbiased_even_missing_labels():
    x=np.array([[0.],[3.]]);w=np.array([.8,.2]);truth=energy_cross([x[:1],x[1:]],[x[:1],x[1:]],w)['between_energy']
    for pilot in [np.array([[0.]]),np.array([[2.],[5.],[7.]])]:
        value=sum(w[i]*w[j]*pilot_centered_ht(x[i:i+1],[i],x[j:j+1],[j],w,pilot) for i,j in itertools.product(range(2),repeat=2))
        assert value==pytest.approx(truth)


def test_pilot_centered_finite_estimate_is_joint_translation_invariant():
    x=np.array([[0.],[3.]]);y=np.array([[2.],[4.]]);pilot=np.array([[1.],[2.],[7.]])
    a=pilot_centered_ht(x,[0,1],y,[0,1],[.8,.2],pilot)
    b=pilot_centered_ht(x+100,[0,1],y+100,[0,1],[.8,.2],pilot+100)
    assert a==pytest.approx(b)


def test_hybrid_coarse_plus_residual_ht_is_unbiased_for_full_token_information():
    values=np.array([[0.],[1.],[4.],[8.]])
    q=np.array([.2,.3,.3,.2]);coarse_w=np.array([.2,.3,.5]);qr=q[2:]/q[2:].sum();pilot=np.array([[1.],[3.]])
    full=energy_cross([v[None,:] for v in values],[v[None,:] for v in values],q)['between_energy'];expectation=0
    for i,j in itertools.product(range(2),repeat=2):
        left=[values[:1],values[1:2],values[i+2:i+3]];right=[values[:1],values[1:2],values[j+2:j+3]]
        hybrid=energy_cross(left,right,coarse_w)['between_energy']+.5*pilot_centered_ht(left[-1],[i],right[-1],[j],qr,pilot)
        expectation+=qr[i]*qr[j]*hybrid
    assert expectation==pytest.approx(full)
    residual=np.repeat(values[2:],(3,2),axis=0);coarse=[values[:1],values[1:2],residual]
    low=energy_cross(coarse,coarse,coarse_w)['between_energy']
    from chronos_consequence_information import rms
    high=low+.5*rms(residual,residual).mean()
    assert low<=full<=high


@pytest.mark.parametrize('pilot',[None,np.array([[1.],[2.],[4.]])])
def test_poststratification_exact_unbiasedness_with_random_and_missing_counts(pilot):
    values=np.array([[0.],[3.]]);q=np.array([.8,.2]);truth=energy_cross([values[:1],values[1:]],[values[:1],values[1:]],q)['between_energy'];expectation=0
    for labels in itertools.product(range(2),repeat=4):
        i=np.array(labels[:2]);j=np.array(labels[2:]);probability=float(np.prod(q[list(labels)]))
        expectation+=probability*natural_poststratified_energy(values[i],i,values[j],j,q,pilot)
    assert expectation==pytest.approx(truth)
