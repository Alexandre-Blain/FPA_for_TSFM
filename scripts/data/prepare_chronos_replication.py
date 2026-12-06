"""Freeze a context-only panel of never previously selected/queried source IDs."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'code/chronos_fpa'), str(ROOT / 'scripts/runs'),
                str(ROOT / 'scripts/data')]
import bootstrap  # noqa: E402,F401
import numpy as np
from chronos_pilot_selection import context_features
from ensemble_store import task_id
from prepare_chronos_incremental import source_files, row_batches, REVISION
from results_io import save_json

DATASETS = ['monash_london_smart_meters', 'monash_electricity_hourly',
            'monash_weather', 'monash_traffic']
LAGS = dict(zip(DATASETS, [48, 24, 1, 24]))


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(2**20), b''):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def identities(value):
    """Walk cohort/query metadata only, never raw outcomes or sealed targets."""
    found = set()
    if isinstance(value, dict):
        if 'dataset_id' in value and 'series_id' in value:
            found.add((str(value['dataset_id']), str(value['series_id'])))
        for child in value.values():
            found.update(identities(child))
    elif isinstance(value, list):
        for child in value:
            found.update(identities(child))
    return found


def prepare(run):
    if (run / 'cohort.json').exists():
        raise FileExistsError('Cohort already frozen; do not reselect')
    old = ROOT / 'result/incremental_campaign_20261126T132759Z'
    sources = [s for s in source_files(old) if s['dataset'] in DATASETS]
    for source in sources:
        if sha(ROOT / source['path']) != source['sha256']:
            raise ValueError('Local source checksum changed: ' + source['path'])
    # Include planned IDs and deterministic queries, not just completed runs.
    names = {'selection_manifest.json', 'cohort.json', 'cohort_pool.json',
             'eligibility.json', 'selected_windows.json', 'selection.json'}
    exclusions, provenance = set(), []
    for directory in sorted((ROOT / 'result').iterdir()):
        if not directory.is_dir() or directory == run:
            continue
        for path in directory.rglob('*.json'):
            if path.name not in names or any(p in path.parts for p in
                    ('source_used', 'before_worktree', 'source_full_token',
                     'source_snapshot', 'base_HEAD')):
                continue
            data = load(path)
            found = identities(data)
            exclusions.update(found)
            provenance.append(dict(path=path.relative_to(ROOT).as_posix(),
                                   sha256=sha(path), identities=len(found)))
    # Existing acquisition catalog supplies the previously used calendar anchor.
    previous_pool = load(ROOT / 'result/contribution_sprint_20261204/cohort_pool.json')
    anchors = {ds: next(r['origin_timestamp_ns'] for r in previous_pool['windows']
                        if r['dataset_id'] == ds) for ds in DATASETS}
    available = {ds: [] for ds in DATASETS}
    arrays, rejected, seen_hashes = {}, {}, {}
    for source, series, values, times in row_batches(sources):
        ds, series = source['dataset'], str(series)
        if (ds, series) in exclusions or len(values) < 544:
            continue
        ts = times.to_numpy(zero_copy_only=False).astype('datetime64[ns]').astype(np.int64)
        step = int(ts[1] - ts[0]); delta = anchors[ds] - int(ts[0])
        if step <= 0 or delta % step:
            continue
        origin = delta // step
        if origin < 512 or origin + 32 > len(values):
            continue
        # Only the historical slice is converted/read for selection; no future QC.
        context = np.array(values.slice(origin - 512, 512).to_numpy(
            zero_copy_only=False), dtype=np.float32, copy=True)
        try:
            features = context_features(context)
            if not np.all(np.diff(ts[origin-512:origin]) == step):
                raise ValueError('irregular_context_timestamps')
        except ValueError as exc:
            key = ds + ':' + str(exc); rejected[key] = rejected.get(key, 0) + 1
            continue
        digest = hashlib.sha256(context.tobytes()).hexdigest()
        order = hashlib.sha256(f'replication20261206:{ds}:{series}'.encode()).hexdigest()
        row = dict(dataset_id=ds, series_id=series, forecast_origin=int(origin),
                   source_length=len(values), source_file=source['path'],
                   source_sha256=source['sha256'], source_revision=REVISION,
                   context_sha256=digest, origin_timestamp_ns=anchors[ds],
                   step_ns=step, lag=LAGS[ds], selection_hash=order,
                   seasonal_scale=float(np.mean(abs(context[LAGS[ds]:].astype(float)
                                                     - context[:-LAGS[ds]]))), **features)
        row['window_id'] = task_id({k: row[k] for k in
            ('dataset_id', 'series_id', 'forecast_origin', 'context_sha256', 'source_sha256')})
        available[ds].append(row); arrays[row['window_id']] = context
        seen_hashes.setdefault(digest, []).append([ds, series])
    for ds in DATASETS:
        available[ds].sort(key=lambda r: (r['selection_hash'], r['series_id']))
    # Freeze five primaries and up to five technical replacements per dataset.
    panel, reserves = [], []
    count = min(5, min(map(len, available.values())))
    for rank in range(count):
        for ds in DATASETS:
            row = dict(available[ds][rank], balanced_rank=len(panel), dataset_rank=rank)
            panel.append(row)
    for rank in range(count, min(count + 5, min(map(len, available.values())))):
        for ds in DATASETS:
            reserves.append(dict(available[ds][rank], dataset_rank=rank))
    if not panel:
        raise ValueError('No balanced unseen-ID panel is locally available')
    with (run / 'contexts.npz').open('xb') as stream:
        np.savez_compressed(stream, **{r['window_id']: arrays[r['window_id']]
                                      for r in panel + reserves})
    save_json(run / 'cohort.json', dict(status='frozen_before_model_queries',
        created_utc=datetime.now(timezone.utc).isoformat(), windows=panel,
        technical_reserves=reserves, datasets=DATASETS,
        available_counts={ds: len(rows) for ds, rows in available.items()},
        exclusions=sorted(map(list, exclusions)), exclusion_manifests=provenance,
        local_sources=sources, calendar_anchors=anchors, context_rejections=rejected,
        duplicate_contexts={k: v for k, v in seen_hashes.items() if len(v) > 1},
        replacement_rule='Only documented technical invalidity; next frozen reserve in same dataset. Never replace weak/negative scientific outcomes.',
        independence='New original IDs, one context each; distinct meters/sensors may remain correlated. Weather station/channel mapping unavailable; inference targets this fixed panel, not a population of datasets.',
        observed_future_used=False, sealed_targets_read=False))
    print(json.dumps(dict(selected=len(panel), available={ds: len(v) for ds, v in available.items()},
                          excluded=len(exclusions), reserves=len(reserves)), indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    prepare(parser.parse_args().root.resolve())
