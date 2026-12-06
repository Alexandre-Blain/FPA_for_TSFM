"""Frozen, local-only prospective collection for the December4 research sprint.

Run only under run_chronos_contribution.py. Existing decoding/store components
provide conditioned sampling, replay parity, immutable objects and final seals.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import torch
from chronos_io import load_chronos_t5_raw
from chronos_exploratory import CachedDecoder
from chronos_decoding import decode_token_samples_to_values, _mask_to_chronos_value_tokens
from chronos_incremental_collection import WindowCollector, fork_descriptors
from results_io import save_json


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def verify(root):
    freeze=load(root/'collection_freeze.json')
    for name,value in freeze['sources'].items():
        if sha(ROOT/name)!=value or sha(root/'source_used'/name)!=value:raise ValueError('Frozen collection source changed: '+name)
    for name,value in freeze['inputs'].items():
        if sha(root/name)!=value:raise ValueError('Frozen collection input changed: '+name)
    cache=load(ROOT/'result/incremental_campaign_20261126T132759Z/model_cache.json')
    for name,row in cache['files'].items():
        if sha(Path(cache['snapshot'])/name)!=row['sha256']:raise ValueError('Pinned cached model changed')
    return freeze


def query(root,bundle):
    if (root/'eligibility.json').exists():raise FileExistsError('Eligibility already frozen')
    model,tokenizer,mc=bundle;rows=[];pool=load(root/'cohort_pool.json')['windows']
    with np.load(root/'contexts.npz') as contexts:
        for w in pool:
            path=root/'queries'/w['window_id'];path.mkdir(parents=True,exist_ok=True)
            if (path/'complete.json').exists():
                row=load(path/'complete.json')
                if sha(path/'query.npz')!=row['query_sha256']:raise ValueError('Query changed')
                rows.append(row);continue
            start=time.perf_counter();context=contexts[w['window_id']].copy()
            ids,mask,scale=tokenizer.context_input_transform(torch.from_numpy(context)[None])
            engine=CachedDecoder(model,mc,ids,mask);greedy=engine.greedy(32)
            forks=fork_descriptors(engine,tokenizer,scale,greedy)
            p=[]
            for b in range(10):
                logits=engine.prefix_state(greedy[:b].tolist()).logits
                p.append(torch.softmax(_mask_to_chronos_value_tokens(logits,mc),-1)[0].numpy())
            f=forks[0];g=f['greedy'];q={int(t):float(v) for t,v in f['probabilities'].items()}
            a=min((t for t in q if t!=g),key=lambda t:(-q[t],t))
            values=decode_token_samples_to_values(tokenizer,greedy[None],scale).numpy()[0]
            with (path/'query.npz').open('wb') as stream:
                np.savez_compressed(stream,greedy_tokens=greedy.numpy(),greedy_values=values,context=context,p_sel=np.asarray(p))
            save_json(path/'forks.json',forks)
            row=dict(window=w,greedy=g,alternative=a,q50=q[a],p_sel=float(p[0][a]),eligible=q[a]>=.05,
                query_sha256=sha(path/'query.npz'),forks_sha256=sha(path/'forks.json'),setup_seconds=time.perf_counter()-start,status='complete')
            save_json(path/'complete.json',row);rows.append(row)
            print('QUERY',w['dataset_id'],w['series_id'],'q50',q[a],'eligible',row['eligible'],flush=True)
    selected=[];expansion=[]
    for ds in load(root/'sprint_plan.json')['prospective_common']['datasets']:
        eligible=[r for r in rows if r['window']['dataset_id']==ds and r['eligible']]
        selected.extend(eligible[:2]);expansion.extend(eligible[2:6])
    save_json(root/'eligibility.json',dict(status='frozen_before_stochastic_continuations',queries=rows,initial=selected,expansion=expansion,
        planned_initial_family=10,unfilled_initial_slots=10-len(selected),observed_future_used=False))


def collector(root,w,bundle,freeze,phase):
    config=dict(model_revision=load(root/'sprint_plan.json')['model']['revision'],root_seed=2026120401,batch_size=32)
    run=root/'targeted' if phase=='replication' else root
    c=WindowCollector(run,w,bundle,config,phase,freeze['source_id'])
    return c


def common(root,bundle,freeze,expansion=False):
    if expansion:
        gate=load(root/'common_gate.json')
        if not gate['expand']:raise ValueError('Prospective common gate failed')
    rows=load(root/'eligibility.json')['expansion' if expansion else 'initial'];phase='expansion' if expansion else 'prospective'
    for row in rows:
        w=row['window'];directory=root/phase/w['window_id']
        if (directory/'complete.json').exists():continue
        c=collector(root,w,bundle,freeze,phase);f=c.forks[0];g=f['greedy'];a=row['alternative']
        if g!=row['greedy'] or f['probabilities'][str(a)]!=row['q50']:raise ValueError('Eligibility replay changed')
        residual=sorted(set(map(int,f['probabilities']))-{g,a})
        save_json(c.directory/'design.json',dict(window=w,b=0,greedy=g,alternative=a,q50=row['q50'],residual=residual,partition=[g,a,None]))
        for block in (0,1):
            for token in (g,a):c.draw(f'token{token}_block{block}',[],[token],50,'conditional',0,token,block)
            c.draw(f'null_block{block}',[],[g],50,'null',0,g,block)
            c.draw(f'residual_block{block}',[],residual,50,'residual',0,block=block)
            c.draw(f'natural_block{block}',[],[],200,'natural',0,block=block)
        paths=c.finish(dict(window=w,design='G,A,N,residual2xN50; natural2xN200',eligibility_sha256=sha(root/'eligibility.json')))
        print('COMPLETE',phase,w['dataset_id'],w['series_id'],paths,flush=True)


def targeted(root,bundle,freeze):
    for row in load(root/'targeted/cohort.json')['windows']:
        w=row['window'];b=row['b'];directory=root/'targeted/replication'/w['window_id']
        if (directory/'complete.json').exists():continue
        c=collector(root,w,bundle,freeze,'replication');f=c.forks[b];g=f['greedy'];q=set(map(int,f['probabilities']))
        tokens=sorted(set([g,row['token']]+[g+d for d in (-2,-1,1,2) if g+d in q]))
        if row['token'] not in q:raise ValueError('Named historical token outside current q50')
        logits=c.engine.prefix_state(c.greedy[:b].tolist()).logits
        p=torch.softmax(_mask_to_chronos_value_tokens(logits,c.engine.config),-1)[0].numpy()
        tv=decode_token_samples_to_values(c.tokenizer,torch.tensor(tokens)[:,None],c.scale).numpy()[:,0]
        save_json(c.directory/'design.json',dict(window=w,b=b,greedy=g,named_token=row['token'],tokens=tokens,
            token_values=dict(zip(map(str,tokens),map(float,tv))),q50={str(t):f['probabilities'][str(t)] for t in tokens},p_sel={str(t):float(p[t]) for t in tokens}))
        prefix=c.greedy[:b].tolist()
        for block in (0,1):
            for token in tokens:c.draw(f'token{token}_block{block}',prefix,[token],100,'conditional',b,token,block)
            c.draw(f'null_block{block}',prefix,[g],100,'null',b,g,block)
        paths=c.finish(dict(window=w,design='fixed historical neighbors and named token;2xN100'))
        print('COMPLETE replication',w['dataset_id'],w['series_id'],paths,flush=True)


def precision(root,bundle,freeze):
    gate=load(root/'precision_gate.json')
    if not gate['run']:raise ValueError('Weighted information gate failed')
    for row in gate['contexts']:
        w=row['window'];phase='precision';directory=root/phase/w['window_id']
        if (directory/'complete.json').exists():continue
        c=collector(root,w,bundle,freeze,phase);f=c.forks[0];g=f['greedy'];a=row['alternative'];residual=sorted(set(map(int,f['probabilities']))-{g,a})
        save_json(c.directory/'design.json',dict(window=w,b=0,greedy=g,alternative=a,partition=[g,a,None],residual=residual,repetitions=8,anchor='context_last_centered_zero_vector',q50={str(g):f['probabilities'][str(g)],str(a):f['probabilities'][str(a)],'residual':sum(f['probabilities'][str(t)] for t in residual)}))
        for rep in range(8):
            # Alternating method order is fixed before outcomes to reduce drift.
            for method in (('FPA','MC') if rep%2==0 else ('MC','FPA')):
                for block in (0,1):
                    if method=='MC':c.draw(f'rep{rep}_MC_block{block}',[],[],96,'precision_mc',0,block=block)
                    else:
                        for label,support,token in [('G',[g],g),('A',[a],a),('R',residual,None)]:
                            c.draw(f'rep{rep}_FPA_{label}_block{block}',[],support,32,'precision_fpa',0,token,block)
            print('PRECISION',w['dataset_id'],w['series_id'],'rep',rep,'complete',flush=True)
        c.finish(dict(window=w,design='8 independent repetitions;FPA192 and MC192 each;2 independent blocks'))


def main(args):
    root=Path(args.root).resolve();freeze=verify(root);plan=load(root/'sprint_plan.json')
    if args.mode in ('expansion','precision'):
        marker=root/('common_gate.json' if args.mode=='expansion' else 'precision_gate.json')
        if not marker.exists():raise ValueError('Independent offline review gate required')
    torch.set_num_threads(plan['model']['cpu_threads']);torch.set_num_interop_threads(1)
    started=time.perf_counter()
    bundle=load_chronos_t5_raw(plan['model']['id'],device='cpu',dtype='float32',revision=plan['model']['revision'],local_files_only=True,attn_implementation='eager')
    bundle[0].eval();print('PINNED MODEL loaded seconds',time.perf_counter()-started,flush=True)
    with torch.inference_mode():
        if args.mode=='query':query(root,bundle)
        elif args.mode in ('common','expansion'):common(root,bundle,freeze,args.mode=='expansion')
        elif args.mode=='targeted':targeted(root,bundle,freeze)
        else:precision(root,bundle,freeze)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--mode',choices=['query','common','expansion','targeted','precision'],required=True)
    main(p.parse_args())
