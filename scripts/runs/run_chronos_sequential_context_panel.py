"""Bound the approved two-context extension without changing frozen pilot code.

Each child uses the original prepare, collection and analysis implementation.
Only finalized child checkpoints may be analyzed. No downloads or Git writes.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
import time

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'scripts/runs'), str(REPO / 'code/chronos_fpa')]
import bootstrap  # noqa: E402,F401
import run_chronos_sequential_pilot as original  # noqa: E402
from scientific_batch_store import atomic_json, sha256  # noqa: E402


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def now():
    return datetime.now(timezone.utc)


def used_bytes(root):
    return sum(p.stat().st_size for p in Path(root).rglob('*') if p.is_file())


def charged_attempts(paths):
    """An unfinished receipt consumes its whole allocation, never its heartbeat."""
    total = 0.
    for path in paths:
        value = load(path)
        charge = value.get('wall_seconds', value['allocated_seconds'])
        if not isinstance(charge, (int, float)) or not 0 <= charge < float('inf'):
            raise ValueError('Invalid model-wall receipt')
        total += charge
    return total


def validate_selection(protocol, config):
    if config['source_ranks'] != [1, 2] or len(config['source_windows']) != 2:
        raise ValueError('Authorization is exactly the two next original C sources')
    selected = []
    for rank, expected in zip(config['source_ranks'], config['source_windows']):
        item = protocol['sources'][rank]
        if item['window_id'] != expected:
            raise ValueError('Original source rank/window changed')
        selected.append(dict(original_source_rank=rank, source=item))
    return selected


def validate_seed_streams(grids):
    rows = [r for grid in grids for r in grid]
    for modulus, label in [(2**63, '63-bit'), (2**32, 'low-32-bit')]:
        seeds = [int(r['seed']) % modulus for r in rows]
        if len(set(seeds)) != len(seeds):
            raise ValueError(label + ' seed alias across baseline and planned contexts')
    return dict(status='pass', streams=len(rows), unique_63bit=len(rows),
                unique_low32bit=len(rows), scope='Baseline plus both prospectively fixed contexts; no CRN')


def relevant_paths():
    return [Path(__file__), REPO / 'configs/chronos_sequential/context_panel_v1.json',
            REPO / 'tests/chronos_fpa/integration/test_sequential_context_panel.py',
            REPO / 'scripts/viz/analyze_chronos_sequential_context_panel.py']


def resource_preflight():
    """Admission uses real Windows physical/commit availability, never a guess."""
    import ctypes
    from ctypes import wintypes
    if os.name != 'nt':
        raise RuntimeError('This panel requires the authorized local Windows machine')
    class MemoryStatus(ctypes.Structure):
        _fields_ = [('length', wintypes.DWORD), ('memory_load_percent', wintypes.DWORD)] + [
            (name, ctypes.c_ulonglong) for name in ['total_physical', 'available_physical',
            'total_commit', 'available_commit', 'total_virtual', 'available_virtual', 'available_extended_virtual']]
    value = MemoryStatus()
    value.length = ctypes.sizeof(value)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
        raise ctypes.WinError()
    record = {name: int(getattr(value, name)) for name, _ in value._fields_}
    record.update(utc=now().isoformat(), minimum_available_physical_bytes=512 * 1024**2,
                  minimum_available_commit_bytes=2 * 1024**3)
    record['status'] = 'pass' if value.available_physical >= 512 * 1024**2 and value.available_commit >= 2 * 1024**3 else 'insufficient_resources'
    return record


def prepare(root, config_path, start_utc):
    if (root / 'panel_frozen.json').exists():
        verify(root)
        print('PANEL_ALREADY_FROZEN', flush=True)
        return
    root.mkdir(parents=True, exist_ok=True)
    if (root / 'contexts').exists() or (root / 'panel_mission.json').exists():
        raise RuntimeError('Partial preparation requires review; refusing to replace child inputs')
    config = load(config_path)
    start = datetime.fromisoformat(start_utc)
    if start.tzinfo is None:
        raise ValueError('Timezone-aware start required')
    deadline = min(start + timedelta(seconds=config['extension_seconds_ceiling']),
                   datetime.fromisoformat(config['global_hard_deadline_utc']))
    work_deadline = deadline - timedelta(seconds=config['closure_reserved_seconds'])
    if now() >= work_deadline:
        raise RuntimeError('No extension work time remains')
    protocol_path = REPO / config['source_protocol']
    protocol = load(protocol_path)
    selection = validate_selection(protocol, config)
    baseline = REPO / config['baseline_root']
    original.verify(baseline)
    if load(baseline / 'complete.json')['status'] != 'complete':
        raise ValueError('Baseline is not sealed')
    base_config = load(REPO / config['base_config'])
    if any(base_config[k] != v for k, v in [('outer_units', 64), ('inner_per_arm_block', 4),
                                          ('horizon', 32), ('prefix_length', 8)]):
        raise ValueError('Base R64/n4/H32/t8 grid changed')
    old_attempts = sorted((baseline / 'attempts').glob('model_*.json'))
    prior_charge = charged_attempts(old_attempts)
    if prior_charge >= config['cumulative_model_seconds_ceiling']:
        raise RuntimeError('Cumulative model budget already exhausted')
    children = []
    grids = [load(baseline / 'seed_grid.json')]
    for selected in selection:
        rank = selected['original_source_rank']
        child = root / 'contexts' / f'source{rank:03d}'
        child.mkdir(parents=True)
        filtered = child / 'source_protocol.json'
        atomic_json(filtered, dict(schema='prospectively_fixed_single_C_source_v1',
            original_protocol=str(protocol_path.relative_to(REPO)), original_protocol_sha256=sha256(protocol_path),
            original_source_rank=rank, sources=[selected['source']]))
        cfg = {**base_config, 'master_seed': config['master_seed'],
            'seed_namespace': config['seed_namespace'] + ':' + selected['source']['window_id'],
            'source_protocol': str(filtered.relative_to(REPO)),
            'wall_seconds': config['extension_seconds_ceiling'],
            'closure_reserved_seconds': config['closure_reserved_seconds'],
            'model_seconds_ceiling': config['cumulative_model_seconds_ceiling'],
            'prefix_selection': 'single prospectively fixed original C source; no replacement'}
        mission = dict(schema='single_context_panel_child_v1', start_utc=start.isoformat(),
            hard_deadline_utc=deadline.isoformat(), inference_work_deadline_utc=work_deadline.isoformat(),
            user_authorization="test sur un peu plus de contexte pour avoir une meilleur vue d'ensenmble",
            original_source_rank=rank, parent_root=str(root.relative_to(REPO)), config=cfg)
        atomic_json(child / 'mission.json', mission)
        atomic_json(child / 'config_at_start.json', cfg)
        grid = original.seed_grid(cfg)
        grids.append(grid)
        atomic_json(child / 'seed_grid.json', grid)
        children.append(dict(**selected, root=str(child.relative_to(root))))
    seed_audit = validate_seed_streams(grids)
    atomic_json(root / 'seed_alias_audit.json', seed_audit)
    # All streams and fixed ranks are checked before either local model is admitted.
    for child in children:
        original.prepare(root / child['root'])
    manifest = dict(schema='sequential_context_panel_authorization_v1',
        start_utc=start.isoformat(), hard_deadline_utc=deadline.isoformat(),
        inference_work_deadline_utc=work_deadline.isoformat(),
        user_authorization="test sur un peu plus de contexte pour avoir une meilleur vue d'ensenmble",
        selection_rule='Original frozen C source ranks 1 and 2, fixed before new results; baseline rank 0 reused',
        baseline_root=config['baseline_root'], baseline_model_wall_seconds=prior_charge,
        children=children, config=config, new_model_calls_before_freeze=0)
    atomic_json(root / 'panel_mission.json', manifest)
    atomic_json(root / 'config_at_start.json', config)
    baseline_names = ['complete.json', 'frozen.json', 'source_manifest.json', 'seed_grid.json',
        'delivery_manifest.json', 'artifact_inventory.json', 'actual_model_parity.json',
        'collection_complete.json', 'analysis/summary.json', 'analysis/complete.json']
    frozen_files = {str((baseline / n).relative_to(REPO)): sha256(baseline / n) for n in baseline_names}
    frozen_files.update({str(p.relative_to(REPO)): sha256(p) for p in old_attempts})
    for child in children:
        for name in ['frozen.json', 'source_protocol.json']:
            path = root / child['root'] / name
            frozen_files[str(path.relative_to(REPO))] = sha256(path)
    for name in ['panel_mission.json', 'config_at_start.json', 'seed_alias_audit.json']:
        path = root / name
        frozen_files[str(path.relative_to(REPO))] = sha256(path)
    frozen_files.update({str(p.relative_to(REPO)): sha256(p) for p in relevant_paths()})
    atomic_json(root / 'panel_frozen.json', dict(schema='sequential_context_panel_frozen_v1',
        utc=now().isoformat(), files=frozen_files, new_model_calls_before_freeze=0))
    verify(root)
    print('PANEL_PREPARED', [c['source']['series_id'] for c in children], flush=True)


def verify(root):
    for name, digest in load(root / 'panel_frozen.json')['files'].items():
        if sha256(REPO / name) != digest:
            raise ValueError('Frozen panel evidence changed: ' + name)
    mission = load(root / 'panel_mission.json')
    original.verify(REPO / mission['baseline_root'])
    grids = [load(REPO / mission['baseline_root'] / 'seed_grid.json')]
    for child in mission['children']:
        directory = root / child['root']
        original.verify(directory)
        grids.append(load(directory / 'seed_grid.json'))
    validate_seed_streams(grids)


def budget_allocation(mission, attempt_paths, unattempted_count, seconds_until_work_deadline):
    charged = mission['baseline_model_wall_seconds'] + charged_attempts(attempt_paths)
    remaining = min(mission['config']['cumulative_model_seconds_ceiling'] - charged,
                    seconds_until_work_deadline - 30.)
    return max(0., remaining / unattempted_count), charged


def run_worker(root, child, mission, allocation):
    from windows_job import WindowsJobProcess
    cfg = mission['config']
    work_deadline = datetime.fromisoformat(mission['inference_work_deadline_utc'])
    directory = root / child['root']
    attempts = root / 'attempts'
    attempts.mkdir(exist_ok=True)
    label = f"source{child['original_source_rank']:03d}_" + now().strftime('%Y%m%dT%H%M%S%fZ')
    receipt, log_path = attempts / (label + '.json'), attempts / (label + '.log')
    resource = resource_preflight()
    resource_dir = root / 'resource_preflights'
    resource_dir.mkdir(exist_ok=True)
    atomic_json(resource_dir / (label + '.json'), resource)
    if resource['status'] != 'pass':
        raise RuntimeError('Available physical/commit memory below predeclared admission threshold')
    command = [str(REPO / '.venv/Scripts/python.exe'), '-u',
        str(REPO / 'scripts/runs/collect_chronos_sequential_pilot.py'),
        '--root', str(directory), '--seconds', str(allocation - 10)]
    record = dict(status='running', child_root=child['root'], original_source_rank=child['original_source_rank'],
        start_utc=now().isoformat(), allocated_seconds=allocation, command=command,
        log=log_path.relative_to(root).as_posix(), memory_limit_bytes=cfg['job_memory_bytes_ceiling'])
    atomic_json(receipt, record)
    env = dict(os.environ, HF_HUB_OFFLINE='1', HF_DATASETS_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
        HF_HUB_DISABLE_TELEMETRY='1', CUDA_VISIBLE_DEVICES='', TOKENIZERS_PARALLELISM='false',
        OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    begin = time.perf_counter()
    job = None
    status, code, peak, last = 'error', None, 0, -10.
    try:
        with log_path.open('w', encoding='utf-8') as log:
            job = WindowsJobProcess(command, REPO, env, log, memory_limit=cfg['job_memory_bytes_ceiling'])
            record['supervised_pid'] = job.pid
            atomic_json(receipt, record)
            while True:
                elapsed = time.perf_counter() - begin
                code = job.poll()
                peak = max(peak, job.peak_job_memory())
                if code is not None:
                    status = 'complete' if code == 0 else 'failed'
                    break
                if elapsed >= allocation - 2 or now() >= work_deadline:
                    status = 'budget_stop'
                    job.kill()
                    job.wait()
                    break
                if elapsed - last >= 10:
                    occupied = cfg['prior_conservative_artifact_bytes'] + used_bytes(root)
                    occupied += sum(p.stat().st_size for p in relevant_paths())
                    if occupied >= cfg['artifact_bytes_ceiling'] - cfg['closure_output_reserve_bytes']:
                        status = 'artifact_limit'
                        job.kill()
                        job.wait()
                        break
                    record.update(heartbeat_seconds=elapsed, conservative_artifact_bytes=occupied,
                                  peak_job_memory_bytes=peak)
                    atomic_json(receipt, record)
                    last = elapsed
                time.sleep(.25)
    finally:
        if job is not None:
            job.close()
        record.update(status=status, exit_code=code, wall_seconds=time.perf_counter() - begin,
                      end_utc=now().isoformat(), peak_job_memory_bytes=peak)
        # A worker's own prospective time guard can finish before the supervisor.
        if status == 'failed' and log_path.exists():
            text = log_path.read_text(encoding='utf-8', errors='replace').rstrip()
            if text.endswith('InterruptedError: Authorized worker time exhausted; finalized pairs preserved'):
                record['status'] = 'budget_stop'
        atomic_json(receipt, record)
    return record


def execute(root):
    if (root / 'execution_complete.json').exists():
        raise RuntimeError('Panel execution already finalized; no rerun')
    verify(root)
    if load(root / 'offline_gate.json').get('status') != 'pass':
        raise RuntimeError('Passing offline gate required')
    mission = load(root / 'panel_mission.json')
    work_deadline = datetime.fromisoformat(mission['inference_work_deadline_utc'])
    events = []
    for index, child in enumerate(mission['children']):
        verify(root)  # Covers child inputs, model cache, shared original code, baseline and panel code.
        previous = sorted((root / 'attempts').glob('*.json')) if (root / 'attempts').exists() else []
        already = [p for p in previous if load(p)['child_root'] == child['root']]
        if already:
            raise RuntimeError('A child already has an attempt; no automatic retry or budget reset')
        allocation, charged = budget_allocation(mission, previous, len(mission['children']) - index,
                                                (work_deadline - now()).total_seconds())
        if allocation < 30:
            events.append(dict(child_root=child['root'], status='not_started_budget', cumulative_charged_seconds=charged))
            continue
        event = run_worker(root, child, mission, allocation)
        events.append(event)
        print(json.dumps(event), flush=True)
        if event['status'] not in ['complete', 'budget_stop']:
            atomic_json(root / 'execution_stopped.json', dict(status=event['status'], events=events,
                utc=now().isoformat(), reason='Protocol/parity/process/artifact failure; no later context admitted'))
            raise RuntimeError('Panel stopped: ' + event['status'])
    paths = sorted((root / 'attempts').glob('*.json')) if (root / 'attempts').exists() else []
    atomic_json(root / 'execution_complete.json', dict(status='execution_finished', events=events,
        cumulative_model_wall_seconds=mission['baseline_model_wall_seconds'] + charged_attempts(paths),
        utc=now().isoformat(), analysis_pending=True,
        note='Complete/partial status is per child; no automatic retries or new contexts'))


def progress(root):
    mission = load(root / 'panel_mission.json')
    for item in mission['children']:
        directory = root / item['root']
        count = len(list((directory / 'units').glob('unit*/complete.json'))) if (directory / 'units').exists() else 0
        print(item['source']['dataset_id'], item['source']['series_id'], f'{count}/64 finalized pairs',
              'complete' if (directory / 'collection_complete.json').exists() else 'pending/partial')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--config', type=Path, default=REPO / 'configs/chronos_sequential/context_panel_v1.json')
    parser.add_argument('--start-utc', default='2026-12-10T10:13:22+00:00')
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--progress', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_relative_to(REPO / 'result'):
        raise ValueError('A dedicated ignored result root is required')
    if args.prepare:
        prepare(root, args.config, args.start_utc)
    if args.verify:
        verify(root)
        print('PANEL_VERIFIED')
    if args.execute:
        execute(root)
    if args.progress:
        progress(root)
