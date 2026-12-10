import numpy as np
import pytest
from chronos_offline_risk_features import context_signal,future_signal,source_folds,crossfit_risk
from diagnose_chronos_sequential_sga import graph_summary
from chronos_discovery import dtw_distance,sga_author_code
from extend_chronos_sequential_controls import mst_mean,integer_allocation
from chronos_whitebox_topology import mst_lengths


def test_context_features_are_finite_constant_and_ties_are_explicit():
    result=context_signal(np.ones(512),1,24)
    assert np.isfinite(list(result.values())).all()
    assert result['ctx_tied_triples']==1
    assert result['ctx_permutation_entropy']==0
    assert result['ctx_spectral_entropy']==0


def test_future_haar_energy_has_parseval_and_permutation_invariance():
    x=np.arange(128,dtype=float).reshape(4,32)/10
    a=future_signal(x,2)
    b=future_signal(x[[2,0,3,1]],2)
    for k in a:assert a[k]==pytest.approx(b[k],abs=1e-10)
    residual=(x/2).sum(1)/np.sqrt(32)
    assert sum(a[f'band_energy{i}'] for i in range(5))+np.mean(residual**2)==pytest.approx(np.mean(np.sum((x/2)**2,axis=1)))
    with pytest.raises(ValueError):future_signal(x,0)


def test_source_folds_keep_all_origins_together_and_target_cannot_leak():
    ds=np.repeat(['a','b'],24);sources=np.tile(np.repeat(np.arange(12).astype(str),2),2)
    folds=source_folds(ds,sources)
    for d in ['a','b']:
        for s in np.unique(sources):assert len(np.unique(folds[(ds==d)&(sources==s)]))==1
    x=np.arange(48*3,dtype=float).reshape(48,3)/100
    y=np.arange(48,dtype=float)/10
    a,fold,models=crossfit_risk(x,y,ds,sources,[.1,10.])
    changed=y.copy();changed[fold==0]+=1000
    b,_,_=crossfit_risk(x,changed,ds,sources,[.1,10.])
    np.testing.assert_array_equal(a[fold==0],b[fold==0])
    assert all(m['train']+m['validation']+m['evaluation']==48 for m in models)


def test_exact_sga_order_counterexample_and_native_port_parity():
    paths=np.repeat(np.array([0.,.4,.8])[:,None],4,axis=1)
    entropy=np.ones_like(paths)
    distance=np.array([[[dtw_distance(a,b)/4 for b in paths] for a in paths]])
    a=graph_summary(paths,entropy,1,np.array([0,1,2]),.25,distance)
    b=graph_summary(paths,entropy,1,np.array([1,0,2]),.25,distance)
    assert a['score']==pytest.approx(sga_author_code(paths,entropy,1)['sga_author_code'])
    assert a['score']!=b['score']
    assert a['nodes']==3 and b['nodes']==2
    assert a['possible_graph_paths']>=a['observed_graph_paths']


def test_large_cloud_mst_matches_reference_and_stability_bound():
    points=np.array([[0,0],[1,0],[1,1],[0,1]],float)
    d=np.linalg.norm(points[:,None]-points[None,:],axis=-1)
    assert mst_mean(d)==pytest.approx(mst_lengths(d).mean())
    delta=.01;perturbed=d+delta*(1-np.eye(4))
    assert abs(mst_mean(d)-mst_mean(perturbed))<=delta+1e-14
    large=np.abs(np.arange(20)[:,None]-np.arange(20)[None,:])
    assert mst_mean(large)==1
    counts=integer_allocation([.01,.09,.3,.6],96)
    assert counts.sum()==96 and np.min(counts)>=2
