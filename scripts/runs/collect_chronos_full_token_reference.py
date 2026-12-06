"""Bounded adaptive full-q50 reference at the five already-fixed contexts."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import torch
from collect_chronos_contribution import verify,load,sha
from chronos_io import load_chronos_t5_raw
from chronos_incremental_collection import WindowCollector
from results_io import save_json


def main(args):
    root=Path(args.root).resolve();original=verify(root);freeze=load(root/'full_token_freeze.json')
    for name,value in freeze['sources'].items():
        if sha(ROOT/name)!=value or sha(root/'source_full_token'/name)!=value:raise ValueError('Full-token source changed')
    for name,value in freeze['inputs'].items():
        if sha(root/name)!=value:raise ValueError('Full-token plan changed')
    if freeze['base_source_id']!=original['source_id']:raise ValueError('Collection provenance changed')
    plan=load(root/'sprint_plan.json');torch.set_num_threads(4);torch.set_num_interop_threads(1)
    bundle=load_chronos_t5_raw(plan['model']['id'],device='cpu',dtype='float32',revision=plan['model']['revision'],local_files_only=True,attn_implementation='eager');bundle[0].eval()
    config=dict(model_revision=plan['model']['revision'],root_seed=2026120401,batch_size=32)
    with torch.inference_mode():
        for row in load(root/'precision_gate.json')['contexts']:
            w=row['window'];directory=root/'full_token_reference'/w['window_id']
            if (directory/'complete.json').exists():continue
            c=WindowCollector(root,w,bundle,config,'full_token_reference',freeze['source_id']);f=c.forks[0];support=sorted(map(int,f['probabilities']))
            if f['greedy']!=row['greedy'] or f['probabilities'][str(row['alternative'])]!=row['q50']:raise ValueError('Fixed-context descriptor replay failed')
            save_json(c.directory/'design.json',dict(window=w,b=0,greedy=f['greedy'],alternative=row['alternative'],tokens=support,q50=f['probabilities'],blocks=2,N_per_block_token=32,
                estimand='full first-token positive q50 support; coarse G/A/residual reconstructed with exact mixture weights',addendum_sha256=sha(root/'full_token_reference_addendum.json'),activations_saved=False,logits_saved=False,p_sel_source='queries/'+w['window_id']+'/query.npz'))
            for block in (0,1):
                for index,token in enumerate(support):
                    c.draw(f'token{token}_block{block}',[],[token],32,'conditional',0,token,block)
                    if (index+1)%10==0:print('FULL TOKEN',w['dataset_id'],w['series_id'],'block',block,index+1,len(support),flush=True)
            paths=c.finish(dict(window=w,design='Every positive-q50 b0 singleton2xN32',adaptive_addendum_sha256=sha(root/'full_token_reference_addendum.json')))
            print('COMPLETE FULL TOKEN',w['dataset_id'],w['series_id'],paths,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
