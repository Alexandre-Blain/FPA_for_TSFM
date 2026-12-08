import itertools,json
import numpy as np
import pandas as pd
import pytest
from analyze_chronos_task_risk import all_scores,checked
from evaluate_chronos_task_risk import curve,method_components
from chronos_task_risk import fit_raw_risk


def test_locked_feature_prediction_ignores_any_future_column():
    x=np.arange(12.)[:,None];y=x[:,0]/3+1
    model=fit_raw_risk(x[:8],y[:8],x[8:],y[8:])
    frame=pd.DataFrame(dict(sga=np.arange(12.),sga_strong=np.arange(12.)+.2,fpa_rq_full=np.arange(12.)+.5,MASE=np.arange(12.)))
    refs=dict(sga=[0,1,2],sga_strong=[.2,1.2,2.2],fpa_rq_full=[.5,1.5,2.5],raw_methods=['sga','fpa_rq_full'])
    models={'toy':dict(features=['sga'],model=model)}
    before,_=all_scores(frame,models,refs);frame['MASE']=frame.MASE.to_numpy()[::-1]*1e8;after,_=all_scores(frame,models,refs)
    for name in before:np.testing.assert_array_equal(before[name],after[name])


def test_evaluation_curve_expected_over_all_tie_permutations():
    loss=np.array([1.,2.,8.,9.]);scores=np.array([0.,0.,1.,1.]);coverage,risk=curve(scores,loss)
    permutations=[[*a,*b] for a in itertools.permutations(loss[:2]) for b in itertools.permutations(loss[2:])]
    expected=np.mean([np.cumsum(a)/np.arange(1,5) for a in permutations],axis=0)
    np.testing.assert_allclose(risk,expected)
    np.testing.assert_allclose(coverage,[.25,.5,.75,1])


def test_joint_method_costs_count_shared_natural_paths_once():
    c=dict(setup_seconds=1.,forecast_seconds=2.,startup_amortized_seconds=3.,sga_original_seconds=4.,
        natural=dict(collection_seconds=4.5,wall_seconds=5.),sga_extra_replay_seconds=6.,sga_extra_graph_seconds=7.,
        forced=dict(collection_seconds=7.5,wall_seconds=8.),allocation_seconds=9.,feature_seconds=10.,review_feature_seconds=11.,paths_forced=640,paths_extra_natural=640)
    passive=method_components('conv_strong_passive',c);combo=method_components('combo',c);capacity=method_components('capacity_control',c)
    assert passive['paths']==700 and combo['paths']==1340 and capacity['paths']==700
    assert combo['total_component_seconds']-passive['total_component_seconds']==17
    assert combo['total_component_seconds']-capacity['total_component_seconds']==8
    assert method_components('sga',c)['total_component_seconds']==10


def test_finalized_analysis_hashes_reject_changed_coefficients(tmp_path):
    import hashlib
    p=tmp_path/'models.json';p.write_text('{"coefficient":[1]}')
    (tmp_path/'complete.json').write_text(json.dumps(dict(status='complete',files={'models.json':hashlib.sha256(p.read_bytes()).hexdigest()})))
    checked(tmp_path);p.write_text('{"coefficient":[2]}')
    with pytest.raises(ValueError):checked(tmp_path)
