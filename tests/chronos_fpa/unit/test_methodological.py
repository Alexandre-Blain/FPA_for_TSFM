"""Independent mathematical oracles for the versioned offline sprint."""
import itertools
import numpy as np
import pytest

from chronos_methodological import (variance_components, fit_ridge, ranking_metrics,
    weighted_crps, choose_cost_endpoint, allocate_recorded_batches,
    gray_selector, hidden_state_selector)
from chronos_incremental_risk import risk_metrics, ridge_calibrate


def test_between_within_known_deterministic_groups():
    d=variance_components([([0,0],[0,0]),([2,2],[2,2])],[.25,.75])
    assert d['between']==pytest.approx(.75)
    assert d['within']==0
    assert d['total']==pytest.approx(.75)


def test_large_common_level_does_not_cancel_between_variance():
    d=variance_components([([1e8,1e8],[1e8,1e8]),([1e8+1,1e8+1],[1e8+1,1e8+1])],[.5,.5])
    assert d['between']==.25
    assert d['between_plugin']==.25


def test_cross_block_between_is_unbiased_by_exact_enumeration():
    # Two equal-weight identical Bernoulli laws: true between variance is 0.
    # Enumerate four independent N2 blocks (256 equally probable outcomes).
    values=[];naive=[]
    for draw in itertools.product((0.,1.),repeat=8):
        a=np.array(draw).reshape(2,2,2)
        d=variance_components(a,[.5,.5]);values.append(d['between']);naive.append(d['between_plugin'])
    assert np.mean(values)==pytest.approx(0,abs=1e-14)
    assert np.mean(naive)>0
    assert min(values)<0  # No clipping away the unbiased estimator's noise.


@pytest.mark.parametrize('bad',[[],[([1],[1]),([2,2],[2,2])]])
def test_variance_missing_blocks(bad):
    with pytest.raises(ValueError):variance_components(bad,[.5,.5])


def test_raw_ridge_intercept_and_regularization_known_solution():
    x=np.array([[-1.],[1.]])
    fit=fit_ridge(x,[0,2],x,[0,2],x,alphas=[2.])
    np.testing.assert_allclose(fit['prediction'],[.5,1.5])
    assert fit['intercept']==1


def test_log_ridge_matches_historical_when_unclipped():
    rng=np.random.default_rng(31);x=rng.normal(size=(30,4));y=abs(rng.normal(size=30))
    old=ridge_calibrate(x[:12],y[:12],x[12:20],y[12:20],x)
    new=fit_ridge(x[:12],y[:12],x[12:20],y[12:20],x,target='log1p')
    np.testing.assert_allclose(new['prediction'],old['log_prediction'],atol=1e-12)
    assert new['alpha']==old['alpha']


def test_prediction_rows_cannot_affect_fitting():
    x=np.arange(20.).reshape(10,2);y=np.arange(10.)
    a=fit_ridge(x[:5],y[:5],x[5:8],y[5:8],x,clip_z=5)
    altered=x.copy();altered[8:]=1e10
    b=fit_ridge(x[:5],y[:5],x[5:8],y[5:8],altered,clip_z=5)
    for key in ('coefficient','mean','scale'):np.testing.assert_array_equal(a[key],b[key])
    assert a['alpha']==b['alpha']


def test_clipped_intercept_is_unpenalized():
    x=np.array([[0.],[0.],[0.],[100.]])
    fit=fit_ridge(x,[1,1,1,5],x,[1,1,1,5],x,clip_z=.2)
    assert fit['prediction'].mean()==pytest.approx(2.)


@pytest.mark.parametrize('integration',['trapezoid','discrete'])
def test_normalization_and_ties(integration):
    y=[1.,2.,4.]
    assert ranking_metrics(y,y,integration)['NEAURC']==pytest.approx(0)
    assert ranking_metrics([0,0,0],y,integration)['NEAURC']==pytest.approx(1)
    assert np.isnan(ranking_metrics([0,1,2],[1,1,1],integration)['NEAURC'])


def test_aurc_conventions_have_literal_expected_values():
    # Risks are 1, 1.5, 7/3. Trapezoidal area = (1+3+7/3)/6.
    trap=ranking_metrics([1,2,3],[1,2,4]);disc=ranking_metrics([1,2,3],[1,2,4],'discrete')
    assert trap['AURC']==pytest.approx(19/18)
    assert disc['AURC']==pytest.approx(29/18)
    assert trap['random_AURC']==pytest.approx(14/9)
    assert disc['random_AURC']==pytest.approx(7/3)


def test_ranking_regression_matches_historical():
    u=[1,1,3,2,0];y=[3,1,0,2,4]
    old=risk_metrics(u,y);new=ranking_metrics(u,y)
    assert new['AURC']==pytest.approx(old['AURC'])
    assert new['NEAURC']==pytest.approx(old['NEAURC'])


def test_weighted_crps_known_distribution():
    # .25 at 0, .75 at 2; outcome 1. E|X-y|=1; .5 E|X-X'|=.375.
    assert weighted_crps([0,2],[.25,.75],1)==pytest.approx(.625)
    assert weighted_crps([0,0,2],[.125,.125,.75],1)==pytest.approx(.625)
    with pytest.raises(ValueError):weighted_crps([0,2],[.25,.5],1)


def test_endpoint_is_whole_batch_and_never_overspends():
    assert choose_cost_endpoint([60,120,240],[3.,8.,12.],10)==1
    assert choose_cost_endpoint([60,120,240],[3.,8.,12.],12)==2
    assert choose_cost_endpoint([60,120],[3.,8.],2) is None
    with pytest.raises(ValueError):choose_cost_endpoint([120,60],[3.,8.],10)


def test_batch_allocation_charges_pilot_and_uses_no_outcome():
    chunks=[[{'count':2,'seconds':2.},{'count':4,'seconds':2.}],
            [{'count':2,'seconds':2.},{'count':4,'seconds':2.}]]
    a=allocate_recorded_batches([.5,.5],[.01,.25],chunks,7,1)
    assert a['selected_batches'].tolist()==[1,2]
    assert a['counts'].tolist()==[2,6]
    assert a['variable_seconds']==7
    assert allocate_recorded_batches([.5,.5],[.01,.25],chunks,4,1) is None


def test_gray_selectors_need_no_conditional_effect_or_target():
    forks=[{'b':b,'entropy_q50':e,'greedy_prefix_mass':m,'greedy':0,
            'selected_tokens':[0,1],'probabilities':{'0':.8,'1':.2},
            'candidate_values':{'0':0.,'1':j}} for b,e,m,j in [(0,1.,1.,1),(4,2.,.01,100),(9,3.,.001,2)]]
    assert gray_selector(forks,'first',1)==0
    assert gray_selector(forks,'entropy',1)==2
    assert gray_selector(forks,'mass_jump',1)==0  # deterministic earliest tie
    assert gray_selector(forks,'random',7)==gray_selector(forks,'random',7)


def test_hidden_proxy_uses_local_states_only():
    out=hidden_state_selector([0,0],[[3,4],[1,1]])
    assert out['selected']==0
    np.testing.assert_allclose(out['local_state_displacement'],[5,np.sqrt(2)])
    with pytest.raises(ValueError):hidden_state_selector([0,0],np.zeros((2,32,2)))
