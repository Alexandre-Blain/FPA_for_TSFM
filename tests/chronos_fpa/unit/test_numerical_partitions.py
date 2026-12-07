import itertools
import numpy as np
import pytest
from chronos_numerical_partitions import (partition,score,coarsening_identity,
    interval_dp,numeric_cost,energy_cost,scalar_dependence,feature_variance)
from chronos_full_token_information import coarsen_matrix,between
from chronos_replication import validate_labels


@pytest.mark.parametrize('bad',[[0.,.9],[0.,1.1],[0.,np.nan],[-1,0]])
def test_coarsening_rejects_noninteger_or_negative_labels(bad):
    with pytest.raises(ValueError):coarsen_matrix(np.ones((2,2)),[.5,.5],bad)


def test_natural_labels_reject_fractional_values_instead_of_truncating():
    with pytest.raises(ValueError):validate_labels([.1,1.1],2,2)


@pytest.mark.parametrize('policy',['prob_top','random_singletons','random_groups','mass_balance','numeric_width','numeric_quantile','numeric_dp','oracle_contiguous','oracle_singletons'])
@pytest.mark.parametrize('k',[1,3,5,17])
def test_partitions_are_exhaustive_nonempty_and_reproducible(policy,k):
    t=np.array([9,2,8,4,7]);q=np.array([.6,.1,.1,.1,.1]);v=np.array([0.,-2.,0.,1.,5.]);m=np.abs(v[:,None]-v[None,:])
    a=partition(policy,t,q,v,k,greedy=9,seed=12,matrix=m)
    assert len(np.unique(a))==min(k,len(q))
    np.testing.assert_array_equal(a,partition(policy,t,q,v,k,greedy=9,seed=12,matrix=m))
    if policy.startswith('numeric') or policy=='oracle_contiguous':
        order=np.lexsort((t,v)); assert np.all(np.diff(a[order])>=0) or k>=len(q)
    assert score(m,q,a)['loss']==pytest.approx(coarsening_identity(m,q,a),abs=1e-14)


def test_numeric_partition_uses_decoded_value_not_id_or_probability():
    lab=partition('numeric_quantile',[1,2,3,4],[.25]*4,[100.,0.,101.,1.],2)
    assert lab[0]==lab[2] and lab[1]==lab[3] and lab[0]!=lab[1]
    with pytest.raises(ValueError):partition('numeric_dp',[1,1],[.5,.5],[0.,1.],2)
    with pytest.raises(ValueError):partition('numeric_dp',[1,2],[0.,1.],[0.,1.],2)


@pytest.mark.parametrize('kind',['numeric','energy'])
def test_interval_dp_matches_bruteforce_for_every_group_budget(kind):
    q=np.array([.05,.1,.15,.25,.45]);v=np.array([-2.,0.,1.,3.,5.]);m=np.abs(v[:,None]-v[None,:]);m[0,1]+=.3
    c=numeric_cost(q,v) if kind=='numeric' else energy_cost(m,q)
    for k in range(1,6):
        labels,opt=interval_dp(c,k);literal=[]
        for cuts in itertools.combinations(range(1,5),k-1):
            bounds=(0,*cuts,5);literal.append(sum(c[a,b] for a,b in zip(bounds[:-1],bounds[1:])))
        assert opt==pytest.approx(min(literal),abs=1e-14)
        if kind=='energy':assert score(m,q,labels)['loss']==pytest.approx(opt,abs=1e-14)


def test_signed_coarsening_identity_asymmetric_blocks_and_exact_anchors():
    m=np.array([[2.,1.,3.],[4.,5.,1.],[2.,4.,3.]]);q=[.2,.3,.5]
    assert score(m,q,[0,0,1])['loss']==pytest.approx(coarsening_identity(m,q,[0,0,1]))
    assert score(m,q,[0,0,0])['B_group']==pytest.approx(0.)
    assert score(m,q,[0,1,2])['loss']==pytest.approx(0.)
    assert score(m,q,[0,0,1])['loss']<0 # finite signed estimates are preserved


def test_residual_extraction_gain_has_correct_mixture_factor():
    v=np.array([0.,2.,5.,9.]);m=np.abs(v[:,None]-v[None,:]);q=np.array([.1,.2,.3,.4])
    old=[0,1,1,1];new=[0,1,2,2];r=np.array([2,3]);qr=q[r]/q[r].sum()
    ed=2*(m[1,r]@qr)-m[1,1]-qr@m[np.ix_(r,r)]@qr
    expected=q[1]*q[r].sum()/q[1:].sum()*ed
    assert score(m,q,new)['B_group']-score(m,q,old)['B_group']==pytest.approx(expected)


def test_scalar_corrected_between_has_exact_known_population_and_constant_undefined():
    a=np.array([[0.,2.],[3.,5.]]);b=np.array([[1.,1.],[4.,4.]])
    result=scalar_dependence(a,b,[.5,.5],[0,0])
    assert result['between']==pytest.approx(2.25)
    assert result['total']==pytest.approx(2.75)
    assert result['group_between']==pytest.approx(0.)
    assert scalar_dependence(np.ones((2,2)),np.ones((2,2)),[.5,.5])['undefined']
    with pytest.raises(ValueError):scalar_dependence(a[:,:1],b,[.5,.5])


@pytest.mark.parametrize('separated',[False,True])
def test_full_variance_formula_matches_exact_finite_enumeration(separated):
    laws=np.array([[-1.,1.],[-1.,1.]])+np.array([0.,3. if separated else 0.])[:,None]
    q=np.array([.7,.3]);mu=laws.mean(1)[:,None];cov=np.ones((2,1,1));A=np.diag(q)-np.outer(q,q)
    estimates=[]
    for ids in itertools.product(range(2),repeat=4):
        left=laws[np.arange(2),ids[:2]];right=laws[np.arange(2),ids[2:]]
        estimates.append(2*left@A@right)
    exact=feature_variance(mu,cov,q,[1,1],[1,1])
    assert exact['variance']==pytest.approx(np.var(estimates),abs=1e-12)
    if not separated:assert exact['linear']==pytest.approx(0.) and exact['quadratic']>0
