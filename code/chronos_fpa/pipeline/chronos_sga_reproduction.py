"""Frozen SGA preparation, integrity and stopping rules; no model import."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import time

import numpy as np

PANEL = ("traffic", "fred_md", "australian_electricity", "cif_2016", "car_parts",
         "ett_hourly", "hospital", "m1_monthly", "m3_quarterly", "m4_yearly",
         "nn5_daily", "nn5_weekly", "tourism_yearly", "weather")
SEEDS = [455555, 455556, 455557]


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def frozen_source_path(root, source):
    """Use the original immutable blob, or the owned verified copy if cache was evicted."""
    path=Path(source['path'])
    if not path.is_file():
        entry=read_json(Path(root)/'raw_archive/index.json')['files'][source['sha256']]
        path=(Path(root)/entry['relative_path']).resolve()
        if not path.is_relative_to(Path(root).resolve()):
            raise ValueError('Raw archive path escapes preparation')
    if sha(path)!=source['sha256']:
        raise ValueError('Frozen raw source changed')
    return path


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".pending")
    with temporary.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary, path)


def validate_panel(panel):
    if tuple(x["name"] for x in panel["datasets"]) != PANEL or panel["seeds"] != SEEDS:
        raise ValueError("Panel/order/seeds differ from researcher-approved plan")
    if panel["batch_size"] != 64 or panel["samples_per_pass"] != 20:
        raise ValueError("Native batching and two N20 passes must be preserved")
    if panel["gate_absolute_mean_difference"] != .1 or panel["gate_exempt_dataset"] != "traffic":
        raise ValueError("Audit gate differs from approved mean-seed rule")
    if panel['model'] != 'amazon/chronos-t5-mini' or panel['author_commit'] != '03d8133912c4e5c813cae084ca5f5358d7e5a206':
        raise ValueError('Only the approved original Chronos-T5-Mini/SGA revision is allowed')
    if panel['dtype'] != 'bfloat16' or panel['bootstrap_runs'] != 1000 or panel['bootstrap_seed'] != 0:
        raise ValueError('Precision or author bootstrap settings changed')
    return panel


def audit_gate(name, values, reference, tolerance=.1):
    if len(values) != 3 or not all(math.isfinite(x) for x in values):
        raise ValueError("Exactly three finite seed NEAURCs required")
    mean = math.fsum(values) / 3
    difference = abs(mean - reference)
    # Round-off at the strict boundary must not turn equality into rejection.
    exceeds = difference > tolerance and not math.isclose(difference, tolerance, abs_tol=1e-12, rel_tol=0)
    return dict(mean=mean, absolute_difference=difference,
                suspend=name != "traffic" and exceeds,
                traffic_gap_open=name == "traffic" and exceeds,
                rule="abs(mean_of_three_seeds - published) > 0.10; Traffic exempt")


def finalized(directory, expected_identity=None):
    directory = Path(directory)
    if not directory.exists():
        return False
    marker = read_json(directory / "complete.json")
    if marker["status"] != "complete":
        raise ValueError("Not a complete checkpoint")
    if expected_identity is not None and marker["identity"] != expected_identity:
        raise ValueError("Checkpoint identity changed")
    for name, digest in marker["files"].items():
        p = (directory / name).resolve()
        if not p.is_relative_to(directory.resolve()) or sha(p) != digest:
            raise ValueError(f"Checkpoint checksum/path mismatch: {name}")
    return True


def pending_directory(destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=f".pending-{destination.name}-", dir=destination.parent))


def seal(pending, destination, identity):
    pending, destination = Path(pending), Path(destination)
    if pending.resolve().parent != destination.resolve().parent or destination.exists():
        raise ValueError("Atomic checkpoint needs same parent and a new destination")
    files = {str(p.relative_to(pending)).replace("\\", "/"): sha(p)
             for p in sorted(pending.rglob("*")) if p.is_file() and p.name != "complete.json"}
    write_json(pending / "complete.json", dict(status="complete", identity=identity, files=files))
    # Windows readers/indexers may briefly hold a handle; never overwrite a final checkpoint.
    for attempt in range(10):
        try:
            pending.rename(destination)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(.1 * (attempt + 1))


def historical_cost(count, horizon, context_lengths):
    """Planning envelope, NOT a measurement of the new pinned environment."""
    # Actual old CPU FP32 Traffic: 639.25s / (17140 paths * 24 steps).
    fast = 639.2477743000927 / (17140 * 24)
    # Actual old BF16 five-source H48 validation, loads/failed publish included.
    slow = 283.35913079998863 / (600 * 48)
    positions = count * horizon * 40 * 3
    # Full-context historical rates overstate short-context costs, but batch64 is unmeasured.
    return dict(generation_compute_paths=count * 40 * 3, generated_positions=positions,
                historical_fast_seconds=positions * fast,
                historical_slow_seconds=positions * slow,
                planning_upper_seconds=positions * slow * 1.5 + 300,
                raw_array_bytes_estimate=count * 3 * (40 * horizon * 12 + 20 * horizon * 20 * 4 + 20 * horizon * 8 + 512 * 4),
                score_tensor_peak_bytes=64 * 20 * horizon * 4096 * 4,
                max_context=int(max(context_lengths)),
                estimate_only=True, batch64_new_environment_unbenchmarked=True)
