import itertools
import numpy as np
import pytest
from chronos_task_risk import (functional_loss,conditional_loss_components,
    passive_loss_components,labels_checked,robust_design,fit_raw_risk,
    predict_risk,development_cdf)
from chronos_methodological import ranking_metrics


def test_task_loss_units_and_strict_suffix_decomposition():
    f=np.array([2.,3.,5.]);a=np.array([[4.,1.,9.],[2.,3.,5.]])
    z=functional_loss(a,f,2)
    np.testing.assert_allclose(z,[4/3,0])
    np.testing.assert_allclose(z,(abs(a[:,0]-f[0])/2+2*functional_loss(a,f,2,1))/3)
    np.testing.assert_allclose(functional_loss(7*a,7*f,14),z)
    with pytest.raises(ValueError):functional_loss(a,f,0)


def test_cross_block_literal_factors_signed_and_total():
    q=[.25,.75]
    r=conditional_loss_components([[[0.,2.],[1.,3.]],[[2.,4.],[3.,5.]]],q)
    assert r['r_q']==pytest.approx(3.)
    assert r['between']==pytest.approx(.75)
    assert r['within']==pytest.approx(5/3)
    assert r['total']==pytest.approx(.75+5/3)
    negative=conditional_loss_components([[[0.,0.],[2.,2.]],[[2.,2.],[0.,0.]]],[.5,.5])
    assert negative['between']==-1


def test_conditional_core_preserves_small_variance_at_large_loss_level():
    means=[1e8,1e8+1.]
    result=conditional_loss_components([[[v,v],[v,v]] for v in means],[.5,.5])
    assert result['between']==.25


def test_known_mixture_exact_expectation_of_passive_ht_with_absent_strata():
    q=np.array([.2,.8]);mu=np.array([1.,4.]);expectation=np.zeros(2);mass=0
    for labels in itertools.product(range(2),repeat=4):
        p=float(np.prod(q[list(labels)]));a=np.array(labels[:2]);b=np.array(labels[2:])
        r=passive_loss_components(mu[a],a,mu[b],b,q)
        expectation+=p*np.array([r['r_q'],r['between']]);mass+=p
    np.testing.assert_allclose(expectation,[q@mu,q@(mu**2)-(q@mu)**2],atol=1e-13)
    assert mass==pytest.approx(1)
    r=passive_loss_components([1,1],np.array([0,0]),[1,1],np.array([0,0]),q)
    assert r['r_q']==1
    assert r['missing_mass_A']==.8
    assert r['r_g_HT'][0]==5
    assert r['r_g_HT'][1]==0


@pytest.mark.parametrize('bad',[np.array([0.,1.]),np.array([0,2]),np.array([-1,1])])
def test_invalid_labels_cannot_be_silently_cast_or_dropped(bad):
    with pytest.raises(ValueError):labels_checked(bad,2,2)


def test_cross_blocks_unbiased_known_signal_by_exact_noise_enumeration():
    q=np.array([.3,.7]);means=np.array([3.,5.]);expectation=0
    for noise in itertools.product([-1.,1.],repeat=8):
        n=np.array(noise).reshape(2,2,2)
        blocks=[[means[g]+n[g,b] for b in (0,1)] for g in (0,1)]
        expectation+=conditional_loss_components(blocks,q)['between']/256
    assert expectation==pytest.approx(q@(means**2)-(q@means)**2,abs=1e-12)


def test_constant_ties_oracle_random_match_literal_permutations():
    y=np.array([1.,3.,6.]);coverage=np.arange(1,4)/3
    expected=np.mean([np.trapezoid(np.cumsum(v)/np.arange(1,4),coverage) for v in itertools.permutations(y)])
    assert ranking_metrics(np.zeros(3),y)['AURC']==pytest.approx(expected)
    assert ranking_metrics(np.zeros(3),y)['NEAURC']==pytest.approx(1)
    assert ranking_metrics(y,y)['NEAURC']==pytest.approx(0)
    assert np.isnan(ranking_metrics(np.zeros(3),np.ones(3))['NEAURC'])


def test_train_only_robust_scaling_missingness_and_extreme_test():
    x=np.array([[1.,np.nan],[1.,2.],[1.,4.],[1.,6.]])
    z,state=robust_design(x)
    extreme,same=robust_design([[1e20,np.nan]],state)
    assert same==state
    assert extreme[0,0]==8 and extreme[0,-1]==1
    assert np.isfinite(z).all()
    model=fit_raw_risk(x,[1,2,3,4],x,[1,2,3,4])
    pred,raw=predict_risk(model,[[1e20,np.nan]])
    assert np.isfinite(pred).all() and (pred>=0).all()


def test_inductive_cdf_ties_and_unseen_range():
    np.testing.assert_allclose(development_cdf([1,1,3],[0,1,2,3,4]),[0,1/3,2/3,5/6,1])


def test_fitting_targets_raw_and_test_features_do_not_change_model():
    x=np.arange(8.)[:,None];y=2*x[:,0]+1
    model=fit_raw_risk(x,y,x,y,alphas=(.1,1.))
    assert model['target']=='raw_MASE'
    before=repr(model);predict_risk(model,[[1e30]])
    assert repr(model)==before
    assert np.mean((predict_risk(model,x)[0]-y)**2)<1


def test_generated_features_do_not_consume_observed_future_or_change_forecast():
    from types import SimpleNamespace
    from collect_chronos_task_risk import features
    rng=np.random.default_rng(16);lab=np.repeat([0,1],4)
    def paths():
        return dict(tokens=np.tile(lab[:,None],(1,32)),values=rng.normal(size=(8,32))+lab[:,None])
    forced=[paths(),paths()];mc=[paths(),paths()]
    c=SimpleNamespace(window=dict(seasonal_scale=2.,trend_iqr=.1,observed_future=np.arange(32)),
        context=np.arange(512.),iqr=5.,probabilities=np.array([.3,.7]),labels=lambda a:a['tokens'][:,0])
    point=np.zeros(32);natural=rng.normal(size=(60,32));before=point.copy()
    first,_=features(c,point,natural,mc,forced,np.array([0,1]),np.array([.3,.7]),np.array([0,1]),1.,2.)
    c.window['observed_future']=rng.permutation(np.arange(32))*1000
    second,_=features(c,point,natural,mc,forced,np.array([0,1]),np.array([.3,.7]),np.array([0,1]),1.,2.)
    assert first==second
    np.testing.assert_array_equal(point,before)
