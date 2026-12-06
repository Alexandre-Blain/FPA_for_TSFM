import numpy as np
import pytest
from analyze_chronos_replication import (balanced_weights,source_indices,
    benchmark_bootstrap,error_arrays,gain_summary,partition_summary)


def test_dataset_equal_weights_preserve_cluster_unit_with_unequal_source_counts():
    datasets=np.array(['a','a','b','b','b','b'])
    w=balanced_weights(datasets)
    assert w.sum()==pytest.approx(1.)
    assert w[datasets=='a'].sum()==pytest.approx(.5)
    assert w[datasets=='b'].sum()==pytest.approx(.5)
    assert np.array([0,2,4,4,4,4])@w==pytest.approx(2.5)
    indices=source_indices(datasets,40,np.random.default_rng(42))
    assert np.all(datasets[indices]==datasets[None,:])


def test_shared_reference_noise_cancels_for_identical_estimators():
    estimates=np.ones((5,4,8))*3
    result=benchmark_bootstrap(estimates,np.array([1.,2.,3.,4.]),np.array([2.,3.,4.,5.]),
        np.ones(4)*50,np.ones(4)*70,np.array(['a','a','b','b']),99,42)
    for column in range(1,5):
        np.testing.assert_array_equal(result['corrected'][:,0],result['corrected'][:,column])
    assert gain_summary(np.ones(5),np.ones((99,5)),4,np.arange(4))['gain']==0


def test_signed_reference_correction_identity_and_no_clipping():
    estimate=np.array([[[1.,2.]]]);ref0=np.array([0.]);ref1=np.array([3.])
    corrected,naive=error_arrays(estimate,ref0,ref1)
    assert corrected[0,0]==pytest.approx(-2.)
    assert naive.mean(2)[0,0]-((ref0[0]-ref1[0])**2/4)==pytest.approx(corrected[0,0])
    summary=gain_summary(np.array([-1.,2.,3.,4.,.1]),np.tile([-1.,2.,3.,4.,.1],(99,1)),4,np.arange(4))
    assert summary['gain'] is None
    assert summary['valid_fraction']==0


def test_natural_comparators_share_resampled_original_draws():
    rng=np.random.default_rng(3);base=rng.normal(size=(4,8));estimates=np.stack([base,base,base,base,base])
    result=benchmark_bootstrap(estimates,np.ones(4),np.zeros(4),np.ones(4)*.1,
        np.ones(4)*.1,np.array(['a','a','b','b']),99,41)
    np.testing.assert_array_equal(result['corrected'][:,0],result['corrected'][:,1])
    np.testing.assert_array_equal(result['corrected'][:,1],result['corrected'][:,2])


def test_panel_retention_is_ratio_of_weighted_normalized_energies():
    rows=[dict(window=dict(dataset_id='a',window_id='x')),dict(window=dict(dataset_id='b',window_id='y'))]
    curves=[dict(kind='retained_mass',level=.9,window_id='x',full=.1,coarse=.1,total=1.,explicit_mass=.9,groups=3),
            dict(kind='retained_mass',level=.9,window_id='y',full=.3,coarse=0.,total=1.,explicit_mass=.9,groups=3)]
    protocol=dict(uncertainty=dict(source_bootstrap=19,seeds=dict(aggregate=3)))
    result=partition_summary(rows,curves,protocol)[0]
    assert result['panel_retention']==pytest.approx(.25)
    assert result['panel_retention']!=pytest.approx(.5)  # different mean of individual ratios
    assert result['mean_loss_over_total']==pytest.approx(.15)
