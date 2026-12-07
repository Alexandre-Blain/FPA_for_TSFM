"""Context-only unused-ID selection, reusing the replication selection contract."""
from __future__ import annotations
import argparse,gzip,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/data')]
import bootstrap  # noqa:F401,E402
import numpy as np
from prepare_chronos_replication import (load,sha,identities,DATASETS,LAGS)
from prepare_chronos_incremental import source_files,row_batches,REVISION
from chronos_pilot_selection import context_features
from ensemble_store import task_id
from results_io import save_json


def prepare(run):
    if (run/'cohort.json').exists():raise FileExistsError('Cohort already frozen')
    old=ROOT/'result/incremental_campaign_20261126T132759Z';sources=[s for s in source_files(old) if s['dataset'] in DATASETS]
    for source in sources:
        if sha(ROOT/source['path'])!=source['sha256']:raise ValueError('Local source checksum changed')
    # Reuse verified previous historical audit sets, plus inspect every newer
    # metadata/ensemble manifest and all cohort catalogs. Raw paths/futures unread.
    excluded=set();contexts=set();seeds=set();audit=[]
    previous=ROOT/'result/replication_prospective_20261206'
    for p in (previous/'historical_manifest_audit').glob('*.json'):
        d=load(p);excluded.update(map(tuple,d['identities']));seeds.update(d['effective32']);audit.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),kind='previous_verified_inventory_audit'))
    names={'selection_manifest.json','cohort.json','cohort_pool.json','eligibility.json','selected_windows.json','selection.json','protocol.json','query.json','manifest.json'}
    for root in sorted((ROOT/'result').iterdir()):
        if not root.is_dir() or root==run:continue
        for p in root.rglob('*.json'):
            if p.name not in names or any(x in p.parts for x in ('source_used','before_worktree','source_full_token','source_frozen','source_snapshot','base_HEAD','historical_manifest_audit')):continue
            if p.name=='manifest.json' and root!=previous:continue # earlier manifests covered by audit sets
            d=load(p);found=identities(d);excluded.update(found)
            def walk(x):
                if isinstance(x,dict):
                    if 'context_sha256' in x:contexts.add(x['context_sha256'])
                    rng=x.get('rng',{});seed=rng.get('seed') if isinstance(rng,dict) else None
                    if seed is not None:seeds.add(int(seed)&0xffffffff)
                    for v in x.values():walk(v)
                elif isinstance(x,list):
                    for v in x:walk(v)
            walk(d)
            audit.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),identities=len(found)))
    pool=load(ROOT/'result/contribution_sprint_20261204/cohort_pool.json');anchors={ds:next(r['origin_timestamp_ns'] for r in pool['windows'] if r['dataset_id']==ds) for ds in DATASETS}
    available={ds:[] for ds in DATASETS};arrays={};rejected={}
    for source,series,values,times in row_batches(sources):
        ds=source['dataset'];series=str(series)
        if (ds,series) in excluded or len(values)<544:continue
        ts=times.to_numpy(zero_copy_only=False).astype('datetime64[ns]').astype(np.int64);step=int(ts[1]-ts[0]);delta=anchors[ds]-int(ts[0])
        if step<=0 or delta%step:continue
        origin=delta//step
        if origin<512 or origin+32>len(values):continue
        context=np.array(values.slice(origin-512,512).to_numpy(zero_copy_only=False),dtype=np.float32,copy=True)
        try:
            features=context_features(context)
            if not np.all(np.diff(ts[origin-512:origin])==step):raise ValueError('irregular_timestamps')
        except ValueError as e:
            key=ds+':'+str(e);rejected[key]=rejected.get(key,0)+1;continue
        h=hashlib.sha256(context.tobytes()).hexdigest()
        if h in contexts:continue
        selection=hashlib.sha256(f'specialization_night20261206:{ds}:{series}'.encode()).hexdigest()
        row=dict(dataset_id=ds,series_id=series,forecast_origin=int(origin),source_length=len(values),source_file=source['path'],source_sha256=source['sha256'],source_revision=REVISION,context_sha256=h,origin_timestamp_ns=anchors[ds],step_ns=step,lag=LAGS[ds],selection_hash=selection,**features)
        row['window_id']=task_id({k:row[k] for k in ('dataset_id','series_id','forecast_origin','context_sha256','source_sha256')});available[ds].append(row);arrays[row['window_id']]=context
    for ds in DATASETS:available[ds].sort(key=lambda r:(r['selection_hash'],r['series_id']))
    count=min(4,min(map(len,available.values())));panel=[];reserves=[];seen=set(contexts)
    # Remove duplicate context fingerprints prospectively, preserving frozen hash order.
    for ds in DATASETS:
        unique=[]
        for row in available[ds]:
            if row['context_sha256'] not in seen:unique.append(row);seen.add(row['context_sha256'])
        available[ds]=unique
    count=min(count,min(map(len,available.values())))
    for rank in range(count):
        for ds in DATASETS:panel.append(dict(available[ds][rank],balanced_rank=len(panel),dataset_rank=rank))
    for rank in range(count,min(count+4,min(map(len,available.values())))):
        for ds in DATASETS:reserves.append(dict(available[ds][rank],dataset_rank=rank))
    if len(panel)<8:raise ValueError('Fewer than8 balanced previously unused IDs; inference unavailable')
    with (run/'contexts.npz').open('xb') as f:np.savez_compressed(f,**{r['window_id']:arrays[r['window_id']] for r in panel+reserves})
    save_json(run/'cohort.json',dict(status='frozen_context_only_before_queries',created_utc=datetime.now(timezone.utc).isoformat(),windows=panel,technical_reserves=reserves,available_counts={ds:len(v) for ds,v in available.items()},exclusions=sorted(map(list,excluded)),excluded_context_fingerprints=len(contexts),exclusion_manifests=audit,context_rejections=rejected,local_sources=sources,replacement_rule='Only documented technical invalidity; frozen next same-dataset reserve; never weak scientific results',observed_future_used=False,independence='Original-series identity, one window each. Sensor/station dependence unknown; new to experiments is not pretraining unseen.'))
    # Disjoint explicit low32 band; all model + token-selection RNG seeds listed before collection.
    prospective=[3100000000+rank*100000+rep*1000+method*100+block for rank in range(len(panel)) for rep in range(8) for method in range(5) for block in (0,1,2,4,5)]
    prospective += [3100000000+rank*100000+9*1000+7*100+block for rank in range(len(panel)) for block in (0,1)]
    prospective += [3100000000+rank*100000+rep*1000+method*100+block for rank in (20,21) for rep in range(2) for method in range(5) for block in (0,1,2,4,5)]
    if set(prospective)&seeds:raise ValueError('New-historical effective32 seed alias')
    save_json(run/'seed_audit_before_collection.json',dict(status='pass',historical_effective32=sorted(seeds),planned_effective32=prospective,new_historical_aliases=0,qualification='Distinct streams do not prove independence'))
    save_json(run/'identity_audit.json',dict(status='pass',selected=len(panel),historical_id_overlap=0,historical_context_overlap=0,selected_contexts_unique=True))
    print('FROZEN',len(panel),'new IDs, exclusions',len(excluded),'historical seeds',len(seeds),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);prepare(p.parse_args().root.resolve())
