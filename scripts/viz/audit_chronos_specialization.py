"""Audit finalized group-mixture objects; optional bounded real-checkpoint parity."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import collect_chronos_replication as base
from chronos_grouped_sampling import group_tokens,group_distribution
from chronos_numerical_partitions import partition
from ensemble_store import read_snapshot
from results_io import save_json


def main(args):
    run=Path(args.root).resolve();phase=args.phase
    protocol=base.load(run/('calibration_protocol.json' if phase=='calibration' else 'protocol.json'))
    windows=protocol['windows'] if phase!='benchmark' else protocol['benchmark_windows'];rows=[];seeds=[];objects=[];parity=[];bundle=None
    if args.conditioning:
        import torch
        from chronos_io import load_chronos_t5_raw
        from chronos_decoding import decode_token_samples_to_values
        torch.set_num_threads(4);torch.set_num_interop_threads(1)
        bundle=load_chronos_t5_raw('amazon/chronos-t5-mini',device='cpu',dtype='float32',revision='bd6a4fde8403b8469acd0abd52852b29dbe61c7b',local_files_only=True,attn_implementation='eager');bundle[0].eval()
    for w in windows:
        directory=run/phase/w['window_id']
        if not (directory/'complete.json').exists():continue
        marker=base.load(directory/'complete.json');snapshot=read_snapshot(directory/'ensembles',marker['object_ids'],marker['scope'])
        if snapshot['manifest_sha256']!=marker['manifest_sha256']:raise ValueError('Snapshot seal mismatch')
        if any(base.sha(directory/name)!=digest for name,digest in marker['metadata_sha256'].items()):raise ValueError('Metadata seal mismatch')
        query=base.load(directory/'query.json');tokens=np.array(sorted(map(int,query['q50'])),int);q=np.array([query['q50'][str(t)] for t in tokens]);mapping={m['identity']['label']:(m,a) for m,a in snapshot['records']}
        if bundle is not None:
            from contextlib import nullcontext
            with torch.inference_mode():
                c=base.Collector(run,w,bundle,phase,marker['scope']['source_freeze_id'])
                chosen=[(m,a) for m,a in snapshot['records'] if m['identity']['forced_tokens'] is not None]
                if chosen:parity.extend(c.parity(chosen[0][1]))
                for m,a in snapshot['records']:
                    np.testing.assert_array_equal(decode_token_samples_to_values(c.tokenizer,torch.from_numpy(a['tokens']),c.scale).numpy(),a['values'])
        for m,a in snapshot['records']:
            objects.append(m['task_id']);seeds.append(int(m['metadata']['rng']['seed'])&0xffffffff)
            if a['tokens'].shape!=a['values'].shape or a['tokens'].shape[1]!=32 or not np.isfinite(a['values']).all():raise ValueError('Invalid raw H32 paths')
            if not np.all(np.isin(a['tokens'][:,0],tokens)):raise ValueError('First token outside exact policy support')
            rows.append(dict(window_id=w['window_id'],task_id=m['task_id'],paths=len(a['tokens']),label=m['identity']['label']))
        if phase=='reference':continue
        for result_path in directory.glob('rep*_*.json'):
            if result_path.name.endswith('_allocation.json'):continue
            result=base.load(result_path)
            if result.get('status')!='complete':continue
            name=result['method'];allocation=result['allocation'];labs=allocation['partition_labels']
            if labs is None:continue
            labs=np.array(labs,int);counts=np.array(allocation['counts'],int)
            for block in (0,1):
                expected,groups=group_tokens(tokens,q,labs,counts,np.random.default_rng(allocation['token_rng_seeds'][block]));m,a=mapping[f'rep{result["rep"]}_{name}_block{block}']
                np.testing.assert_array_equal(a['tokens'][:,0],expected)
                np.testing.assert_array_equal(np.bincount(labs[np.searchsorted(tokens,expected)]),counts)
    if len(seeds)!=len(set(seeds)) or len(objects)!=len(set(objects)):raise ValueError('Duplicate stream or raw publication within phase')
    # Historical actual law diagnostic using whole-path mean, not coordinates as replicates.
    diagnostics=[]
    if phase=='calibration':
        for w in windows:
            d=run/phase/w['window_id'];marker=base.load(d/'complete.json');snapshot=read_snapshot(d/'ensembles',marker['object_ids'],marker['scope']);records={m['identity']['label']:a for m,a in snapshot['records']}
            for rep in range(protocol['benchmark_repetitions']):
                natural=np.concatenate([records[f'rep{rep}_natural_block{b}']['values'][:,1:23].mean(1) for b in (0,1)])
                for name in ('numeric_quantile','prob_top','numeric_dp'):
                    result=base.load(d/f'rep{rep}_{name}.json');allocation=result['allocation'];labels=np.array(allocation['partition_labels']);mass=np.array(allocation['group_mass']);qmap=base.load(d/'query.json')['q50'];t=np.array(sorted(map(int,qmap)));estimate=0.;variance=0.
                    for block in (0,1):
                        a=records[f'rep{rep}_{name}_block{block}'];z=a['values'][:,1:23].mean(1);groups=labels[np.searchsorted(t,a['tokens'][:,0])]
                        for g in range(len(mass)):
                            zg=z[groups==g];estimate+=mass[g]*zg.mean()/2;variance+=mass[g]**2*np.var(zg,ddof=1)/len(zg)/4
                    difference=estimate-natural.mean();se=np.sqrt(variance+np.var(natural,ddof=1)/len(natural));diagnostics.append(dict(dataset_id=w['dataset_id'],series_id=w['series_id'],rep=rep,partition=name,mixture_minus_natural_path_mean=float(difference),SE=float(se),z=float(difference/se) if se else None,scope='Historical finite-sample marginal-law diagnostic;algebra and decoder parity establish the sampling contract;not a population equivalence test'))
    save_json(run/f'audit_{phase}{"_conditioning" if args.conditioning else ""}.json',dict(status='pass',utc=datetime.now(timezone.utc).isoformat(),raw_objects=len(objects),saved_paths=sum(r['paths'] for r in rows),distinct_effective32=len(seeds),objects=rows,parity=parity,marginal_law_diagnostics=diagnostics,conditioning_checked=args.conditioning))
    print('AUDIT PASS',phase,len(objects),'objects',sum(r['paths'] for r in rows),'paths',len(parity),'parity comparisons',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--phase',choices=['calibration','reference','benchmark'],required=True);p.add_argument('--conditioning',action='store_true');main(p.parse_args())
