"""Freeze historical development and context-only unused-source test inputs."""
from __future__ import annotations
import argparse,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/data'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
from results_io import save_json
from ensemble_store import task_id,read_snapshot
from prepare_chronos_replication import identities,DATASETS,LAGS,sha,load
from prepare_chronos_incremental import source_files,row_batches,REVISION
from chronos_pilot_selection import context_features
from benchmark_chronos_methodological import complete_snapshot

OLD=ROOT/'result/incremental_campaign_20261126T132759Z'
TRAIN={'monash_london_smart_meters':20,'monash_electricity_hourly':20,'monash_traffic':21,'monash_pedestrian_counts':19}
VALID={'monash_london_smart_meters':8,'monash_electricity_hourly':8,'monash_traffic':10,'monash_pedestrian_counts':6}


def order(rows,label):
    return sorted(rows,key=lambda w:hashlib.sha256((label+':'+w['window_id']).encode()).hexdigest())


def development(run):
    if (run/'development_cohort.json').exists():raise FileExistsError('Development already frozen')
    cohort=load(OLD/'cohort.json')['windows'];selected=[]
    for split,counts in [('train',TRAIN),('validation',VALID)]:
        panels={ds:order([w for w in cohort if w['study']=='H1' and w['split']==split and w['dataset_id']==ds],split)[:n] for ds,n in counts.items()}
        if any(len(panels[ds])!=n for ds,n in counts.items()):raise ValueError('Insufficient historical development sources')
        for i in range(max(counts.values())):
            for ds in counts:
                if i<len(panels[ds]):selected.append(dict(panels[ds][i],balanced_rank=len(selected)))
    arrays={};receipts=[];dest=run/'historical_forecasts';dest.mkdir(exist_ok=True)
    with np.load(OLD/'contexts.npz') as data:
        for w in selected:arrays[w['window_id']]=data[w['window_id']].copy()
    for w in selected:
        wid=w['window_id'];d=OLD/'H1'/wid;marker=load(d/'complete.json')
        if marker['status']!='complete':raise ValueError('Historical window incomplete')
        selected_ids=[]
        for object_id in marker['object_ids']:
            manifest=d/'ensembles'/object_id/'manifest.json'
            if sha(manifest)!=marker['manifest_sha256'][object_id]:raise ValueError('Bound historical manifest changed')
            if load(manifest)['identity']['role']=='natural':selected_ids.append(object_id)
        records=read_snapshot(d/'ensembles',selected_ids,marker['scope'])['records']
        naturals=sorted([(m,a) for m,a in records if m['identity']['role']=='natural'],key=lambda x:x[0]['identity']['block'])
        if [len(a['values']) for _,a in naturals]!=[20,20,20]:raise ValueError('Historical forecast is not N60')
        if not all('top20_entropy' in a for _,a in naturals):raise ValueError('No authentic path entropies')
        paths=np.concatenate([a['values'] for _,a in naturals]);tokens=np.concatenate([a['tokens'] for _,a in naturals])
        entropy=np.concatenate([a['top20_entropy'] for _,a in naturals]);forecast=paths.mean(0)
        np.testing.assert_array_equal(naturals[0][1]['context'],arrays[wid])
        if marker['scope']['model_revision']!='bd6a4fde8403b8469acd0abd52852b29dbe61c7b' or marker['scope']['policy']!='q50_valid_mask_T1_topk50_ties_topp1':raise ValueError('Historical model/policy incompatible')
        np.savez_compressed(dest/f'{wid}.npz',values=paths,tokens=tokens,top20_entropy=entropy,forecast=forecast)
        receipts.append(dict(window_id=wid,old_marker=d.relative_to(ROOT).as_posix()+'/complete.json',marker_sha256=sha(d/'complete.json'),
            snapshot_id=marker['snapshot_id'],object_ids=[m['task_id'] for m,_ in naturals],copied_npz_sha256=sha(dest/f'{wid}.npz'),
            forecast_sha256=hashlib.sha256(forecast.tobytes()).hexdigest(),forecast_dtype=str(forecast.dtype),
            generation_seconds=sum(m['metadata']['generation_seconds'] for m,_ in naturals),
            sga_replay_seconds=sum(m['metadata']['sga_replay_seconds'] for m,_ in naturals),
            sga_graph_seconds=sum(m['metadata']['sga_graph_seconds'] for m,_ in naturals),
            sga_score=float(np.mean([m['metadata']['sga_score'] for m,_ in naturals])),
            cost_scope='Historical recorded components, not present-day end-to-end timings. Reuse acquisition charged at recorded components for descriptive development costs.'))
    np.savez_compressed(run/'contexts.npz',**arrays)
    pilot=[next(w for w in selected if w['split']=='train' and w['dataset_id']==ds) for ds in TRAIN]
    save_json(run/'development_cohort.json',dict(status='frozen_before_new_queries',windows=selected,pilot_windows=pilot,train=80,validation=32,
        selection='stable identity hashes, balanced available counts; historical test/Weather excluded from fitting',observed_future_used_for_selection=False))
    save_json(run/'historical_forecast_provenance.json',dict(status='complete',windows=receipts))
    print('DEVELOPMENT_FROZEN',len(selected),'with authentic N60 entropy paths',flush=True)


