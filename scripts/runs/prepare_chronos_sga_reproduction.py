"""Download/freeze the approved SGA panel and estimate costs; NEVER loads a model."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code/chronos_fpa"))
import bootstrap
from chronos_sga_reproduction import (sha, read_json, write_json, validate_panel,
    finalized, pending_directory, seal, historical_cost)


def prepare(root, author, config, stop_seconds):
    import numpy as np
    import pandas as pd
    import pyarrow.parquet as pq
    from omegaconf import OmegaConf
    from huggingface_hub import HfApi, hf_hub_download, snapshot_download

    start = time.monotonic()
    if not root.resolve().is_relative_to((ROOT/'result').resolve()) or stop_seconds <= 0:
        raise ValueError('Dedicated local result directory and positive preparation limit required')
    panel = validate_panel(read_json(config))
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=author, text=True).strip()
    if commit != panel["author_commit"]:
        raise ValueError("Wrong author revision")
    if subprocess.check_output(["git", "status", "--short"], cwd=author, text=True).strip():
        raise ValueError("Author checkout is modified")
    if (root/'preparation_complete.json').exists():
        from run_chronos_sga_reproduction import check
        if sha(config) != sha(root/'panel.json'):
            raise ValueError('Completed preparation configuration changed')
        check(root)
        print('ALREADY_FROZEN: verified existing preparation; no writes/downloads/model calls',flush=True)
        return
    root.mkdir(parents=True, exist_ok=True)
    frozen_config = root / "panel.json"
    if frozen_config.exists() and sha(config) != sha(frozen_config):
        raise ValueError("Prepared configuration changed")
    if not frozen_config.exists():
        shutil.copyfile(config, frozen_config)
    sys.path.insert(0, str(author))
    from src.utils.load_data import _build_data_from_records, _infer_dataset_freq, _load_ett_records

    versions = {d.metadata["Name"]: d.version for d in importlib.metadata.distributions()}
    write_json(root / "environment_versions.json", versions)
    source_files = {str(p.relative_to(author)).replace("\\", "/"): sha(p)
                    for p in author.rglob("*") if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts}
    write_json(root / "author_sources.json", source_files)
    api = HfApi()
    repo_files = api.list_repo_files("autogluon/chronos_datasets", repo_type="dataset", revision=panel["dataset_revision"])
    inventories = []
    for entry in panel["datasets"]:
        if time.monotonic() - start > stop_seconds:
            raise TimeoutError("Preparation budget exhausted; finalized datasets preserved")
        name = entry["name"]
        destination = root / "datasets" / name
        identity = dict(panel_sha256=sha(frozen_config), dataset=name)
        if finalized(destination, identity):
            inventories.append(read_json(destination / "inventory.json"))
            print("REUSE", name, flush=True)
            continue
        pending = pending_directory(destination)
        cfg = OmegaConf.load(author / "config/inference" / f"{name}.yaml")
        if cfg.prediction_length != entry["horizon"] or cfg.context_length != 512 or cfg.max_items is not None:
            raise ValueError("Author dataset configuration mismatch")
        sources = []
        if name == "ett_hourly":
            receipt = root / "ett_source.json"
            if receipt.exists():
                revision = read_json(receipt)["revision"]
            else:
                with urllib.request.urlopen("https://api.github.com/repos/zhouhaoyi/ETDataset/commits/main", timeout=60) as response:
                    revision = json.load(response)["sha"]
                write_json(receipt, dict(repository="https://github.com/zhouhaoyi/ETDataset", revision=revision))
            csv_dir = root / "downloads/ett_hourly"
            csv_dir.mkdir(parents=True, exist_ok=True)
            for filename in ("ETTh1.csv", "ETTh2.csv"):
                path = csv_dir / filename
                url = f"https://raw.githubusercontent.com/zhouhaoyi/ETDataset/{revision}/ETT-small/{filename}"
                if not path.exists():
                    with urllib.request.urlopen(url, timeout=60) as response:
                        payload = response.read()
                    path.write_bytes(payload)
                sources.append(dict(path=str(path.resolve()), url=url, sha256=sha(path), bytes=path.stat().st_size))
            cfg.ett_source_dir = str(csv_dir.resolve())
            records = _load_ett_records(cfg)
            freq = "h"
        else:
            filenames = sorted(x for x in repo_files if x.startswith(cfg.dataset_name + "/train-") and x.endswith(".parquet"))
            if not filenames:
                raise ValueError(f"Missing pinned source files: {cfg.dataset_name}")
            records = []
            for filename in filenames:
                path = Path(hf_hub_download(cfg.dataset_repo, filename, repo_type="dataset", revision=panel["dataset_revision"]))
                sources.append(dict(path=str(path.resolve()), repository=cfg.dataset_repo,
                    revision=panel["dataset_revision"], filename=filename, sha256=sha(path), bytes=path.stat().st_size))
                records.extend(pq.read_table(path).to_pylist())
            freq = _infer_dataset_freq(records) or "D"
        data = _build_data_from_records(records, cfg, freq)
        ids = data["ids"]
        if len(set(map(str, ids))) != len(ids):
            raise ValueError("Duplicate author series identifiers")
        lengths = [len(x) for x in data["contexts"]]
        contexts = np.full((len(ids), 512), np.nan, dtype=np.float32)
        windows = []
        for i, (sid, values, target) in enumerate(zip(ids, data["contexts"], data["targets"])):
            contexts[i, -len(values):] = values
            windows.append(dict(index=i, id=sid, context_length=len(values), horizon=len(target),
                context_sha256=__import__('hashlib').sha256(np.asarray(values, dtype=np.float32).tobytes()).hexdigest()))
        np.savez_compressed(pending / "inputs.npz", contexts=contexts, lengths=np.asarray(lengths),
                            seasonal_errors=np.asarray(data["seasonal_errors"]))
        np.savez_compressed(pending / "sealed_targets.npz", targets=np.asarray(data["targets"], dtype=np.float32))
        # Reconstruct the loader's short/missing-column exclusions without inspecting forecast outcomes.
        exclusions = []
        from src.utils.load_data import _target_columns
        for index, record in enumerate(records):
            for col in _target_columns(record, cfg):
                reason = "missing_target_column" if col not in record else "no_history_before_horizon" if len(record[col]) <= cfg.prediction_length else None
                if reason:
                    exclusions.append(dict(record_index=index, id=record.get('id', record.get('item_id', index)), column=col, reason=reason))
        write_json(pending / "windows.json", windows)
        write_json(pending / "exclusions.json", exclusions)
        write_json(pending / "author_config.json", OmegaConf.to_container(cfg, resolve=True))
        inventory = dict(name=name, series=len(ids), source_records=len(records), frequency=freq,
            horizon=entry["horizon"], context_min=min(lengths), context_max=max(lengths),
            source_files=sources, exclusions=exclusions, cost=historical_cost(len(ids), entry["horizon"], lengths),
            window_policy="last H values target; preceding min(512, available) context; native row/channel order",
            nonfinite_context_values=int(np.count_nonzero(~np.isfinite(contexts))),
            nonfinite_targets=int(np.count_nonzero(~np.isfinite(np.asarray(data['targets'])))),
            published=entry["published"], published_std=entry["published_std"])
        write_json(pending / "inventory.json", inventory)
        seal(pending, destination, identity)
        inventories.append(inventory)
        print("FROZEN", name, len(ids), freq, flush=True)
        del records, data, contexts
    model_path = Path(snapshot_download(panel["model"], revision=panel["model_revision"],
                       allow_patterns=["config.json", "generation_config.json", "model.safetensors"]))
    write_json(root / "model_snapshot.json", dict(path=str(model_path.resolve()), files={p.name: sha(p) for p in model_path.iterdir() if p.is_file()}))
    write_json(root / "preparation_complete.json", dict(status="complete", created_utc=datetime.now(timezone.utc).isoformat(),
        author_path=str(author.resolve()), panel_sha256=sha(frozen_config), datasets=inventories,
        dataset_markers={x['name']:sha(root/'datasets'/x['name']/'complete.json') for x in inventories},
        model_snapshot_sha256=sha(root/'model_snapshot.json'), author_sources_sha256=sha(root/'author_sources.json'),
        environment_versions_sha256=sha(root/'environment_versions.json'),
        elapsed_seconds=time.monotonic()-start, inference_calls=0,
        totals={key:sum(x['cost'][key] for x in inventories) for key in ['generation_compute_paths','generated_positions',
            'historical_fast_seconds','historical_slow_seconds','planning_upper_seconds','raw_array_bytes_estimate']}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--author", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/sga_reproduction/panel_v1.json")
    parser.add_argument("--stop-seconds", type=float, default=1800)
    args = parser.parse_args()
    prepare(args.root.resolve(), args.author.resolve(), args.config.resolve(), args.stop_seconds)
