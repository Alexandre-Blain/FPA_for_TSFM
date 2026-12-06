"""Read-only preflight of existing evidence and preparation of fixed inputs."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from benchmark_chronos_methodological import load,save,digest,complete_snapshot
from results_io import publish_directory


def main(args):
    root=Path(args.root).resolve();old=ROOT/'result/whitebox_topology_20261204'
    marker=load(old/'complete.json');assert marker['status']=='complete'
    for rel,value in marker['files_sha256'].items():assert digest(old/rel)==value,rel
    clouds=pd.read_csv(old/'saved_state_v1/clouds.csv');assert len(clouds)==24 and int(clouds.h1_bars.sum())==0
    review=load(old/'review_v1/review.json');assert review['old_selector_same_choices']==7
    tests=next((old/'attempts').glob('*final_pytest*.log')).read_text(encoding='utf-8');assert '403 passed' in tests
    plan=load(root/'sprint_plan.json');pending=root/'preflight.pending';pending.mkdir();packet={};queries=[];sources=[]
    labels=pd.read_csv(old/'saved_state_norm_controls/candidates.csv')
    run=ROOT/'result/incremental_campaign_20261126T132759Z';cache=load(run/'model_cache.json')
    for name,item in cache['files'].items():assert digest(Path(cache['snapshot'])/name)==item['sha256']
    config=load(Path(cache['snapshot'])/'config.json');assert config['num_decoder_layers']==4 and config['d_model']==384
    cohort=load(ROOT/'result/methodological_sprint_20261203/whitebox_v1/manifest.json')['plan']['cohort']
    for w in cohort:
        wid=w['window_id'];complete,records=complete_snapshot(run/'H1'/wid)
        raw=next(a for m,a in records if m['identity']['role']=='natural')
        packet[wid+'_context']=raw['context'];packet[wid+'_greedy']=raw['greedy_tokens']
        for f in [f for f in load(run/'H1'/wid/'forks.json') if f['b'] in plan['positions']]:
            assert len(f['selected_tokens'])==5
            data=labels[(labels.window_id==wid)&(labels.b==f['b'])]
            assert set(data.token)==set(f['selected_tokens'])-{f['greedy']}
            for block in (0,1):
                for t in f['selected_tokens']:
                    matches=[(m,a) for m,a in records if m['identity']['role']=='conditional' and m['identity']['position']==f['b'] and m['identity']['token']==t and m['identity']['block']==block]
                    assert len(matches)==1 and len(matches[0][1]['tokens'])==20
                    if t!=f['greedy']:
                        assert data[data.token==t].iloc[0][f'alt_id_block{block}']==matches[0][0]['task_id']
            queries.append(dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],
                context_sha256=w['context_sha256'],prefix=raw['greedy_tokens'][:f['b']].tolist(),**f))
        sources.append(dict(**w,snapshot_id=complete['snapshot_id'],ensembles=len(records),paths=sum(len(a['values']) for _,a in records)))
    assert len(queries)==24 and len(labels)==96
    np.savez_compressed(pending/'contexts.npz',**packet);save(pending/'queries.json',queries);save(pending/'sources.json',sources)
    save(pending/'model_cache.json',cache);labels.to_csv(pending/'labels.csv',index=False)
    save(pending/'checks.json',dict(utc=datetime.now(timezone.utc).isoformat(),prior_root_verified_files=len(marker['files_sha256']),
        prior_claims_verified=True,old_complete_sha256=digest(old/'complete.json'),model_files_verified=cache['files'],
        candidate_labels_matched=96,reference_candidates=24,queries=120,source_count=8,
        raw_ensemble_count=sum(w['ensembles'] for w in sources),raw_path_count=sum(w['paths'] for w in sources),
        policy='unchanged q50; runtime root and post-token parity mandatory in the sole model attempt'))
    save(pending/'complete.json',dict(status='complete',files_sha256={p.name:digest(p) for p in pending.iterdir() if p.is_file()}))
    publish_directory(pending,root/'preflight')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