def test_panel(run,count):
    if (run/'test_cohort.json').exists():raise FileExistsError('Test already frozen')
    if count%4 or not 24<=count<=80:raise ValueError('Balanced frozen panel24..80 required')
    excluded=set();contexts=set();audit=[];historical_seeds=set()
    # Earlier full manifest audits cover the oldest immutable stores.
    for p in (ROOT/'result/replication_prospective_20261206/historical_manifest_audit').glob('*.json'):
        x=load(p);excluded.update(map(tuple,x['identities']));historical_seeds.update(x['effective32'])
        audit.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),kind='previous_full_manifest_audit'))
    names={'selection_manifest.json','cohort.json','cohort_pool.json','eligibility.json','selected_windows.json','selection.json','protocol.json','query.json','seed_audit_before_collection.json'}
    for top in sorted((ROOT/'result').iterdir()):
        if not top.is_dir() or top==run:continue
        for p in top.rglob('*.json'):
            if p.name not in names or any(x.startswith('source_') or x in {'entry_sources','before_worktree','base_HEAD','historical_manifest_audit'} for x in p.parts):continue
            data=load(p);found=identities(data);excluded.update(found)
            def walk(x):
                if isinstance(x,dict):
                    if 'context_sha256' in x:contexts.add(x['context_sha256'])
                    for key in ['historical_effective32','planned_effective32']:
                        if key in x:historical_seeds.update(map(int,x[key]))
                    rng=x.get('rng',{});seed=rng.get('seed') if isinstance(rng,dict) else None
                    if seed is not None:historical_seeds.add(int(seed)&0xffffffff)
                    for v in x.values():walk(v)
                elif isinstance(x,list):
                    for v in x:walk(v)
            walk(data);audit.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),identities=len(found)))
    sources=[s for s in source_files(OLD) if s['dataset'] in DATASETS]
    for s in sources:
        if sha(ROOT/s['path'])!=s['sha256']:raise ValueError('Local source checksum changed')
    anchors=load(OLD/'cohort.json')['calendar_test_anchors_ns'];available={ds:[] for ds in DATASETS};arrays={};rejections={}
    for source,series,values,times in row_batches(sources):
        ds=source['dataset'];series=str(series)
        if (ds,series) in excluded or len(values)<544:continue
        ts=times.to_numpy(zero_copy_only=False).astype('datetime64[ns]').astype(np.int64);step=int(ts[1]-ts[0]);delta=int(anchors[ds])-int(ts[0])
        if step<=0 or delta%step:continue
        origin=delta//step
        if origin<512 or origin+32>len(values):continue
        c=np.array(values.slice(origin-512,512).to_numpy(zero_copy_only=False),dtype=np.float32,copy=True)
        try:
            features=context_features(c);scale=float(np.mean(abs(c[LAGS[ds]:].astype(float)-c[:-LAGS[ds]])))
            if not np.all(np.diff(ts[origin-512:origin])==step) or scale<=1e-12:raise ValueError('irregular_or_zero_scale')
        except ValueError as exc:
            key=ds+':'+str(exc);rejections[key]=rejections.get(key,0)+1;continue
        digest=hashlib.sha256(c.tobytes()).hexdigest()
        if digest in contexts:continue
        row=dict(dataset_id=ds,series_id=series,split='prospective_test',forecast_origin=int(origin),source_file=source['path'],source_sha256=source['sha256'],
            source_revision=REVISION,context_sha256=digest,origin_timestamp_ns=int(anchors[ds]),step_ns=step,lag=LAGS[ds],seasonal_scale=scale,
            selection_hash=hashlib.sha256(f'task_risk20261207:{ds}:{series}'.encode()).hexdigest(),**features)
        row['window_id']=task_id({k:row[k] for k in ['dataset_id','series_id','forecast_origin','context_sha256','source_sha256']})
        available[ds].append(row);arrays[row['window_id']]=c
    seen=set(contexts)
    for ds in DATASETS:
        unique=[]
        for w in sorted(available[ds],key=lambda w:(w['selection_hash'],w['series_id'])):
            if w['context_sha256'] not in seen:unique.append(w);seen.add(w['context_sha256'])
        available[ds]=unique
    if min(map(len,available.values()))<count//4:raise ValueError('Insufficient unused original sources for frozen panel')
    panel=[dict(available[ds][i],balanced_rank=112+i*4+j) for i in range(count//4) for j,ds in enumerate(DATASETS)]
    with np.load(run/'contexts.npz') as data:combined={k:data[k].copy() for k in data.files}
    combined.update({w['window_id']:arrays[w['window_id']] for w in panel})
    # Context archive changes only before any new test query; development contexts identical.
    np.savez_compressed(run/'contexts_with_test.npz',**combined)
    save_json(run/'test_cohort.json',dict(status='frozen_context_only_before_queries',created_utc=datetime.now(timezone.utc).isoformat(),windows=panel,
        available_counts={ds:len(v) for ds,v in available.items()},excluded_identities=sorted(map(list,excluded)),excluded_contexts=len(contexts),
        exclusion_manifests=audit,context_rejections=rejections,local_sources=sources,observed_future_used=False,
        independence='One window per original source; physical channels may correlate; pretraining exposure unknown. No outcome-dependent replacement.'))
    save_json(run/'historical_seed_inventory.json',dict(effective32=sorted(historical_seeds),scope='Previous full manifest audits plus all later seed audit plans/query metadata; unexecuted planned streams also excluded conservatively.'))
    print('TEST_CONTEXTS_FROZEN',len(panel),'historical identities',len(excluded),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('--phase',choices=['development','test'],required=True);p.add_argument('--count',type=int,default=64);a=p.parse_args()
    development(a.root.resolve()) if a.phase=='development' else test_panel(a.root.resolve(),a.count)
