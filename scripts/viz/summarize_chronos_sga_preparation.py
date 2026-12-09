"""Verify native window provenance, refresh the planning estimate and seal implementation."""
from __future__ import annotations

import argparse
from datetime import datetime,timezone
import json
import importlib.metadata
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap
from chronos_sga_reproduction import read_json,write_json,sha,finalized,pending_directory,seal,historical_cost,frozen_source_path


def summarize(root):
    import numpy as np
    import pyarrow.parquet as pq
    from omegaconf import OmegaConf
    complete=read_json(root/'preparation_complete.json')
    sys.path.insert(0,complete['author_path'])
    from src.utils.load_data import _target_columns,_window_series,_load_ett_records
    from src.utils.seasonal_error import compute_seasonal_error
    estimates=[]
    for inv in complete['datasets']:
        name=inv['name'];directory=root/'datasets'/name
        if not finalized(directory):raise ValueError('Dataset not finalized')
        cfg=OmegaConf.create(read_json(directory/'author_config.json'))
        with np.load(directory/'inputs.npz') as z:
            contexts=z['contexts'].copy();lengths=z['lengths'].copy();seasonal=z['seasonal_errors'].copy()
        with np.load(directory/'sealed_targets.npz') as z:targets=z['targets'].copy()
        windows=read_json(directory/'windows.json')
        output=root/'window_provenance'/name
        identity=dict(dataset_marker=sha(directory/'complete.json'),stage='native_window_provenance')
        if not finalized(output,identity):
            if name=='ett_hourly':records=_load_ett_records(cfg)
            else:
                records=[]
                for source in inv['source_files']:
                    records.extend(pq.read_table(frozen_source_path(root,source)).to_pylist())
            rows=[];i=0
            for record_index,item in enumerate(records):
                for column in _target_columns(item,cfg):
                    if column not in item:continue
                    values=item[column]
                    context,target=_window_series(values,cfg.prediction_length,cfg.context_length)
                    if context is None:continue
                    sid=item.get('id',item.get('item_id',record_index))
                    if cfg.target_col=='all':sid=f'{sid}:{column}'
                    if sid!=windows[i]['id']:raise ValueError('Native row/channel order differs')
                    np.testing.assert_array_equal(contexts[i,-len(context):],np.asarray(context,dtype=np.float32))
                    np.testing.assert_array_equal(targets[i],np.asarray(target,dtype=np.float32))
                    np.testing.assert_equal(seasonal[i],compute_seasonal_error(context,freq=inv['frequency']))
                    origin=len(values)-cfg.prediction_length
                    timestamps=item.get('timestamp')
                    rows.append(dict(index=i,id=sid,record_index=record_index,target_column=column,
                        full_series_length=len(values),context_start=max(0,origin-512),forecast_origin=origin,
                        context_length=len(context),horizon=len(target),
                        origin_timestamp=str(timestamps[origin]) if timestamps is not None else None,
                        last_timestamp=str(timestamps[-1]) if timestamps is not None else None,
                        context_sha256=windows[i]['context_sha256']))
                    i+=1
            if i!=len(windows):raise ValueError('Native series count mismatch')
            pending=pending_directory(output)
            write_json(pending/'windows.json',rows)
            write_json(pending/'checks.json',dict(series=i,contexts_exact=True,targets_exact=True,seasonal_errors_exact=True,
                                                 native_order_exact=True,inference_calls=0))
            seal(pending,output,identity)
            del records
        cost=historical_cost(len(windows),inv['horizon'],lengths)
        estimates.append(dict(dataset=name,series=len(windows),horizon=inv['horizon'],**cost))
    totals={key:sum(x[key] for x in estimates) for key in ['generation_compute_paths','generated_positions',
        'historical_fast_seconds','historical_slow_seconds','planning_upper_seconds','raw_array_bytes_estimate']}
    estimates_path=root/'cost_estimate.json'
    write_json(estimates_path,dict(datasets=estimates,totals=totals,baseline_notes=[
        'Fast scenario: old FP32 Traffic generation 639.2477743s / (17140 paths * 24 steps).',
        'Slow scenario: old BF16 five-source H48 validation 283.3591308s / (600 compute paths * 48 steps), including loading/attempt costs.',
        'Upper planning scenario: slow * 1.5 + 300s per dataset; not a confidence bound or new-environment measurement.',
        'New batch64, short-context and pinned-library performance remains unmeasured; observations may fall outside this envelope.'],
        planning_execution_artifact_bytes=totals['raw_array_bytes_estimate']*8,
        memory_limit_proposal_bytes=12*2**30,model_inference_calls=0))
    archive_files={}
    for inv in complete['datasets']:
        for source in inv['source_files']:
            original=frozen_source_path(root,source)
            suffix='.csv' if source['path'].lower().endswith('.csv') else '.parquet'
            target=root/'raw_archive'/f"{source['sha256']}{suffix}"
            target.parent.mkdir(exist_ok=True)
            if target.exists() and sha(target)!=source['sha256']:
                raise ValueError('Owned raw archive was modified; refusing overwrite')
            if not target.exists():shutil.copyfile(original,target)
            if sha(target)!=source['sha256']:raise ValueError('Raw archival copy failed integrity')
            archive_files[source['sha256']]=dict(relative_path=target.relative_to(root).as_posix(),bytes=source['bytes'],original_path=source['path'])
    write_json(root/'raw_archive/index.json',dict(status='verified_owned_raw_copies',files=archive_files))
    implementation=['configs/sga_reproduction/panel_v1.json','configs/sga_reproduction/requirements.txt',
        'code/chronos_fpa/pipeline/chronos_sga_reproduction.py','scripts/runs/prepare_chronos_sga_reproduction.py',
        'scripts/runs/run_chronos_sga_reproduction.py','scripts/viz/audit_chronos_sga_reproduction.py',
        'scripts/viz/summarize_chronos_sga_preparation.py','code/chronos_fpa/runtime/windows_job.py',
        'tests/chronos_fpa/unit/test_sga_reproduction.py']
    prior=root/'ready_for_budget.json'
    if prior.exists():
        archive=root/'readiness_versions'/sha(prior)
        archive.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(prior,archive/'ready_for_budget.json')
        if (root/'source_snapshot').exists():
            shutil.copytree(root/'source_snapshot',archive/'source_snapshot',dirs_exist_ok=True)
    versions={d.metadata['Name']:d.version for d in importlib.metadata.distributions()}
    write_json(root/'final_environment_versions.json',versions)
    for name in implementation:
        target=root/'source_snapshot'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/name,target)
    evidence=['preparation_complete.json','panel.json','model_snapshot.json','author_sources.json',
              'environment_versions.json','final_environment_versions.json','environment.freeze.txt','cost_estimate.json',
              'paper_reference_verification.json']
    evidence += [p.relative_to(root).as_posix() for p in (root/'window_provenance').rglob('complete.json')]
    evidence += [p.relative_to(root).as_posix() for p in (root/'source_snapshot').rglob('*') if p.is_file()]
    evidence += [p.relative_to(root).as_posix() for p in (root/'raw_archive').rglob('*') if p.is_file()]
    write_json(root/'ready_for_budget.json',dict(status='ready_for_budget_review',created_utc=datetime.now(timezone.utc).isoformat(),
        inference_calls=0,implementation_files={p:sha(ROOT/p) for p in implementation},
        evidence_files={p:sha(root/p) for p in evidence}))
    # This file is a proposal, deliberately not an authorization.
    write_json(root/'budget_template_NOT_APPROVED.json',dict(researcher_approved=False,
        preparation_sha256=sha(root/'ready_for_budget.json'),stage='campaign',max_wall_seconds=None,
        max_model_process_seconds=None,max_artifact_bytes=None))
    write_json(root/'pilot_budget_PROPOSED_NOT_APPROVED.json',dict(researcher_approved=False,
        preparation_sha256=sha(root/'ready_for_budget.json'),stage='pilot_first_batch',max_wall_seconds=1200,
        max_model_process_seconds=900,max_artifact_bytes=2*2**30))
    print(json.dumps(dict(totals=totals,status='ready_for_budget_review'),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True)
    summarize(p.parse_args().root.resolve())
