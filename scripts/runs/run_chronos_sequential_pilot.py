"""Prepare and supervise the explicitly approved, single-context Chronos pilot.

Preparation does not load a pretrained model. Execute requires a frozen local
manifest and runs one bounded model process tree. No Git writes or downloads.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

REPO=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPO/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
from scientific_batch_store import atomic_json,sha256

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def now():return datetime.now(timezone.utc)
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args],cwd=REPO,encoding='utf-8')
def used_bytes(root):return sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
def stream_seed(config,*parts):
    raw=json.dumps([config['master_seed'],config['seed_namespace'],*parts],separators=(',',':')).encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:8],'little')%(2**63)
def seed_grid(config):
    rows=[]
    for r in range(config['outer_units']):
        for arm in range(2):rows.append(dict(unit=r,stage='prefix',arm=arm,block=None,path=None,seed=stream_seed(config,r,'prefix',arm)))
        for block in range(2):
            for arm in range(2):
                for path in range(config['inner_per_arm_block']):
                    rows.append(dict(unit=r,stage='suffix',arm=arm,block=block,path=path,seed=stream_seed(config,r,'suffix',block,arm,path)))
    if len({r['seed'] for r in rows})!=len(rows):raise ValueError('Stream seed alias')
    return rows

def initialize(root,config_path,start):
    if root.exists():raise FileExistsError('Use a new run root')
    root.mkdir(parents=True)
    config=load(config_path)
    if config['outer_units']!=64 or config['inner_per_arm_block']!=4 or config['horizon']!=32 or config['prefix_length']!=8:
        raise ValueError('This authorization is limited to the proposed R64/n4/H32/D0:8 pilot')
    started=datetime.fromisoformat(start)
    if started.tzinfo is None:raise ValueError('UTC-aware mission start required')
    status=git('status','--short','--untracked-files=all')
    paths=git('diff','HEAD','--name-only').splitlines()+git('ls-files','--others','--exclude-standard').splitlines()
    for name in sorted(set(paths)):
        path=REPO/name
        if path.is_file():
            saved=root/'before_sources'/name;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,saved)
    mission=dict(schema='sequential_pilot_authorization_v1',start_utc=started.isoformat(),
        hard_deadline_utc=(started+timedelta(seconds=config['wall_seconds'])).isoformat(),
        inference_work_deadline_utc=(started+timedelta(seconds=config['wall_seconds']-config['closure_reserved_seconds'])).isoformat(),
        user_authorization="lance t'as 4h de budget pour le pilote",
        interpretation='4h total wall including preparation, inference, review and delivery; proposed R64/n4 and remaining ceilings retained.',
        branch=git('branch','--show-current').strip(),pre_user_commit_HEAD=git('rev-parse','HEAD').strip(),
        initial_status_short=status,initial_changed_paths=sorted(set(paths)),
        initial_index_sha256=sha256(REPO/'.git/index'),config=config)
    atomic_json(root/'mission.json',mission)
    shutil.copy2(config_path,root/'config_at_start.json')
    atomic_json(root/'seed_grid.json',seed_grid(config))
    print('INITIALIZED',root,mission['hard_deadline_utc'],flush=True)

def prepare(root):
    import numpy as np
    from huggingface_hub import snapshot_download
    mission=load(root/'mission.json');config=mission['config']
    if (root/'frozen.json').exists():verify(root);print('FROZEN_ALREADY_VERIFIED');return
    if (now()-datetime.fromisoformat(mission['start_utc'])).total_seconds()>config['preparation_seconds_ceiling']:
        raise RuntimeError('Proposed preparation ceiling exhausted')
    if now()>=datetime.fromisoformat(mission['inference_work_deadline_utc']):raise RuntimeError('Work deadline exhausted')
    source_path=REPO/config['source_protocol'];protocol=load(source_path);history=REPO/config['historical_root']
    sources=protocol['sources'];selected=None;excluded=[]
    cohort={w['window_id']:w for name in ['development_cohort.json','test_cohort.json'] for w in load(history/name)['windows']}
    with np.load(history/'contexts_with_test.npz',allow_pickle=False) as contexts:
        for order,item in enumerate(sources):
            key=item['window_id'];context=contexts[key].copy()
            forecast_file=history/'historical_forecasts'/(key+'.npz')
            if not forecast_file.exists():
                excluded.append(dict(order=order,window_id=key,reason='No historical fixed forecast capture'));continue
            with np.load(forecast_file,allow_pickle=False) as z:forecast=z['forecast'].copy()
            w=cohort[key]
            lag=int(w['lag'])
            if not 0<lag<len(context):raise ValueError('Missing valid original seasonal lag')
            denominator=float(np.mean(abs(context.astype(float)[lag:]-context.astype(float)[:-lag])))
            if context.shape!=(512,) or not np.isfinite(context).all() or forecast.shape!=(32,) or not np.isfinite(forecast).all() or denominator<=0:
                excluded.append(dict(order=order,window_id=key,reason='Technical context/forecast/denominator eligibility'));continue
            digest=hashlib.sha256(context.tobytes()).hexdigest()
            if digest!=w['context_sha256']:raise ValueError('Context checksum changed')
            expected=float(w['seasonal_scale'])
            if denominator!=expected:raise ValueError('Historical MASE denominator differs')
            provenance=next(p for p in load(history/'historical_forecast_provenance.json')['windows'] if p['window_id']==key)
            if sha256(forecast_file)!=provenance['copied_npz_sha256'] or hashlib.sha256(forecast.tobytes()).hexdigest()!=provenance['forecast_sha256']:
                raise ValueError('Historical forecast differs from sealed provenance')
            if sha256(REPO/provenance['old_marker'])!=provenance['marker_sha256']:raise ValueError('Original historical capture marker changed')
            selected=dict(order=order,source={**w,**item},seasonal_lag=lag,seasonal_scale=denominator,
                context_sha256=digest,context_dtype=str(context.dtype),forecast_dtype=str(forecast.dtype),
                forecast_sha256=hashlib.sha256(forecast.tobytes()).hexdigest(),
                historical_forecast_file=str(forecast_file.relative_to(REPO)),historical_forecast_file_sha256=sha256(forecast_file),
                forecast_provenance=provenance,cohort_file_sha256=sha256(history/'development_cohort.json'))
            break
    if selected is None:raise ValueError('No eligible existing context')
    with (root/'inputs.npz').open('xb') as f:np.savez_compressed(f,context=context,forecast=forecast)
    atomic_json(root/'selection.json',dict(selected=selected,technical_exclusions=excluded,
        protocol_path=str(source_path.relative_to(REPO)),protocol_sha256=sha256(source_path),
        contexts_path=str((history/'contexts_with_test.npz').relative_to(REPO)),
        contexts_file_sha256=sha256(history/'contexts_with_test.npz'),selection_uses_performance=False))
    snapshot=Path(snapshot_download(config['model_id'],revision=config['model_revision'],local_files_only=True))
    files={p.name:dict(path=str(p),sha256=sha256(p),bytes=p.stat().st_size) for p in sorted(snapshot.iterdir()) if p.is_file()}
    if not any(n.endswith(('.safetensors','.bin')) for n in files):raise ValueError('Missing local model weights')
    atomic_json(root/'model_cache.json',dict(snapshot=str(snapshot),revision=config['model_revision'],files=files))
    relevant=[Path(__file__),REPO/'scripts/runs/collect_chronos_sequential_pilot.py',
        REPO/'code/chronos_fpa/core/chronos_sequential_sampler.py',REPO/'code/chronos_fpa/analysis/chronos_sequential_pilot_analysis.py',
        REPO/'code/chronos_fpa/core/chronos_decoding.py',REPO/'code/chronos_fpa/core/chronos_io.py',
        REPO/'code/chronos_fpa/core/chronos_exploratory.py',REPO/'code/chronos_fpa/runtime/ensemble_store.py',
        REPO/'code/chronos_fpa/runtime/results_io.py',REPO/'code/chronos_fpa/runtime/scientific_batch_store.py',
        REPO/'code/chronos_fpa/runtime/windows_job.py',
        REPO/'scripts/viz/analyze_chronos_sequential_pilot.py',REPO/'scripts/viz/progress_chronos_sequential_pilot.py',
        REPO/'tests/chronos_fpa/unit/test_sequential_sampler.py',REPO/'tests/chronos_fpa/unit/test_sequential_pilot_analysis.py',
        REPO/'tests/chronos_fpa/integration/test_sequential_chronos_pilot.py']
    hashes={}
    for path in relevant:
        name=path.relative_to(REPO).as_posix();hashes[name]=sha256(path)
        saved=root/'source_at_collection'/name;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,saved)
    packages={n:importlib.metadata.version(n) for n in ['numpy','pandas','torch','transformers','huggingface-hub']}
    atomic_json(root/'environment.json',dict(python=sys.version,packages=packages,platform=sys.platform,
         local_only=True,device='cpu',dtype=config['dtype'],logical_cpus=os.cpu_count(),disk_free_bytes=shutil.disk_usage(root).free))
    atomic_json(root/'source_manifest.json',hashes)
    frozen=['mission.json','config_at_start.json','seed_grid.json','inputs.npz','selection.json','model_cache.json','source_manifest.json','environment.json']
    atomic_json(root/'frozen.json',dict(schema='single_context_pilot_frozen_v1',utc=now().isoformat(),
         files={n:sha256(root/n) for n in frozen},new_model_calls_before_freeze=0))
    print('PREPARED',selected['source']['dataset_id'],selected['source']['series_id'],flush=True)

def verify(root):
    freeze=load(root/'frozen.json')
    for name,digest in freeze['files'].items():
        if sha256(root/name)!=digest:raise ValueError('Frozen input changed: '+name)
    for name,digest in load(root/'source_manifest.json').items():
        if sha256(REPO/name)!=digest:raise ValueError('Frozen source changed: '+name)
    for name,item in load(root/'model_cache.json')['files'].items():
        if sha256(Path(item['path']))!=item['sha256']:raise ValueError('Pinned local model file changed: '+name)

def execute(root):
    from windows_job import WindowsJobProcess
    verify(root);mission=load(root/'mission.json');config=mission['config']
    if (root/'collection_complete.json').exists():raise RuntimeError('Collection already finalized; no rerun')
    tests=load(root/'offline_gate.json')
    if tests['status']!='pass':raise RuntimeError('Offline test gate absent')
    attempts=root/'attempts';attempts.mkdir(exist_ok=True)
    if not list(attempts.glob('model_*.json')) and (now()-datetime.fromisoformat(mission['start_utc'])).total_seconds()>config['preparation_seconds_ceiling']:
        raise RuntimeError('First model admission after proposed preparation ceiling')
    charged=sum(load(p).get('wall_seconds',load(p)['allocated_seconds']) for p in attempts.glob('model_*.json'))
    work_deadline=datetime.fromisoformat(mission['inference_work_deadline_utc'])
    remaining=min(config['model_seconds_ceiling']-charged,(work_deadline-now()).total_seconds()-30)
    if remaining<30:raise RuntimeError('No authorized model budget remains')
    label='model_'+now().strftime('%Y%m%dT%H%M%S%fZ');receipt=attempts/(label+'.json');log_path=attempts/(label+'.log')
    command=[str(REPO/'.venv/Scripts/python.exe'),'-u',str(REPO/'scripts/runs/collect_chronos_sequential_pilot.py'),
             '--root',str(root),'--seconds',str(remaining-10)]
    record=dict(status='running',start_utc=now().isoformat(),allocated_seconds=remaining,command=command,
        log=log_path.relative_to(root).as_posix(),memory_limit_bytes=config['job_memory_bytes_ceiling'])
    atomic_json(receipt,record)
    env=dict(os.environ,HF_HUB_OFFLINE='1',HF_DATASETS_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',
        CUDA_VISIBLE_DEVICES='',TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    begin=time.perf_counter();job=None;code=None;status='error';peak=0;last=-10.
    try:
        with log_path.open('w',encoding='utf-8') as log:
            job=WindowsJobProcess(command,REPO,env,log,memory_limit=config['job_memory_bytes_ceiling'])
            record['supervised_pid']=job.pid;atomic_json(receipt,record)
            while True:
                elapsed=time.perf_counter()-begin;code=job.poll();peak=max(peak,job.peak_job_memory())
                if code is not None:status='complete' if code==0 else 'failed';break
                if elapsed>=remaining-2 or now()>=work_deadline:status='timeout';job.kill();job.wait();break
                if elapsed-last>=10:
                    size=used_bytes(root)
                    if size>=config['artifact_bytes_ceiling']-4*1024**2:status='artifact_limit';job.kill();job.wait();break
                    record.update(heartbeat_seconds=elapsed,artifact_bytes=size,peak_job_memory_bytes=peak)
                    atomic_json(receipt,record);last=elapsed
                time.sleep(.25)
    finally:
        if job is not None:job.close()
        record.update(status=status,exit_code=code,wall_seconds=time.perf_counter()-begin,end_utc=now().isoformat(),peak_job_memory_bytes=peak)
        atomic_json(receipt,record)
    print(json.dumps(record,indent=2),flush=True)
    if status!='complete':raise SystemExit(1)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--initialize',action='store_true');p.add_argument('--start-utc')
    p.add_argument('--config',type=Path,default=REPO/'configs/chronos_sequential/pilot_real_v1.json')
    p.add_argument('--prepare',action='store_true');p.add_argument('--execute',action='store_true');p.add_argument('--verify',action='store_true')
    a=p.parse_args();root=a.root.resolve()
    if not root.is_relative_to(REPO/'result'):raise ValueError('A dedicated ignored result root is required')
    if a.initialize:initialize(root,a.config,a.start_utc)
    if a.prepare:prepare(root)
    if a.verify:verify(root);print('FROZEN_VERIFIED')
    if a.execute:execute(root)
