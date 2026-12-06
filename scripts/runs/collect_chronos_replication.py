"""Local-only, supervised collection for the December6 prospective replication."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'code/chronos_fpa'), str(ROOT/'scripts/runs')]
import bootstrap  # noqa: E402,F401
import numpy as np
import torch
from chronos_io import load_chronos_t5_raw
from chronos_exploratory import CachedDecoder, fork_cache, policy_probabilities
from chronos_decoding import decode_token_samples_to_values, _mask_to_chronos_value_tokens
from chronos_incremental import checked_probabilities
from chronos_replication import (natural_estimators, forced_estimate,
                                 allocation_weights, integer_allocation)
from ensemble_store import EnsembleStore, task_id, read_snapshot
from results_io import save_json
from run_chronos_local_pilot import compare_policy


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@torch.no_grad()
def sample_forced_vector(engine, forced_tokens, generator, batch_size=32):
    """Different forced first tokens may share a batch; all later history is kept."""
    first = torch.as_tensor(forced_tokens, dtype=torch.long, device=engine.device)
    if first.ndim != 1 or not len(first):
        raise ValueError('Nonempty vector of forced tokens required')
    state = engine.prefix_state(())
    q = policy_probabilities(state.logits, engine.config)
    if not bool((q[0, first] > 0).all()):
        raise ValueError('Forced token outside the actual q50 support')
    batches = []
    for begin in range(0, len(first), batch_size):
        token = first[begin:begin+batch_size, None]; n = len(token)
        paths = token.clone(); cache = fork_cache(state.cache, n)
        out = engine.model(encoder_outputs=engine._encoder_batch(n),
            attention_mask=engine.attention_mask.expand(n, -1),
            decoder_input_ids=token, past_key_values=cache, use_cache=True, return_dict=True)
        engine.decoder_calls += 1
        cache, logits = out.past_key_values, out.logits[:, -1]
        for step in range(1, 32):
            token = torch.multinomial(policy_probabilities(logits, engine.config),
                                      1, generator=generator)
            paths = torch.cat((paths, token), dim=1)
            if step < 31:
                out = engine.model(encoder_outputs=engine._encoder_batch(n),
                    attention_mask=engine.attention_mask.expand(n, -1),
                    decoder_input_ids=token, past_key_values=cache,
                    use_cache=True, return_dict=True)
                engine.decoder_calls += 1
                cache, logits = out.past_key_values, out.logits[:, -1]
        batches.append(paths.cpu())
    return torch.cat(batches)


class Collector:
    def __init__(self, run, window, bundle, phase, freeze_id):
        self.run, self.window, self.phase = Path(run), window, phase
        self.directory = self.run/phase/window['window_id']
        self.directory.mkdir(parents=True, exist_ok=True)
        self.model, self.tokenizer, self.mc = bundle
        with np.load(run/'contexts.npz') as f:
            self.context = f[window['window_id']].copy()
        if hashlib.sha256(self.context.tobytes()).hexdigest() != window['context_sha256']:
            raise ValueError('Changed context')
        self.scope = dict(dataset_id=window['dataset_id'], series_id=window['series_id'],
            window_id=window['window_id'], context_sha256=window['context_sha256'],
            source_freeze_id=freeze_id, phase=phase,
            model_revision='bd6a4fde8403b8469acd0abd52852b29dbe61c7b',
            policy='q50_valid_mask_T1_topk50_ties_topp1')
        self.store = EnsembleStore(self.directory/'ensembles', scope=self.scope)
        self.engine = None
        self.reset_engine()
        self.tokens = np.array(sorted(self.q), int)
        self.probabilities = np.array([self.q[t] for t in self.tokens])
        self.lookup = {t: i for i, t in enumerate(self.tokens)}
        self.iqr = float(window['context_iqr'])

    def reset_engine(self):
        start = time.perf_counter()
        ids, mask, self.scale = self.tokenizer.context_input_transform(torch.from_numpy(self.context)[None])
        self.engine = CachedDecoder(self.model, self.mc, ids, mask)
        logits = self.engine.prefix_state(()).logits
        raw = policy_probabilities(logits, self.mc)[0].double().numpy()
        self.q = checked_probabilities({int(t): raw[t] for t in np.flatnonzero(raw > 0)})
        self.greedy = int(_mask_to_chronos_value_tokens(logits, self.mc).argmax(-1))
        self.setup_seconds = time.perf_counter()-start
        if not (self.directory/'query.json').exists():
            np.savez_compressed(self.directory/'query.npz', logits=logits.cpu().numpy(),
                p_sel=torch.softmax(_mask_to_chronos_value_tokens(logits, self.mc), -1).cpu().numpy(),
                q50_raw=raw, context=self.context, tokenizer_scale=self.scale.numpy())
            save_json(self.directory/'query.json', dict(status='complete', scope=self.scope,
                q50={str(k): v for k, v in self.q.items()}, greedy=self.greedy,
                raw_float32_mass=float(raw.sum()), p_sel_distinct=True,
                query_sha256=sha(self.directory/'query.npz'), setup_seconds=self.setup_seconds,
                hidden_states_saved=False, first_logits_saved=True))
        else:
            saved = load(self.directory/'query.json')
            if sha(self.directory/'query.npz') != saved['query_sha256'] or saved['q50'] != {str(k): v for k, v in self.q.items()}:
                raise ValueError('Replayed q50 query changed')

    def draw(self, label, count, forced=None, seed=0):
        identity = dict(self.scope, label=label, sample_count=int(count), seed=int(seed),
                        forced_tokens=None if forced is None else list(map(int, forced)))
        previous = self.store.get(identity)
        if previous is not None:
            if not (self.directory/'draw_costs'/f'{task_id(identity)}.json').exists():
                raise RuntimeError('Completed object has interrupted cost publication; preserve it for review, do not redraw')
            return previous
        generator = torch.Generator(device='cpu').manual_seed(seed)
        start = time.perf_counter()
        if forced is None:
            paths = self.engine.sample([], 32, count, generator, batch_size=32)
        else:
            paths = sample_forced_vector(self.engine, forced, generator, 32)
        values = decode_token_samples_to_values(self.tokenizer, paths, self.scale).numpy()
        elapsed = time.perf_counter()-start
        arrays = dict(tokens=paths.numpy().astype(np.int64), values=values,
                      context=self.context, tokenizer_scale=self.scale.numpy())
        if forced is not None:
            np.testing.assert_array_equal(arrays['tokens'][:, 0], forced)
        np.testing.assert_array_equal(decode_token_samples_to_values(self.tokenizer, paths,
                                      self.scale).numpy(), values)
        metadata = dict(generation_seconds=elapsed, rng=dict(seed=seed,
            effective32=seed & 0xffffffff, stream_id=task_id(identity)),
            batch_size=32, policy=self.scope['policy'],
            first_token_law='natural q50' if forced is None else 'fixed singleton allocation; subsequent q50',
            complete_prefix_conditioning=True)
        self.store.put(identity, arrays, metadata)
        cost_path=self.directory/'draw_costs'/f'{task_id(identity)}.json'
        cost_path.parent.mkdir(exist_ok=True)
        save_json(cost_path, dict(task_id=task_id(identity),
            collection_seconds=time.perf_counter()-start, generation_seconds=elapsed,
            includes='generation, dequantization, validation and atomic raw publication'))
        return self.store.get(identity)

    def normalized(self, arrays):
        return (arrays['values'][:, 1:23].astype(float)-float(self.context[-1]))/self.iqr

    def labels(self, arrays):
        return np.array([self.lookup[t] for t in arrays['tokens'][:, 0]])

    def parity(self, arrays):
        paths = torch.from_numpy(arrays['tokens'][[0, len(arrays['tokens'])-1]])
        logits, _ = self.engine.replay(paths)
        rows = []
        for row in range(len(paths)):
            for t in (0, 1, 9, 31):
                rows.append(compare_policy(self.engine.prefix_state(paths[row, :t].tolist()).logits,
                    logits[row:row+1, t], self.mc, f'replication_row{row}_t{t}'))
        return rows

    def finish(self, extra):
        snapshot = read_snapshot(self.store.directory, expected_scope=self.scope)
        metadata_hashes={p.relative_to(self.directory).as_posix():sha(p)
            for p in self.directory.rglob('*') if p.is_file()
            and not p.is_relative_to(self.store.directory) and p.name!='complete.json'}
        save_json(self.directory/'complete.json', dict(status='complete', scope=self.scope,
            snapshot_id=snapshot['snapshot_id'], object_ids=snapshot['object_ids'],
            manifest_sha256=snapshot['manifest_sha256'],
            paths=sum(len(a['tokens']) for _, a in snapshot['records']),
            ensembles=len(snapshot['records']),metadata_sha256=metadata_hashes, **extra))


def seed_for(window_rank, rep, method, block, development=False):
    # Explicit, disjoint low32 values; whole seed space and historical aliases
    # are checked before prospective collection. Development uses a separate band.
    return 2026120601 + (10000000 if development else 0) + window_rank*10000 + rep*100 + method*10 + block


def benchmark_method(c, rep, method, design, rank, development=False):
    if 'target_seconds' in design:
        return benchmark_timed(c,rep,method,design,rank,development)
    path = c.directory/f'rep{rep}_{method}.json'
    if path.exists():
        return load(path)
    c.reset_engine(); setup = c.setup_seconds; records = []; pilot = None
    q = c.probabilities; k = len(q); begin = time.perf_counter(); allocation_seconds = 0.
    method_index = ['natural', 'uniform', 'adaptive'].index(method)
    if method == 'natural':
        p = c.draw(f'rep{rep}_natural_pilot', design['natural_pilot'],
                   seed=seed_for(rank, rep, method_index, 2, development))
        records.append(p); pilot = c.normalized(p[1]); n = int(design['natural_per_block'])
        for block in (0, 1):
            records.append(c.draw(f'rep{rep}_{method}_block{block}', n,
                seed=seed_for(rank, rep, method_index, block, development)))
    else:
        if method == 'adaptive':
            per_token = int(design['adaptive_pilot_per_token'])
            forced = np.repeat(c.tokens, per_token)
            p = c.draw(f'rep{rep}_adaptive_pilot', len(forced), forced,
                       seed_for(rank, rep, method_index, 2, development))
            records.append(p); start = time.perf_counter()
            proportions = allocation_weights(c.normalized(p[1]), c.labels(p[1]), q)
            n = integer_allocation(int(design['adaptive_per_block']), proportions, 2)
            allocation_seconds = time.perf_counter()-start
        else:
            n = integer_allocation(int(design['uniform_per_block']), np.ones(k)/k, 2)
        forced = np.repeat(c.tokens, n)
        for block in (0, 1):
            records.append(c.draw(f'rep{rep}_{method}_block{block}', len(forced), forced,
                seed_for(rank, rep, method_index, block, development)))
    data0, data1 = records[-2][1], records[-1][1]
    start = time.perf_counter(); left, right = c.normalized(data0), c.normalized(data1)
    labels0, labels1 = c.labels(data0), c.labels(data1)
    if method == 'natural':
        estimates = natural_estimators(left, labels0, right, labels1, q, pilot)
    else:
        estimates = {method: forced_estimate(left, labels0, right, labels1, q)}
    estimator_seconds = time.perf_counter()-start
    generation = sum(m['metadata']['generation_seconds'] for m, _ in records)
    collection = sum(load(c.directory/'draw_costs'/f'{m["task_id"]}.json')['collection_seconds']
                     for m, _ in records)
    result = dict(status='complete', window=c.window, rep=rep, method=method,
        estimates=estimates, setup_seconds=setup, generation_seconds=generation,
        estimator_seconds=estimator_seconds, allocation_seconds=allocation_seconds,
        collection_seconds=collection,
        total_seconds=setup+collection+estimator_seconds+allocation_seconds,
        publication_wall_seconds=time.perf_counter()-begin+setup,
        paths=sum(len(a['tokens']) for _, a in records),
        production_counts0=np.bincount(labels0, minlength=k).tolist(),
        production_counts1=np.bincount(labels1, minlength=k).tolist(),
        pilot_paths=0 if pilot is None and method != 'adaptive' else len(records[0][1]['tokens']),
        object_ids=[m['task_id'] for m, _ in records],
        seed_band='development' if development else 'prospective',
        model_load_accounting='Common warm local model; initialization separately recorded once and amortized equally; fresh encoder/logit query charged each method-repetition.',
        io_accounting='Primary includes model sampling/dequantization, setup, selection/allocation, normalization, distance estimators, validation and atomic raw publication. Common model initialization, scientific audit and report generation recorded separately.')
    save_json(path, result)
    return result


def benchmark_timed(c,rep,method,design,rank,development=False):
    """Spend a common predicted time using an independent, charged local pilot.

    Final counts are fixed before any final draws, conditional on the independent
    pilot. Thus neither observed final values nor final stopping times select N.
    Paired complete32-path batches are the indivisible final budget units.
    """
    path=c.directory/f'rep{rep}_{method}.json'
    if path.exists():return load(path)
    method_index=['natural','uniform','adaptive'].index(method)
    c.reset_engine();setup=c.setup_seconds;q=c.probabilities;k=len(q)
    pilot_label=f'rep{rep}_{method}_pilot'
    if method=='adaptive':
        forced=np.repeat(c.tokens,design['adaptive_pilot_per_token'])
        p=c.draw(pilot_label,len(forced),forced,seed_for(rank,rep,method_index,2,development))
    else:
        p=c.draw(pilot_label,design['natural_pilot'],
                 seed=seed_for(rank,rep,method_index,2,development))
    pilot_cost=load(c.directory/'draw_costs'/f'{p[0]["task_id"]}.json')['collection_seconds']
    count_file=c.directory/f'rep{rep}_{method}_allocation.json'
    if count_file.exists():
        allocation=load(count_file);n=np.array(allocation['counts'],int)
        allocation_seconds=allocation['allocation_seconds']
        setup+=allocation['setup_seconds']
    else:
        start=time.perf_counter()
        if method=='adaptive':
            proportions=allocation_weights(c.normalized(p[1]),c.labels(p[1]),q)
        else:proportions=np.ones(k)/k
        allocation_seconds=time.perf_counter()-start
        unit=p[0]['metadata']['generation_seconds']/len(p[1]['tokens'])
        unit*=design['unit_cost_factors'][method]
        remaining=design['target_seconds']-setup-pilot_cost-allocation_seconds-design['estimator_reserve_seconds']
        per_block=int(np.floor(remaining/(2*unit*32)))*32
        per_block=min(per_block,design['maximum_per_block'])
        minimum=32*int(np.ceil((2*k)/32)) if method!='natural' else 32
        if per_block<minimum:
            raise RuntimeError('Independent pilot predicts common budget cannot cover full support')
        n=integer_allocation(per_block,proportions,2) if method!='natural' else np.array([per_block])
        allocation=dict(status='frozen_before_final_draws',counts=n.tolist(),
            pilot_object_id=p[0]['task_id'],pilot_collection_seconds=pilot_cost,
            predicted_seconds_per_final_path=unit,setup_seconds=setup,
            allocation_seconds=allocation_seconds,target_seconds=design['target_seconds'],
            unused_predicted_seconds=remaining-2*per_block*unit,
            final_counts_depend_only_on='Independent charged pilot, predeclared rule and historical timing factors; never final outcomes or final runtimes')
        save_json(count_file,allocation)
    records=[p]
    for block in (0,1):
        forced=None if method=='natural' else np.repeat(c.tokens,n)
        count=int(n[0]) if method=='natural' else len(forced)
        records.append(c.draw(f'rep{rep}_{method}_block{block}',count,forced,
                              seed_for(rank,rep,method_index,block,development)))
    a,b=records[-2][1],records[-1][1]
    start=time.perf_counter();left,right=c.normalized(a),c.normalized(b)
    labels0,labels1=c.labels(a),c.labels(b)
    estimates=natural_estimators(left,labels0,right,labels1,q,c.normalized(p[1])) if method=='natural' else {
        method:forced_estimate(left,labels0,right,labels1,q)}
    estimator=time.perf_counter()-start
    collection=sum(load(c.directory/'draw_costs'/f'{m["task_id"]}.json')['collection_seconds'] for m,_ in records)
    result=dict(status='complete',window=c.window,rep=rep,method=method,estimates=estimates,
        setup_seconds=setup,collection_seconds=collection,
        generation_seconds=sum(m['metadata']['generation_seconds'] for m,_ in records),
        estimator_seconds=estimator,allocation_seconds=allocation_seconds,
        total_seconds=setup+collection+estimator+allocation_seconds,
        target_seconds=design['target_seconds'],paths=sum(len(v['tokens']) for _,v in records),
        pilot_paths=len(p[1]['tokens']),production_counts0=np.bincount(labels0,minlength=k).tolist(),
        production_counts1=np.bincount(labels1,minlength=k).tolist(),
        object_ids=[m['task_id'] for m,_ in records],allocation=allocation,
        includes='Fresh encoder/logits/q50, independent pilot, allocation, complete-prefix batching, generation, dequantization, validation, atomic raw publication, normalization and distance estimator.',
        startup='Common warm local model; cold initialization separately measured and equally amortized. No outcome-dependent stopping of final draws.',
        comparators='Natural distance-IPW, pilot-centered kernel HT and inclusion-adjusted poststratification reuse the same fresh natural draws and preserve the full target, including absent labels.')
    save_json(path,result);return result


def microbenchmark(run, bundle):
    rows = load(run/'development_contexts.json')['windows']; results = []
    for rank, window in enumerate(rows):
        c = Collector(run, window, bundle, 'development', 'development-v1')
        design = dict(natural_pilot=32, natural_per_block=256,
            adaptive_pilot_per_token=2, uniform_per_block=128, adaptive_per_block=128)
        save_json(c.directory/'micro_design.json', design)
        for rep in range(2):
            for method in (['natural', 'uniform', 'adaptive'] if rep % 2 == 0 else ['adaptive', 'uniform', 'natural']):
                result = benchmark_method(c, rep, method, design, rank, True)
                results.append(result)
                print('MICRO',window['dataset_id'],method,rep,'seconds',result['total_seconds'],
                      'paths',result['paths'],flush=True)
        snapshot = read_snapshot(c.store.directory)
        parity = c.parity(snapshot['records'][0][1])
        c.finish(dict(parity=parity, development_only=True))
    save_json(run/'microbenchmark.json', dict(status='complete', results=results))


def calibrate(run,bundle):
    rows=load(run/'development_contexts.json')['windows'];results=[]
    design=load(run/'calibration_design.json')
    for rank,window in enumerate(rows):
        c=Collector(run,window,bundle,'calibration','calibration-v1')
        for rep in range(2):
            for method in (['natural','uniform','adaptive'] if rep%2==0 else ['adaptive','uniform','natural']):
                result=benchmark_method(c,rep,method,design,rank+100,True)
                results.append(result)
                print('CALIBRATION',window['dataset_id'],method,rep,'seconds',result['total_seconds'],
                      'paths',result['paths'],flush=True)
        c.finish(dict(development_only=True))
    save_json(run/'calibration.json',dict(status='complete',results=results,
        selection='Counts fixed from historical costs only, no comparison of estimator performance'))


def production(run, bundle, mode):
    freeze = load(run/'production_freeze.json')
    for name, digest in freeze['sources'].items():
        if sha(ROOT/name) != digest or sha(run/'source_frozen'/name) != digest:
            raise ValueError('Frozen collection source changed: '+name)
    for name, digest in freeze['inputs'].items():
        if sha(run/name) != digest:
            raise ValueError('Frozen input changed: '+name)
    protocol = load(run/'protocol.json')
    windows = protocol['windows'] if mode == 'reference' else protocol['benchmark_windows']
    for window in windows:
        directory = run/mode/window['window_id']
        if (directory/'complete.json').exists():
            continue
        c = Collector(run, window, bundle, mode, freeze['source_id'])
        rank = window['balanced_rank']; k = len(c.tokens)
        if k > protocol['maximum_support_size']:
            raise ValueError('Support exceeds predeclared technical feasibility bound')
        if mode == 'reference':
            n = protocol['reference_per_block_token']; forced = np.repeat(c.tokens, n)
            for block in (0, 1):
                c.draw(f'reference_block{block}', len(forced), forced,
                       seed_for(rank, 50, 0, block))
                print('REFERENCE',window['dataset_id'],window['series_id'],'block',block,
                      'paths',len(forced),flush=True)
            parity = c.parity(read_snapshot(c.store.directory)['records'][0][1])
            c.finish(dict(window=window, N_per_block_token=n, blocks=2,
                          support_tokens=c.tokens.tolist(), q50=c.probabilities.tolist(), parity=parity))
        else:
            for rep in range(protocol['benchmark_repetitions']):
                order = ['natural','uniform','adaptive']
                shift = (rep+rank) % len(order); order = order[shift:]+order[:shift]
                for method in order:
                    result = benchmark_method(c,rep,method,protocol['benchmark_design'],rank)
                    print('BENCHMARK',window['dataset_id'],window['series_id'],rep,method,
                          'seconds',result['total_seconds'],'paths',result['paths'],flush=True)
            c.finish(dict(window=window, repetitions=protocol['benchmark_repetitions']))


def main(args):
    run = Path(args.root).resolve()
    if (run/'complete.json').exists():
        raise RuntimeError('Closed campaign')
    if args.mode in ('reference','benchmark','collect') and (run/'collection_complete.json').exists():
        raise RuntimeError('Prospective collection is closed; review only')
    cache = load(ROOT/'result/incremental_campaign_20261126T132759Z/model_cache.json')
    for name, row in cache['files'].items():
        if sha(Path(cache['snapshot'])/name) != row['sha256']:
            raise ValueError('Pinned local model checksum mismatch')
    torch.set_num_threads(4); torch.set_num_interop_threads(1)
    start=time.perf_counter()
    bundle=load_chronos_t5_raw('amazon/chronos-t5-mini',device='cpu',dtype='float32',
        revision='bd6a4fde8403b8469acd0abd52852b29dbe61c7b',local_files_only=True,
        attn_implementation='eager')
    bundle[0].eval();load_seconds=time.perf_counter()-start
    ready=datetime.now(timezone.utc)
    startup=run/'runtime_starts';startup.mkdir(exist_ok=True)
    save_json(startup/f'{args.mode}_{ready.strftime("%Y%m%dT%H%M%S%fZ")}.json',
              dict(mode=args.mode,ready_utc=ready.isoformat(),model_load_seconds=load_seconds,
                   convention='Warm shared model; process import/startup before ready is separately charged/amortized equally.'))
    print('PINNED MODEL LOAD',load_seconds,flush=True)
    with torch.inference_mode():
        if args.mode == 'microbenchmark':
            microbenchmark(run,bundle)
        elif args.mode == 'calibrate':
            calibrate(run,bundle)
        elif args.mode == 'collect':
            production(run,bundle,'reference')
            print('ALL REFERENCES COLLECTED; BEGIN FROZEN BENCHMARK',datetime.now(timezone.utc).isoformat(),flush=True)
            production(run,bundle,'benchmark')
        else:
            production(run,bundle,args.mode)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True)
    parser.add_argument('--mode',choices=['microbenchmark','calibrate','reference','benchmark','collect'],required=True)
    main(parser.parse_args())
