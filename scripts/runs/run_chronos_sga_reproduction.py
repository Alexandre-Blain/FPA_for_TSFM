"""Check a frozen panel or run it with an explicitly approved local budget.

Run mode requires an explicit budget tied to a frozen implementation manifest.
Original author bodies are loaded unchanged. Only bootstrap_std uses AST
extraction to avoid the manager's Unix-only TSV import. No author file is edited.
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import importlib.metadata
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code/chronos_fpa"))
import bootstrap
from chronos_sga_reproduction import (sha, read_json, write_json, validate_panel,
    finalized, pending_directory, seal, audit_gate, frozen_source_path)


def check(root, verify_sources=True):
    complete = read_json(root / "preparation_complete.json")
    panel = validate_panel(read_json(root / "panel.json"))
    if complete["status"] != "complete" or sha(root / "panel.json") != complete["panel_sha256"]:
        raise ValueError("Preparation/configuration not finalized")
    for filename, key in [("author_sources.json", "author_sources_sha256"),
                          ("environment_versions.json", "environment_versions_sha256"),
                          ("model_snapshot.json", "model_snapshot_sha256")]:
        if sha(root / filename) != complete[key]:
            raise ValueError(f"Preparation receipt modified: {filename}")
    author = Path(complete["author_path"])
    for name, digest in read_json(root / "author_sources.json").items():
        if sha(author / name) != digest:
            raise ValueError(f"Author source changed: {name}")
    for entry in panel["datasets"]:
        name = entry["name"]
        directory = root / "datasets" / name
        if sha(directory / "complete.json") != complete["dataset_markers"][name]:
            raise ValueError("Dataset marker modified")
        finalized(directory, dict(panel_sha256=sha(root / "panel.json"), dataset=name))
        if verify_sources:
            for source in read_json(directory / "inventory.json")["source_files"]:
                frozen_source_path(root,source)
    model = read_json(root / "model_snapshot.json")
    for filename, digest in model["files"].items():
        if sha(Path(model["path"]) / filename) != digest:
            raise ValueError("Model cache changed")
    return panel, author


def readiness_path(root, filename=None):
    filename = 'ready_for_budget.json' if filename is None else filename
    if not isinstance(filename, str) or not filename or Path(filename).is_absolute():
        raise ValueError('Readiness manifest must be a relative file inside preparation')
    path = (root / filename).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Readiness manifest escapes preparation')
    return path


def require_budget(path, root):
    if path is None:
        raise ValueError("run requires an explicit approved budget file")
    budget = read_json(path)
    manifest = readiness_path(root, budget.get('readiness_file'))
    if budget.get("researcher_approved") is not True or budget.get("preparation_sha256") != sha(manifest):
        raise ValueError("Budget must explicitly approve this exact preparation")
    for key in ("max_wall_seconds", "max_model_process_seconds", "max_artifact_bytes"):
        if isinstance(budget.get(key), bool) or not isinstance(budget.get(key), (int, float)) or not math.isfinite(budget[key]) or budget[key] <= 0:
            raise ValueError(f"Invalid budget {key}")
    if budget.get('stage','campaign') not in ('campaign','pilot_first_batch','traffic_fred'):
        raise ValueError('Unknown budget stage')
    if 'wall_start_epoch' in budget:
        value=budget['wall_start_epoch']
        if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0:
            raise ValueError('Invalid wall start')
    return budget


def verify_implementation(root, manifest_file=None):
    ready = read_json(readiness_path(root, manifest_file))
    if ready['status'] != 'ready_for_budget_review' or ready['inference_calls'] != 0:
        raise ValueError('Preparation not ready for budget review')
    for name, digest in ready['implementation_files'].items():
        if sha(ROOT / name) != digest:
            raise ValueError(f'Implementation changed after preparation: {name}')
    for name, digest in ready['evidence_files'].items():
        if sha(root / name) != digest:
            raise ValueError(f'Preparation evidence changed: {name}')
    return ready


def verify_runtime_versions(root=None):
    for line in (ROOT / 'configs/sga_reproduction/requirements.txt').read_text().splitlines():
        if line and not line.startswith('#'):
            name, version = line.split('==')
            if importlib.metadata.version(name).split('+')[0] != version:
                raise ValueError(f'Wrong runtime version: {name}')
    if root is not None:
        expected=read_json(root/'final_environment_versions.json')
        actual={d.metadata['Name']:d.version for d in importlib.metadata.distributions()}
        if expected != actual:
            raise ValueError('Resolved environment changed after preparation')


def load_author_bootstrap(author):
    """Load its unchanged function body without importing the Unix-only TSV writer."""
    import numpy as np
    path=Path(author)/'manager.py'
    tree=ast.parse(path.read_text(encoding='utf-8-sig'))
    nodes=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='bootstrap_std']
    if len(nodes)!=1:
        raise ValueError('Expected exactly one pinned bootstrap_std definition')
    namespace={'np':np}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),namespace)
    return namespace['bootstrap_std']


class GenerationCapture:
    """Observe original generate return values, preserving kwargs and object identity."""
    def __init__(self, model, raw_path=None):
        self.model = model
        self.raw_path = Path(raw_path) if raw_path is not None else None
        self.records = []

    def __enter__(self):
        self.original = self.model.generate
        def capture(*args, **kwargs):
            import torch
            start = time.monotonic()
            output = self.original(*args, **kwargs)
            sequences = output.sequences if hasattr(output, "sequences") else output
            record = dict(tokens=sequences.detach().cpu().numpy().copy(), seconds=time.monotonic() - start)
            if getattr(output, "scores", None) is not None:
                # Exactly the dtype/softmax/top-k used by the author; detach only for storage.
                probs = torch.softmax(torch.stack(output.scores, dim=1), dim=-1)
                record["top20_probs"] = torch.topk(probs, min(20, probs.shape[-1]), dim=-1).values.detach().float().cpu().numpy().copy()
            if self.raw_path is not None:
                import numpy as np
                temporary = self.raw_path.with_suffix('.pending')
                with temporary.open('wb') as f:
                    np.savez_compressed(f, **{k:v for k,v in record.items() if k != 'seconds'})
                    f.flush(); os.fsync(f.fileno())
                os.replace(temporary, self.raw_path)
                write_json(self.raw_path.with_name('generation_returned.json'),
                           dict(generation_seconds=record['seconds'], raw_sha256=sha(self.raw_path)))
            self.records.append(record)
            return output
        self.model.generate = capture
        return self

    def __exit__(self, *exc):
        self.model.generate = self.original


def worker(root):
    # Private worker can only be spawned under a live supervisor reservation.
    if os.environ.get("SGA_SUPERVISED_WORKER") != str(root):
        raise ValueError("Worker requires supervisor")
    panel, author = check(root, verify_sources=False)
    verify_implementation(root, os.environ.get('SGA_READINESS_FILE'))
    verify_runtime_versions(root)
    stage=os.environ.get('SGA_STAGE','campaign')
    if stage not in ('campaign','pilot_first_batch','traffic_fred'):
        raise ValueError('Unknown supervised worker stage')
    import numpy as np
    import torch
    from omegaconf import OmegaConf
    sys.path.insert(0, str(author))
    from chronos import ChronosPipeline
    from src.stat_calculators.generate_chronos_t5 import inference_once_batch, inference_multiple_batch
    from src.stat_calculators.graph_construct import GraphConstructor
    from src.estimators.sga import SGA
    from src.utils.ts_eval import calculate_series_error
    from src.ue_metrics.aurc import AURC, NEAURC
    bootstrap_std=load_author_bootstrap(author)

    torch.set_num_threads(panel["threads"])
    torch.set_num_interop_threads(1)
    snapshot = read_json(root / "model_snapshot.json")
    pipeline = ChronosPipeline.from_pretrained(snapshot["path"], device_map="cpu", dtype=torch.bfloat16, local_files_only=True)
    pipeline.model.model.eval()
    execution = root / "execution"
    graph_cfg = OmegaConf.load(author / "config/graph_cfg/default.yaml")
    estimator_cfg = OmegaConf.load(author / "config/estimators/default.yaml")[0].cfg
    summaries = []
    for entry in panel["datasets"]:
        if stage == 'traffic_fred' and len(summaries) == 2:
            write_json(execution/'traffic_fred_complete.json', dict(status='complete', stage=stage,
                stop_reason='researcher-approved boundary after FRED-MD; remaining datasets not authorized',
                datasets=summaries, full_panel_complete=False))
            return 0
        name = entry["name"]
        summary_directory = execution / name / "summary"
        summary_identity = dict(panel_sha256=sha(root/'panel.json'), dataset=name, stage='summary')
        if finalized(summary_directory, summary_identity):
            summary = read_json(summary_directory/'summary.json')
            for path, digest in summary['checkpoint_markers'].items():
                location=(execution/path).resolve()
                if not location.is_relative_to(execution.resolve()) or sha(location)!=digest:
                    raise ValueError('Execution checkpoint marker changed')
                finalized(location.parent)
            expected_gate=audit_gate(name,[x['NEAURC'] for x in summary['seeds']],entry['published'])
            if summary['gate'] != expected_gate:
                raise ValueError('Stored audit gate changed')
            if summary["gate"]["suspend"]:
                return 42
            summaries.append(summary)
            continue
        dataset = root / "datasets" / name
        windows = read_json(dataset / "windows.json")
        cfg = OmegaConf.create(read_json(dataset / "author_config.json"))
        cfg.batch_size = panel["batch_size"]
        inv = read_json(dataset / "inventory.json")
        with np.load(dataset / "inputs.npz") as z:
            contexts, lengths, seasonal = z["contexts"].copy(), z["lengths"].copy(), z["seasonal_errors"].copy()
        # Targets are for the unmodified author's error routine, never acquisition or selection.
        targets=None
        if stage != 'pilot_first_batch':
            with np.load(dataset / "sealed_targets.npz") as z:
                targets = z["targets"].copy()
        seed_results = []
        for seed in panel["seeds"]:
            cfg.multiple_cfg.seed = seed
            all_points, all_graphs, uncertainty, source_times, coupling = [], [], {}, [], []
            for start in range(0, len(windows), panel["batch_size"]):
                end = min(start + panel["batch_size"], len(windows))
                batch = [torch.as_tensor(contexts[i, -int(lengths[i]):].copy()) for i in range(start, end)]
                cfg._batch_start_index = start
                for role, function in [("once", inference_once_batch), ("multiple", inference_multiple_batch)]:
                    destination = execution / name / str(seed) / f"batch_{start:06d}" / role
                    identity = dict(panel_sha256=sha(root / "panel.json"), dataset=name, seed=seed, start=start,
                                    role=role, dataset_marker=sha(dataset / "complete.json"))
                    if not finalized(destination, identity):
                        if list(destination.parent.glob(f".pending-{role}-*")):
                            raise ValueError("Interrupted raw pass exists; recover it offline before allowing a redraw")
                        pending = pending_directory(destination)
                        stamp = time.monotonic()
                        with torch.inference_mode(), GenerationCapture(pipeline.model.model, pending/'raw.npz') as capture:
                            values = function(cfg, pipeline, batch)
                        if len(capture.records) != 1:
                            raise ValueError("Unexpected generate invocation count")
                        record = capture.records[0]
                        if record["tokens"].shape != (len(batch) * 20, entry["horizon"] + 1):
                            raise ValueError("Native generated-token length differs from expected decoder start + H")
                        tokens = record["tokens"][:, -entry["horizon"]:].reshape(len(batch), 20, entry["horizon"])
                        _, _, scale = pipeline.tokenizer.context_input_transform(torch.stack([
                            torch.as_tensor(contexts[i, -max(int(x) for x in lengths[start:end]):]) for i in range(start, end)]))
                        paths = pipeline.tokenizer.output_transform(torch.from_numpy(tokens), scale).float().numpy()
                        if role=='multiple':
                            native_paths=np.asarray([[r['predicted series'] for r in rows] for rows in values],dtype=np.float32)
                            np.testing.assert_array_equal(paths,native_paths)
                        else:
                            np.testing.assert_allclose(np.median(paths,axis=1),np.asarray(values),rtol=2e-6,atol=1e-5)
                        np.savez_compressed(pending / "numeric_paths.npz", paths=paths)
                        write_json(pending / "outputs.json", values)
                        write_json(pending / "receipt.json", dict(generation_seconds=record["seconds"], total_seconds=time.monotonic()-stamp,
                            effective_seed=seed+start, policy="author-native top-k50/T1, native special-token rules; not FPA valid-numeric q50",
                            processed_top20_probs_available=role=="multiple", full_logits_available=False,
                            untruncated_probabilities_available=False, activations_available=False,
                            finalized_utc=datetime.now(timezone.utc).isoformat()))
                        seal(pending, destination, identity)
                    source_times.append(read_json(destination / "receipt.json"))
                once = read_json(execution / name / str(seed) / f"batch_{start:06d}/once/outputs.json")
                multiple = read_json(execution / name / str(seed) / f"batch_{start:06d}/multiple/outputs.json")
                with np.load(execution/name/str(seed)/f'batch_{start:06d}/once/raw.npz') as once_raw, np.load(execution/name/str(seed)/f'batch_{start:06d}/multiple/raw.npz') as multiple_raw:
                    coupling.append(dict(batch_start=start,shared_effective_seed=seed+start,
                        identical_tokens=bool(np.array_equal(once_raw['tokens'],multiple_raw['tokens']))))
                if stage=='pilot_first_batch':
                    if name!='traffic' or seed!=455555 or start!=0:
                        raise ValueError('Pilot must be the first native Traffic batch only')
                    write_json(execution/'pilot_complete.json',dict(status='complete',stage=stage,dataset=name,
                        series=end-start,seed=seed,targets_read=False,inference_passes=2,
                        source_times=source_times,pass_coupling=coupling,
                        checkpoint_markers={p.relative_to(execution).as_posix():sha(p)
                            for p in (execution/name/str(seed)/f'batch_{start:06d}').rglob('complete.json')}))
                    return 0
                for offset, i in enumerate(range(start, end)):
                    sid = windows[i]["id"]
                    all_points.append(dict(id=sid, context=contexts[i, -int(lengths[i]):].tolist(), y_true=targets[i].tolist(),
                        y_pred=once[offset], freq=inv["frequency"]))
                    all_graphs.append(dict(id=sid, responses=multiple[offset], seasonal_error=float(seasonal[i])))
            metric_dest = execution / name / str(seed) / "evaluation"
            metric_identity = dict(panel_sha256=sha(root/"panel.json"), dataset=name, seed=seed, stage="evaluation")
            if not finalized(metric_dest, metric_identity):
                pending = pending_directory(metric_dest)
                (pending / "same-time_dtw").mkdir()
                graphs = GraphConstructor()(all_graphs, str(pending), graph_cfg)
                uncertainty = SGA(**OmegaConf.to_container(estimator_cfg))(graphs)
                errors = calculate_series_error(all_points, "mase")
                ids = [row["id"] for row in all_points if row["id"] in errors]
                u, loss = np.asarray([uncertainty[k] for k in ids]), np.asarray([errors[k] for k in ids])
                denominator=NEAURC._compute_random_aurc(loss)-AURC()(loss,loss)
                result = dict(seed=seed, NEAURC=NEAURC()(u, loss), AURC=AURC()(u, loss),
                    random_minus_oracle_AURC=float(denominator),
                    author_degenerate_denominator=bool(np.isclose(denominator,0.)),
                    bootstrap_source_std=bootstrap_std(u, loss, NEAURC(), cfg=OmegaConf.create(dict(std_num_runs=1000, std_seed=0))),
                    eligible_generation_sources=len(windows), finite_mase_sources=len(ids),
                    excluded_mase_ids=[row['id'] for row in all_points if row['id'] not in errors],
                    sources=[dict(id=k, sga=float(uncertainty[k]), mase=float(errors[k])) for k in ids],
                    pass_coupling=coupling, two_passes_are_not_independent_pools=True,
                    generation_compute_seconds=sum(x['generation_seconds'] for x in source_times))
                write_json(pending / "metrics.json", result)
                seal(pending, metric_dest, metric_identity)
            seed_results.append(read_json(metric_dest / "metrics.json"))
            write_json(execution/'current_scores.json',dict(dataset=name,status='partial_until_three_seeds',
                seeds=seed_results,checkpoint_marker=str((metric_dest/'complete.json').relative_to(execution)),
                checkpoint_sha256=sha(metric_dest/'complete.json')))
        gate = audit_gate(name, [x["NEAURC"] for x in seed_results], entry["published"])
        summary = dict(dataset=name, published=entry["published"], seeds=seed_results, gate=gate,
                       panel_sha256=sha(root/"panel.json"),
                       checkpoint_markers={p.relative_to(execution).as_posix():sha(p)
                           for seed in panel['seeds'] for p in (execution/name/str(seed)).rglob('complete.json')})
        pending=pending_directory(summary_directory)
        write_json(pending/'summary.json',summary)
        seal(pending,summary_directory,summary_identity)
        summaries.append(summary)
        write_json(execution / "progress.json", dict(datasets=summaries, status="audit_stop" if gate["suspend"] else "partial"))
        if gate["suspend"]:
            return 42
    write_json(execution / "complete.json", dict(status="complete", datasets=summaries))
    return 0


def supervise(root, budget_path):
    entry_wall_time=time.time()
    from windows_job import WindowsJobProcess
    import msvcrt
    panel, _ = check(root)
    budget = require_budget(budget_path, root)
    verify_implementation(root, budget.get('readiness_file'))
    verify_runtime_versions(root)
    if budget.get('wall_start_epoch',entry_wall_time)>entry_wall_time:
        raise ValueError('Approved wall start cannot be in the future')
    stage=budget.get('stage','campaign')
    execution = root / "execution"
    execution.mkdir(exist_ok=True)
    with (execution / "supervisor.lock").open("a+b") as lock:
        if not lock.tell():
            lock.write(b"0"); lock.flush()
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        state_path = execution / f"{stage}_budget_state.json"
        if state_path.exists():
            state = read_json(state_path)
            if state['budget_sha256'] != sha(budget_path):
                raise ValueError("Budget changed on resume; researcher review required")
        else:
            state = dict(start=budget.get('wall_start_epoch',entry_wall_time), budget_sha256=sha(budget_path))
            write_json(state_path, state)
        attempts = execution / "attempts"
        attempts.mkdir(exist_ok=True)
        used = sum(x.get('elapsed_seconds', x['allocated_seconds']) for x in map(read_json, attempts.glob('*.json')) if x.get('stage','campaign')==stage)
        remaining = min(budget['max_wall_seconds']-(time.time()-state['start']), budget['max_model_process_seconds']-used)
        if remaining <= 5:
            raise ValueError("Wall/model budget exhausted")
        label = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        receipt = attempts / f'{label}.json'
        record = dict(status='running', stage=stage, allocated_seconds=remaining, start_utc=datetime.now(timezone.utc).isoformat())
        write_json(receipt, record)
        env = dict(os.environ, HF_HUB_OFFLINE='1', HF_DATASETS_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                   SGA_SUPERVISED_WORKER=str(root), SGA_STAGE=stage,
                   SGA_READINESS_FILE=budget.get('readiness_file','ready_for_budget.json'),
                   PYTHONUTF8='1', TOKENIZERS_PARALLELISM='false')
        start = time.monotonic()
        job = None
        try:
            with (attempts / f'{label}.log').open('w', encoding='utf-8') as log:
                job = WindowsJobProcess([str(root/'environment/Scripts/python.exe'), '-u', str(Path(__file__).resolve()),
                                         '--root', str(root), '--mode', '_worker'], ROOT, env, log, memory_limit=12*2**30)
                last_size_check = -10
                while job.poll() is None:
                    elapsed = time.monotonic()-start
                    if elapsed >= remaining-2:
                        record['status']='timeout'; job.kill(); job.wait(); break
                    if elapsed-last_size_check > 10:
                        size = sum(p.stat().st_size for p in execution.rglob('*') if p.is_file())
                        if size > budget['max_artifact_bytes']:
                            record['status']='artifact_limit'; job.kill(); job.wait(); break
                        last_size_check=elapsed
                    time.sleep(.25)
                code=job.poll()
                if record['status']=='running':
                    record['status']='complete' if code==0 else 'audit_stop' if code==42 else 'failed'
                record.update(exit_code=code, peak_job_memory_bytes=job.peak_job_memory())
        finally:
            if job is not None:
                job.close()
            record['elapsed_seconds']=time.monotonic()-start
            write_json(receipt, record)
        print(json.dumps(record, indent=2))
        return 0 if record['status'] in ('complete','audit_stop') else 1


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--mode', choices=['check','run','_worker'], default='check')
    parser.add_argument('--budget', type=Path)
    args=parser.parse_args()
    root=args.root.resolve()
    if not root.is_relative_to((ROOT/'result').resolve()):
        raise ValueError('Dedicated local result directory required')
    if args.mode=='check':
        panel, author=check(root)
        budget=require_budget(args.budget,root) if args.budget is not None else {}
        verify_implementation(root,budget.get('readiness_file'))
        verify_runtime_versions(root)
        print(json.dumps(dict(status='checked', datasets=len(panel['datasets']), seeds=panel['seeds'], inference_calls=0,
            author_sources_intact=True, raw_data_intact=True, model_files_intact=True, pinned_runtime_versions=True)))
    elif args.mode=='run':
        raise SystemExit(supervise(root, args.budget))
    else:
        raise SystemExit(worker(root))
