"""Matched-N20 H1 propagation measurements, atomic per-window checkpoints.

No pretrained model or observed-future input. Reproduction requires local raw
finalized H1 artifacts. Existing destinations are never overwritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from chronos_temporal_propagation import (compare_block, context_phi,
    PROFILE_NAMES, selected_candidate, MODELS)
from chronos_methodological_features import grouped_records
from chronos_offline_precision import distances
from chronos_distances import empirical_w1_by_horizon
from benchmark_chronos_methodological import complete_snapshot,load,save,digest,clean,csv
from results_io import publish_directory


def compact(path,value):
    with path.open('w',encoding='utf-8') as stream:
        json.dump(clean(value),stream,separators=(',',':'),ensure_ascii=False)
        stream.flush();os.fsync(stream.fileno())


def npz(path,**values):
    with path.open('wb') as stream:
        np.savez_compressed(stream,**values);stream.flush();os.fsync(stream.fileno())


def checked_window(path):
    marker=load(path/'complete.json')
    if marker['status']!='complete':raise ValueError('Incomplete reduction')
    for name,value in marker['files'].items():
        if digest(path/name)!=value:raise ValueError('Reduction changed: '+name)
    return load(path/'measurements.json')


def main(args):
    start=time.perf_counter();cpu=time.process_time();run=Path(args.run);out=Path(args.output)
    if out.exists():raise FileExistsError(out)
    pending=out.with_name(out.name+'.pending');pending.mkdir(parents=True,exist_ok=True)
    sources=[Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_temporal_propagation.py',
             ROOT/'code/chronos_fpa/analysis/chronos_propagation_baselines.py',ROOT/'code/chronos_fpa/analysis/chronos_offline_precision.py']
    source_hashes={str(p.relative_to(ROOT)):digest(p) for p in sources}
    source_copy=pending/'source_used';source_copy.mkdir(exist_ok=True)
    for p in sources:
        target=source_copy/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() and digest(target)!=digest(p):raise ValueError('Executed source changed on resume')
        if not target.exists():target.write_bytes(p.read_bytes())
    plan_hash=digest(Path(args.plan));windows=[w for w in load(run/'cohort.json')['windows'] if w['study']=='H1']
    if len(windows)!=320 or len({(w['dataset_id'],w['series_id']) for w in windows})!=320:
        raise ValueError('Expected320 distinct original-series identities')
    if any(not (run/'H1'/w['window_id']/'complete.json').exists() for w in windows):raise ValueError('Missing finalized H1 source')
    all_rows=[];all_profiles=[];samples=[];receipts=[];selections=[];parity=[];residuals=[];seeds=set();streams=set()
    (pending/'windows').mkdir(exist_ok=True)
    for wi,w in enumerate(windows):
        wid=w['window_id'];destination=pending/'windows'/wid
        if destination.exists():
            data=checked_window(destination)
            if data['source_hashes']!=source_hashes or data['plan_sha256']!=plan_hash:raise ValueError('Incompatible completed reduction on resume')
        else:
            print(f'Read finalized H1 {wi+1}/320: {w["dataset_id"]} {w["series_id"]}',flush=True)
            directory=run/'H1'/wid;marker,records=complete_snapshot(directory)
            features=load(directory/'features.json');forks=load(directory/'forks.json')
            context=records[0][1]['context'];greedy=records[0][1]['greedy_values'];iqr=float(np.subtract(*np.percentile(context,[75,25])))
            if hashlib.sha256(context.tobytes()).hexdigest()!=w['context_sha256']:raise ValueError('Wrong source context')
            phi=context_phi(context)
            np.testing.assert_allclose(phi,features['lag1'],atol=1e-14)
            np.testing.assert_allclose(iqr,features['context_iqr'],atol=1e-12)
            sample_rows=[]
            for m,a in records:
                ident=m['identity'];rng=m['metadata']['rng'];prefix=ident['prefix']
                np.testing.assert_array_equal(a['tokens'][:,:len(prefix)],np.tile(prefix,(len(a['tokens']),1)))
                if ident['first_token_support'] and not np.isin(a['tokens'][:,len(prefix)],ident['first_token_support']).all():raise ValueError('Conditional support mismatch')
                np.testing.assert_array_equal(a['greedy_values'],greedy);np.testing.assert_array_equal(a['context'],context)
                sample_rows.append(dict(window_id=wid,object_id=m['task_id'],manifest_sha256=marker['manifest_sha256'][m['task_id']],
                    role=ident['role'],b=ident['position'],token=ident.get('token'),block=ident['block'],N=len(a['values']),
                    seed=int(rng['seed']),effective32=int(rng['seed'])%2**32,stream_id=rng['stream_id']))
            rows=[];profiles=[];residual_rows=[];old_w1=[];old_profiles=[];old_null=[];weighted=[];full_pairs={}
            prefix_mass=1.
            for fork in forks:
                b=fork['b'];np.testing.assert_allclose(prefix_mass,fork['greedy_prefix_mass'],atol=1e-14)
                prefix_mass*=fork['probabilities'][str(fork['greedy'])]
                if b not in (0,4,9):continue
                tokens,weights,groups=grouped_records(records,fork);gi=tokens.index(fork['greedy'])
                controls=[(m,a) for m,a in records if m['identity']['role']=='null' and m['identity']['position']==b]
                if len(controls)!=1 or len(controls[0][1]['values'])!=20:raise ValueError('Exactly one N20 null required')
                nm,na=controls[0];reference=[a['values'] for m,a in groups[gi]];ref40=np.concatenate(reference)
                n=na['values'];old_null.append(empirical_w1_by_horizon(ref40[:,b+1:b+23],n[:,b+1:b+23]).mean()/iqr)
                ww=ee=0.
                for token,weight,pair in zip(tokens,weights,groups):
                    if token==fork['greedy']:continue
                    a40=np.concatenate([a['values'] for m,a in pair]);old=distances(a40[:,b+1:b+23],ref40[:,b+1:b+23])
                    ww+=weight*old['w1']/iqr;ee+=weight*old['ed']/iqr
                    if token is None:
                        for block in (0,1):
                            d=distances(pair[block][1]['values'][:,b+1:b+23],reference[block][:,b+1:b+23])
                            residual_rows.append(dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],b=b,block=block,weight=weight,w1=d['w1']/iqr,ed=d['ed']/iqr,note='Residual mixture; no singleton J baseline'))
                        continue
                    old_w1.append(old['w1']/iqr);old_profiles.append(empirical_w1_by_horizon(a40[:,b+1:b+23],ref40[:,b+1:b+23])/iqr)
                    values=float(fork['candidate_values'][str(token)]);jump=values-float(greedy[b])
                    common=dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],split=w['split'],b=b,token=token,greedy_token=fork['greedy'],
                        q50=float(weight),prefix_probability=float(fork['greedy_prefix_mass']),joint_prefix_token_probability=float(weight*fork['greedy_prefix_mass']),
                        entropy_q50=float(fork['entropy_q50']),J_raw=jump,J_iqr=jump/iqr,abs_J_iqr=abs(jump)/iqr,iqr=iqr,context_std=float(context.std()),phi=phi,
                        token_offset=token-fork['greedy'],bin_width_iqr=abs(jump/(token-fork['greedy']))/iqr,residual_mass=fork['residual_mass'],
                        null_object_id=nm['task_id'],null_blocks_available=1)
                    pp=np.full((2,31,len(PROFILE_NAMES)),np.nan,dtype=np.float32)
                    for block in (0,1):
                        am,aa=pair[block];gm,ga=groups[gi][block]
                        if not np.equal(aa['values'][:,b],values).all() or not np.equal(ga['values'][:,b],greedy[b]).all():raise ValueError('Dequantized forced-value mismatch')
                        metrics,profile=compare_block(ga['values'],aa['values'],n,b,phi,iqr)
                        pp[block,:len(profile)]=profile
                        rows.append({**common,'block':block,'alternative_object_id':am['task_id'],'reference_object_id':gm['task_id'],**metrics})
                    profiles.append(pp);full_pairs[b,token]=(groups[gi],pair,controls[0])
                weighted.append((fork['greedy_prefix_mass'],ww,ee))
            den=sum(m for m,_,_ in weighted)
            reproduced={'F1_mean_W1':np.mean(old_w1),'F1_same_token_W1':np.mean(old_null),
                'F2_prefix_q_weighted_W1':sum(m*v for m,v,e in weighted)/den,'F2_prefix_q_weighted_ED':sum(m*e for m,v,e in weighted)/den,
                'F3_q90_W1':np.quantile(old_w1,.9),'F3_max_W1':max(old_w1),
                'F5_late8_W1':np.mean([p[-8:].mean() for p in old_profiles]),'F5_early_minus_late_W1':np.mean([p[:8].mean()-p[-8:].mean() for p in old_profiles])}
            error=max(abs(value-features[name])/max(1,abs(features[name])) for name,value in reproduced.items())
            if error>1e-10:raise ValueError('Historical H1 feature mismatch')
            chosen=selected_candidate(rows);key=chosen['b'],chosen['token'];gp,ap,(nm,na)=full_pairs[key]
            selection={k:chosen[k] for k in common};selection['discovery_min3_ed']=min(chosen[f'fixed22_{m}_ed'] for m in MODELS)
            selection['selection_rule']='block0 maximum min(greedy,persistent,ar1) ED; b/token ties'
            receipt=dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],complete_marker_sha256=digest(directory/'complete.json'),
                snapshot_id=marker['snapshot_id'],ensembles=len(records),paths=marker['paths'],context_sha256=w['context_sha256'])
            data=dict(status='complete',source_hashes=source_hashes,plan_sha256=plan_hash,rows=rows,samples=sample_rows,
                receipt=receipt,selection=selection,parity=dict(window_id=wid,feature_count=len(reproduced),max_relative_error=error),residuals=residual_rows)
            temp=destination.with_name('.pending-'+wid);temp.mkdir(exist_ok=False)
            compact(temp/'measurements.json',data);npz(temp/'profiles.npz',profiles=np.stack(profiles))
            npz(temp/'selected_paths.npz',G0=gp[0][1]['values'],G1=gp[1][1]['values'],A0=ap[0][1]['values'],A1=ap[1][1]['values'],N=na['values'],context=context)
            save(temp/'complete.json',dict(status='complete',files={p.name:digest(p) for p in temp.iterdir() if p.is_file()}));publish_directory(temp,destination)
        for s in data['samples']:
            if s['effective32'] in seeds or s['stream_id'] in streams:raise ValueError('Effective RNG alias or duplicate stream')
            seeds.add(s['effective32']);streams.add(s['stream_id'])
        all_rows.extend(data['rows']);samples.extend(data['samples']);receipts.append(data['receipt']);selections.append(data['selection']);parity.append(data['parity']);residuals.extend(data['residuals'])
        with np.load(destination/'profiles.npz',allow_pickle=False) as archive:all_profiles.append(archive['profiles'])
        print(f'Finalized H1 reduction {wi+1}/320',flush=True)
    csv(pending/'candidate_blocks.csv',all_rows);csv(pending/'sample_manifest_index.csv',samples)
    csv(pending/'selections_block0.csv',selections);csv(pending/'residual_mixtures.csv',residuals);csv(pending/'historical_H1_feature_parity.csv',parity)
    # profiles are ordered by adjacent (block0,block1) candidate rows.
    rows=pd.DataFrame(all_rows);csv(pending/'profile_index.csv',rows[rows.block.eq(0)][['window_id','dataset_id','series_id','b','token']].reset_index(drop=True))
    npz(pending/'profiles.npz',profiles=np.concatenate(all_profiles),profile_names=np.array(PROFILE_NAMES))
    save(pending/'raw_receipts.json',receipts)
    save(pending/'manifest.json',dict(status='complete',windows=len(windows),candidate_tokens=int(len(all_rows)/2),candidate_blocks=len(all_rows),
        ensembles=len(samples),paths=sum(r['paths'] for r in receipts),effective32_seeds=len(seeds),profile_names=PROFILE_NAMES,normalization='context IQR',
        source_hashes=source_hashes,plan_sha256=plan_hash,input_hashes={str(p):digest(p) for p in [run/'cohort.json',run/'frozen_config.json']},
        observed_futures_read=False,new_model_draws=0,wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu))
    save(pending/'complete.json',dict(status='complete',files={p.relative_to(pending).as_posix():digest(p) for p in pending.rglob('*') if p.is_file()}))
    publish_directory(pending,out)
    print('Primary measurements complete',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',default='result/incremental_campaign_20261126T132759Z')
    p.add_argument('--output',required=True);p.add_argument('--plan',required=True)
    main(p.parse_args())
