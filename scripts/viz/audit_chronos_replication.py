"""Close bounded collection and audit raw data/preservation; never run inference."""
from __future__ import annotations
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
import torch
from chronos_io import ChronosConfigLite,create_tokenizer_from_config
from chronos_decoding import decode_token_samples_to_values
from ensemble_store import read_snapshot
from results_io import save_json


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def close_collection(run):
    if (run/'collection_complete.json').exists():raise FileExistsError('Collection already sealed')
    attempts=[load(p) for p in (run/'attempts').glob('model_*.json')]
    if any(a['status']=='running' for a in attempts):raise RuntimeError('Model worker still active; no review permitted')
    freeze=load(run/'production_freeze.json')
    amendment=run/'technical_coverage_amendment.json'
    if amendment.exists():
        patch=load(amendment);source=ROOT/'scripts/runs/resume_chronos_replication.py'
        if sha(source)!=patch['continuation_source_sha256'] or sha(run/'source_continuation/scripts/runs/resume_chronos_replication.py')!=patch['continuation_source_sha256']:
            raise ValueError('Continuation source changed')
    if any(sha(ROOT/name)!=digest for name,digest in freeze['sources'].items()):
        raise ValueError('Frozen collection source changed')
    if any(sha(run/name)!=digest for name,digest in freeze['inputs'].items()):
        raise ValueError('Frozen input changed')
    cache=load(ROOT/'result/incremental_campaign_20261126T132759Z/model_cache.json')
    for name,row in cache['files'].items():
        if sha(Path(cache['snapshot'])/name)!=row['sha256']:raise ValueError('Pinned checkpoint changed')
    config=ChronosConfigLite(**load(Path(cache['snapshot'])/'config.json')['chronos_config'])
    tokenizer=create_tokenizer_from_config(config);torch.set_num_threads(1)
    rows=[];cases=[];parity=[];partial=[]
    for phase in ('development','calibration','reference','benchmark'):
        if not (run/phase).exists():continue
        for directory in sorted((run/phase).iterdir()):
            if not directory.is_dir():continue
            case_complete=(directory/'complete.json').exists()
            if not case_complete:
                partial.append(directory.relative_to(run).as_posix())
                if not (directory/'ensembles/_scope.json').exists():continue
                marker=dict(scope=load(directory/'ensembles/_scope.json'))
            else:marker=load(directory/'complete.json')
            snapshot=read_snapshot(directory/'ensembles',expected_scope=marker['scope'])
            if case_complete and (marker['manifest_sha256']!=snapshot['manifest_sha256'] or marker['snapshot_id']!=snapshot['snapshot_id']):
                raise ValueError('Finalized raw collection seal changed')
            for name,digest in marker.get('metadata_sha256',{}).items():
                if sha(directory/name)!=digest:raise ValueError('Sealed query/seed/cost metadata changed')
            query=load(directory/'query.json')
            if sha(directory/'query.npz')!=query['query_sha256']:raise ValueError('q50 logits/query changed')
            with np.load(directory/'query.npz') as data:query_scale=data['tokenizer_scale'].copy()
            q=query['q50'];paths=0
            for m,a in snapshot['records']:
                np.testing.assert_array_equal(a['tokenizer_scale'],query_scale)
                expected=decode_token_samples_to_values(tokenizer,torch.from_numpy(a['tokens']),
                                                        torch.from_numpy(a['tokenizer_scale'])).numpy()
                np.testing.assert_array_equal(expected,a['values'])
                if np.any(a['tokens']<config.n_special_tokens) or np.any(a['tokens']>=config.n_tokens):
                    raise ValueError('Non-numerical model token')
                if any(str(t) not in q for t in a['tokens'][:,0]):raise ValueError('First token outside actual q50')
                if hashlib.sha256(a['context'].tobytes()).hexdigest()!=marker['scope']['context_sha256']:
                    raise ValueError('Raw context changed')
                identity=m['identity'];seed=int(m['metadata']['rng']['seed']);paths+=len(a['tokens'])
                forced=identity.get('forced_tokens')
                if forced is not None:np.testing.assert_array_equal(a['tokens'][:,0],forced)
                rows.append(dict(phase=phase,dataset_id=identity['dataset_id'],series_id=identity['series_id'],
                    window_id=identity['window_id'],object_id=m['task_id'],label=identity['label'],
                    N=len(a['tokens']),seed=seed,effective32=seed&0xffffffff,
                    generation_seconds=m['metadata']['generation_seconds'],
                    manifest_sha256=sha(directory/'ensembles'/m['task_id']/'manifest.json'),
                    tokens_array_sha256=m['arrays']['tokens']['sha256'],values_array_sha256=m['arrays']['values']['sha256']))
            cases.append(dict(phase=phase,window_id=marker['scope']['window_id'],
                dataset_id=marker['scope']['dataset_id'],series_id=marker['scope']['series_id'],
                ensembles=len(snapshot['records']),paths=paths,support_size=len(q),
                case_status='complete' if case_complete else 'partial',
                complete_sha256=sha(directory/'complete.json') if case_complete else None))
            for item in marker.get('parity',[]):
                if not all(item[k] for k in ('logits_close','q50_close','same_support')):
                    raise ValueError('Actual decoder parity failed')
                parity.append(dict(phase=phase,window_id=marker['scope']['window_id'],**item))
    ids=[r['object_id'] for r in rows];seeds=[r['effective32'] for r in rows]
    if len(set(ids))!=len(ids) or len(set(seeds))!=len(seeds):raise ValueError('New-new raw object/RNG alias')
    old_seeds=set()
    for path in (run/'historical_manifest_audit').glob('*.json'):old_seeds.update(load(path)['effective32'])
    prospective=[r for r in rows if r['phase'] in ('reference','benchmark')]
    if {r['effective32'] for r in prospective}&old_seeds:raise ValueError('Prospective-historical RNG alias')
    planned=set(load(run/'seed_audit_before_collection.json')['prospective_effective32'])
    if any(r['seed'] not in planned for r in prospective):raise ValueError('Unplanned prospective RNG stream')
    pd.DataFrame(rows).to_csv(run/'sample_manifest_index.csv',index=False)
    pd.DataFrame(cases).to_csv(run/'finalized_case_index.csv',index=False)
    pd.DataFrame(parity).to_csv(run/'parity_checks.csv',index=False)
    # Actual inter-result wall intervals include query replay, sidecar/journal I/O
    # and transitions; a conservative sensitivity, never the prespecified timer.
    result_files=[]
    for path in (run/'benchmark').glob('*/*.json'):
        if re.fullmatch(r'rep\d+_(natural|uniform|adaptive)\.json',path.name):result_files.append(path)
    result_files.sort(key=lambda p:p.stat().st_mtime_ns)
    reference_ends=[(run/'reference'/r['window_id']/'complete.json').stat().st_mtime_ns for r in cases if r['phase']=='reference']
    previous=max(reference_ends) if reference_ends else None;wall_rows=[]
    for path in result_files:
        row=load(path);end=path.stat().st_mtime_ns
        def in_one_attempt(a):
            start=datetime.fromisoformat(a['start_utc']).timestamp()*1e9
            stop=datetime.fromisoformat(a['end_utc']).timestamp()*1e9
            return previous is not None and start<=previous<=end<=stop
        same_attempt=any(in_one_attempt(a) for a in attempts)
        wall_rows.append(dict(window_id=row['window']['window_id'],dataset_id=row['window']['dataset_id'],
            series_id=row['window']['series_id'],rep=row['rep'],method=row['method'],
            component_seconds=row['total_seconds'],inter_result_wall_seconds=(end-previous)/1e9 if same_attempt else None,
            crosses_restart_or_initialization=not same_attempt,
            convention='Filesystem UTC inter-result intervals assign transitions to following method;exclude intervals crossing worker restart/human debugging. Failed compute and new cold startup remain charged. Sensitivity only,not a monotonic per-method stopwatch.'))
        previous=end
    pd.DataFrame(wall_rows).to_csv(run/'end_to_end_wall_sensitivity.csv',index=False)
    model_seconds=sum(a.get('wall_seconds',a['allocated_seconds']) for a in attempts)
    protocol=load(run/'protocol.json');nref=sum(c['phase']=='reference' and c['case_status']=='complete' for c in cases)
    nbench=sum(c['phase']=='benchmark' and c['case_status']=='complete' for c in cases)
    summary=dict(status='complete' if nref==len(protocol['windows']) and nbench==len(protocol['benchmark_windows']) else 'bounded_partial',
        closed_utc=datetime.now(timezone.utc).isoformat(),cases=cases,partial_case_directories=partial,
        reference_sources=nref,benchmark_sources=nbench,
        completed_ensembles=len(rows),saved_paths=sum(r['N'] for r in rows),
        path_count_scope='All atomically finalized raw ensembles,including preserved partial cases;scientific analysis requires completed case markers.',
        prospective_saved_paths=sum(r['N'] for r in prospective),model_process_seconds=model_seconds,
        parity_checks=len(parity),prospective_parity_checks=sum(p['phase']=='reference' for p in parity),
        max_logit_abs_error=max((p['logit_abs_max'] for p in parity),default=None),
        max_q50_abs_error=max((p['q50_abs_max'] for p in parity),default=None),
        parity_tolerance='Combined logits atol1e-5/rtol1e-4; q50 atol1e-6/rtol1e-4; exact support equality.',
        raw_dequantization_exact=True,pinned_checkpoint_hashes_verified=True,
        new_new_effective32_aliases=0,prospective_historical_effective32_aliases=0,
        independent_reference_benchmark_namespaces=True,
        failed_model_attempts=[a for a in attempts if a['status']!='complete'],
        failed_draw_note='The historical microbenchmark timed out inside an unfinalized draw. Finalized objects were reused on resume; no finalized paths are counted twice. Unpersisted in-flight sampling is not reported as an exact attempted-path count; all failed-process wall time is charged.',
        files={name:sha(run/name) for name in ['sample_manifest_index.csv','finalized_case_index.csv','parity_checks.csv','end_to_end_wall_sensitivity.csv']},
        protocol_sha256=sha(run/'protocol.json'),production_freeze_sha256=sha(run/'production_freeze.json'))
    save_json(run/'collection_complete.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('cases','failed_model_attempts')},indent=2),flush=True)


def preservation(run):
    with gzip.open(run/'prior_artifact_stats.json.gz','rt',encoding='utf-8') as stream:old=json.load(stream)
    changed=[]
    for name,pair in old.items():
        p=ROOT/name
        if not p.exists():changed.append(dict(path=name,reason='missing'));continue
        s=p.stat()
        if [s.st_size,s.st_mtime_ns]!=pair:changed.append(dict(path=name,reason='size_or_mtime_changed'))
    entry=load(run/'entry_tracked_sha256.json');modified=[]
    permitted={'codex-prompts/CURRENT_TASK.md','docs/research/FPA_STATUS.md','docs/research/FPA_HANDOFF.md',
        'docs/research/FPA_DECISIONS.md','docs/README.md','docs/reference/README_CHRONOS.md',
        'docs/reference/PROJECT_STRUCTURE.md','docs/research/README_WORKFLOW_V2.md',
        'docs/research/FPA_PROTOCOL_EXPLORATORY.md',
        'tests/README.md','scripts/maintenance/prepare_chatgpt_handout.py',
        'tests/chronos_fpa/integration/test_chatgpt_handout.py'}
    unexpected=[]
    for name,digest in entry.items():
        if not (ROOT/name).exists() or sha(ROOT/name)!=digest:
            modified.append(name)
            if name not in permitted:unexpected.append(name)
    save_json(run/'preservation.json',dict(status='pass' if not changed and not unexpected else 'fail',
        old_data_result_files=len(old),changed_old_artifacts=changed,modified_entry_tracked_paths=modified,
        unexpected_tracked_changes=unexpected,scope='Prior datasets and all historical result roots by size/mtime; every entry-tracked source/report by SHA256. Canonical active documentation/handout maintenance is explicitly allowed; historical scientific source/reports are preserved.'))
    if changed or unexpected:raise ValueError('Historical preservation mismatch; review before claiming success')
    print('PRESERVATION PASS',len(old),'old artifact stat pairs; historical sources/reports unchanged',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True)
    p.add_argument('--mode',choices=['close_collection','preservation'],required=True)
    a=p.parse_args();run=Path(a.root).resolve()
    close_collection(run) if a.mode=='close_collection' else preservation(run)
