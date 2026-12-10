"""Read finalized single-context pairs and independently regenerate losses."""
from __future__ import annotations
from pathlib import Path
import argparse
from datetime import datetime,timezone
import json
import sys
import tempfile
import time
REPO=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(REPO/'code/chronos_fpa'),str(REPO/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from chronos_sequential_pilot_analysis import summarize_losses
from ensemble_store import read_object
from scientific_batch_store import atomic_json,sha256
from collect_chronos_sequential_pilot import read_pair,losses
from run_chronos_sequential_pilot import verify
from results_io import publish_directory

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def analyze(root):
    root=root.resolve();verify(root)
    final_directory=root/'analysis'
    if final_directory.exists():raise FileExistsError('Do not overwrite a finalized analysis')
    mission=load(root/'mission.json');config=mission['config'];selected=load(root/'selection.json')['selected']
    with np.load(root/'inputs.npz',allow_pickle=False) as a:forecast=a['forecast'].copy()
    z=[];prefix=[];suffix=[];rows=[];hashes={};probability=[]
    for r in range(config['outer_units']):
        record=read_pair(root,r)
        if record is None:continue
        _,arrays=read_object(root/'ensembles'/record['ensembles']['suffix']['task_id'])
        recomputed=losses(arrays,forecast,selected['seasonal_scale'],config['inner_per_arm_block'])
        for key in ['z','prefix','suffix']:
            np.testing.assert_array_equal(np.asarray(recomputed[key]),np.asarray(record['losses'][key]))
        z.append(recomputed['z']);prefix.append(recomputed['prefix']);suffix.append(recomputed['suffix'])
        rows.append(r);hashes[f'unit{r:04d}']=sha256(root/'units'/f'unit{r:04d}'/'complete.json')
        for stage in ['prefix','suffix']:
            m,a=read_object(root/'ensembles'/record['ensembles'][stage]['task_id'])
            probability.append(dict(unit=r,stage=stage,generated_tokens=int(a['q_sel'].size),
                min_p_sel=float(np.min(a['p_sel'])),min_q_sel=float(np.min(a['q_sel'])),
                max_q50_mass_error=float(np.max(abs(a['q50_raw_mass']-1))),
                mean_top50_p_mass=float(np.mean(a['top50_p_mass'])),
                mean_q50_entropy=float(np.mean(a['entropy_q50'])),
                min_support=int(a['q50_support_count'].min()),max_support=int(a['q50_support_count'].max())))
    if len(z)<2:raise ValueError('At least two finalized independent pairs needed for descriptive variance')
    summary=summarize_losses(np.asarray(z),dict(prefix=np.asarray(prefix),suffix=np.asarray(suffix)))
    for row,r in zip(summary['unit_rows'],rows):row['outer_pair']=r
    summary.update(status='complete' if len(z)==config['outer_units'] else 'partial',window=selected['source'],
        fixed_forecast_sha256=selected['forecast_sha256'],MASE_scale=selected['seasonal_scale'],
        interpretation='Internal model-law revelation for one historical development context; no real-error ranking or cross-source claim.',
        unit_ids=rows,new_draws_by_analysis=0,
        actual_model_parity=load(root/'actual_model_parity.json') if (root/'actual_model_parity.json').exists() else None)
    destination=Path(tempfile.mkdtemp(prefix='.pending-analysis-',dir=root))
    pd.DataFrame(summary.pop('unit_rows')).to_csv(destination/'per_outer_pair.csv',index=False,lineterminator='\n')
    pd.DataFrame(probability).to_csv(destination/'probability_audit.csv',index=False,lineterminator='\n')
    pd.DataFrame(summary['n_extrapolation']).to_csv(destination/'precision_sizing.csv',index=False,lineterminator='\n')
    atomic_json(destination/'summary.json',summary)
    atomic_json(destination/'complete.json',dict(status='complete',utc=datetime.now(timezone.utc).isoformat(),
        finalized_pairs=len(z),unit_completion_sha256=hashes,
        files={p.name:sha256(p) for p in destination.iterdir() if p.is_file()},
        new_model_calls=0,new_random_draws=0))
    publish_directory(destination,final_directory)
    print(json.dumps({k:summary[k] for k in ['status','outer_pairs','D_cross_product','MC_SE_descriptive',
          'relative_MC_SE_descriptive','conditional_inner_noise_unbiased','outer_signal_variance_C_signed',
          'n_extrapolation_components_valid']},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    analyze(p.parse_args().root)
