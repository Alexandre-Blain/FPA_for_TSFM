"""Post hoc structural diagnostic, fixed original pools, no threshold search."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from scientific_batch_store import ScientificBatchStore,atomic_json,sha256
from chronos_graph_walk_audit import fixed_pool_walk_audit


def main(root,pair):
    store=ScientificBatchStore(root);rows=[]
    if (root/'D_walk_complete.json').exists():raise FileExistsError('Walk controls already finalized; use a new root')
    protocol=dict(scope='post hoc structural diagnostic on original D panel, no new sampling or threshold choice',
                  target='fraction of the exact GC weighted walk sum absent from observed contiguous subwalks',
                  source_sha256={str(p.relative_to(ROOT)):sha256(p) for p in [Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_graph_walk_audit.py']})
    atomic_json(root/'D_walk_protocol.json',protocol)
    for dataset,job in [('traffic','traffic_seed455556'),('fred_md','fred_md_seed455555')]:
        selected=json.loads((root/f'D_protocol_{dataset}.json').read_text())['panel']
        native=pair/job/'work/output/main'/dataset/'amazon/chronos-t5-mini'
        responses={r['id']:r for r in (json.loads(l) for l in (native/'responses_data.jsonl').open()) if r['id'] in selected}
        meta={r['id']:r for r in (json.loads(l) for l in (native/'series_metadata.jsonl').open()) if r['id'] in selected}
        original=json.loads((native/'u_dict_sga_SGA.json').read_text())
        for sid in selected:
            key='D_walk_'+dataset+'_'+sid;result=store.read(key)
            if result is None:
                pool=responses[sid]['responses'];paths=np.array([p['predicted series'] for p in pool]);entropy=-np.array([p['prob_info']['neg entropy'] for p in pool])
                result=fixed_pool_walk_audit(paths,entropy,float(meta[sid]['seasonal_error']))
                if abs(result['graph_score']-original[sid])>1e-9:raise ValueError('Native graph score mismatch')
                store.publish(key,result)
            rows.append(dict(dataset=dataset,id=sid,**result))
    pd.DataFrame(rows).to_csv(root/'D_weighted_recombinations.csv',index=False,lineterminator='\n')
    atomic_json(root/'D_walk_complete.json',dict(status='complete',sources=len(rows),protocol=protocol))
    print('WEIGHTED_WALK_AUDIT_COMPLETE',len(rows))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--pair',type=Path,default=ROOT/'result/sga_native_pair_20261209T111028Z');a=p.parse_args();main(a.root,a.pair)
