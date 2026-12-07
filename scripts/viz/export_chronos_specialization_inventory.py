"""Finalized raw-object and reference-ID index, with joint stream/policy checks."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from ensemble_store import read_snapshot
from analyze_chronos_specialization import load,save,sha,csv


def main(args):
    run=Path(args.root).resolve();rows=[];streams=[];objects=[];auxiliary=[];refindex=[];query_by_window={}
    protocol=load(run/'protocol.json');historical=set(load(run/'seed_audit_before_collection.json')['historical_effective32'])
    for phase in ('calibration','reference','benchmark'):
        plan=load(run/'calibration_protocol.json') if phase=='calibration' else protocol
        windows=plan['benchmark_windows'] if phase=='benchmark' else plan['windows']
        for w in windows:
            d=run/phase/w['window_id']
            if not (d/'complete.json').exists():continue
            marker=load(d/'complete.json');complete_sha256=sha(d/'complete.json');snapshot=read_snapshot(d/'ensembles',marker['object_ids'],marker['scope'])
            if snapshot['manifest_sha256']!=marker['manifest_sha256']:raise ValueError('Final snapshot changed')
            if any(sha(d/name)!=digest for name,digest in marker['metadata_sha256'].items()):raise ValueError('Final cost/query metadata changed')
            query=load(d/'query.json')
            if phase=='reference':query_by_window[w['window_id']]=query
            if phase=='benchmark':
                reference=query_by_window[w['window_id']]
                if query['q50']!=reference['q50'] or query['greedy']!=reference['greedy']:raise ValueError('Reference/benchmark policy changed')
            bylabel={}
            for m,a in snapshot['records']:
                if np.any(a['tokens']<2) or np.any(a['tokens']>=4096):raise ValueError('Special/out-of-vocabulary token saved')
                if m['arrays']['context']['sha256']!=w['context_sha256']:raise ValueError('Context checksum changed')
                oid=m['task_id'];seed=int(m['metadata']['rng']['seed'])&0xffffffff;objects.append(oid);streams.append(seed);bylabel[m['identity']['label']]=oid
                rows.append(dict(phase=phase,dataset_id=w['dataset_id'],series_id=w['series_id'],window_id=w['window_id'],object_id=oid,label=m['identity']['label'],N=len(a['tokens']),seed=m['metadata']['rng']['seed'],effective32=seed,
                    generation_seconds=m['metadata']['generation_seconds'],manifest_sha256=marker['manifest_sha256'][oid],tokens_array_sha256=m['arrays']['tokens']['sha256'],values_array_sha256=m['arrays']['values']['sha256'],complete_sha256=complete_sha256))
            if phase=='reference':refindex.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],reference0_object=bylabel['reference_block0'],reference1_object=bylabel['reference_block1'],N_each_token_block=marker['N_per_block_token'],reference_paths=marker['paths'],reference_complete_sha256=complete_sha256))
            else:
                for p in d.glob('rep*_allocation.json'):
                    allocation=load(p)
                    if allocation['partition_labels'] is not None:auxiliary.extend(allocation['token_rng_seeds'])
            print('RAW INDEX',phase,w['dataset_id'],w['series_id'],len(snapshot['records']),flush=True)
    if len(set(objects))!=len(objects) or len(set(streams+auxiliary))!=len(streams+auxiliary):raise ValueError('New-new raw object or effective32 RNG alias')
    if historical&set(streams+auxiliary):raise ValueError('New-historical RNG alias')
    frame=pd.DataFrame(rows);frame.to_csv(run/'sample_manifest_index.csv',index=False,lineterminator='\n');csv(run/'benchmark_reference_index.csv',refindex)
    if (run/'benchmark_analysis_v1/per_repetition.csv').exists():
        data=pd.read_csv(run/'benchmark_analysis_v1/per_repetition.csv');data.merge(pd.DataFrame(refindex),on=['window_id','dataset_id','series_id'],validate='many_to_one').to_csv(run/'benchmark_per_repetition_indexed.csv',index=False,lineterminator='\n')
    save(run/'raw_inventory_complete.json',dict(status='pass',new_saved_paths=int(frame.N.sum()),prospective_paths=int(frame[frame.phase.isin(['reference','benchmark'])].N.sum()),objects=len(objects),distinct_generation_effective32=len(set(streams)),distinct_auxiliary_effective32=len(set(auxiliary)),new_new_aliases=0,new_historical_aliases=0,paths_by_phase=frame.groupby('phase').N.sum().to_dict(),objects_by_phase=frame.groupby('phase').size().to_dict(),reference_benchmark_policy_equal=True,all_context_and_array_checksums_verified=True,qualification='Actual finalized objects counted once;natural estimators share paths. Effective32 uniqueness is not proof of statistical independence. Incomplete objects remain outside this index.'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
