"""Tiny offline saved-simulation review/reproduction; no pretrained model."""
import importlib.util
import json
from pathlib import Path
import numpy as np
import pandas as pd
from chronos_shape_power import scenario_parameters,seed_rng,draw,statistics

REPO=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('shape_power_review',REPO/'scripts/viz/review_chronos_shape_power.py')
reviewer=importlib.util.module_from_spec(spec);spec.loader.exec_module(reviewer)


def test_finalized_cells_review_and_independent_seed_reproduction(tmp_path):
    root=tmp_path/'sizing';root.mkdir();(root/'profiles').mkdir();cell=root/'cells/context0_N4';cell.mkdir(parents=True)
    reviewer.save(root/'sprint_plan.json',dict(hard_deadline_utc='2099-01-01T00:00:00+00:00',new_science_stop_utc='2099-01-01T00:00:00+00:00'))
    q=np.array([.6,.3,.1]);v=np.array([1.,2.,3.]);sd=np.array([1.,2.,.5]);seed=89
    np.savez_compressed(root/'profiles/0.npz',q=q,decoded_values=v,sd=sd,greedy=0,iqr=2.)
    protocol=dict(seed=seed,cell_order=[dict(context_index=0,N=4),dict(context_index=1,N=4)],
        contexts=[dict(window_id='a',dataset_id='d',series_id='s')],alpha=.025,calibration_repetitions=39,evaluation_repetitions_per_scenario=5)
    reviewer.save(root/'power_protocol.json',protocol)
    for fi,(family,amp,n) in enumerate([('calibration_null',0.,39),('validation_null',0.,5),('scale',.5,5)]):
        p=scenario_parameters(v,q,0,sd,2.,family,amp);rows=[]
        for rep in range(n):
            rows.append(dict(context_index=0,N=4,family=family,amplitude=amp,repetition=rep,**statistics(draw(seed_rng(seed,0,4,fi,rep),4,p,sd),q,0)))
        reviewer.csv(cell/(str(fi)+'_'+family+'_'+str(amp)+'.csv'),rows)
    reviewer.finalize(cell)
    # A pending incomplete cell is not accepted as a second completed context.
    (root/'cells/context1_N4.pending').mkdir()
    reviewer.review(root);summary=json.loads((root/'review/specialization_result_summary.json').read_text())
    assert summary['finalized_cells']==1 and summary['planned_cells']==6
    assert summary['total_simulated_experiments']==49
    results=pd.read_csv(root/'review/power_typeI_by_context_N_metric.csv')
    assert set(results.metric)=={'center_B','covariance_cross_normalized','variance_cross_normalized','any_three_bonferroni',
        'covariance_cross_frob_squared','variance_cross_squared','lag1_covariance_cross'}
    assert len(results)==14 and (root/'review/shape_power_sizing.pdf').is_file()
    reviewer.reproduce(root);receipt=json.loads((root/'reproduction/receipt.json').read_text())
    assert receipt['all_passed'] and receipt['max_absolute_error']<1e-12
    reviewer.checked(root/'review');reviewer.checked(root/'reproduction')
