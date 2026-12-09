"""Offline same-path Traffic audit in the pinned author environment; zero inference."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap
from chronos_sga_reproduction import read_json,write_json,sha,pending_directory,seal,finalized
from chronos_discovery import sga_author_code


def audit(root, historical, limit_seconds=300):
    import numpy as np
    from omegaconf import OmegaConf
    start=time.monotonic()
    preparation=read_json(root/'preparation_complete.json')
    sys.path.insert(0,preparation['author_path'])
    from src.stat_calculators.generate_utils import build_token_entropy
    from src.stat_calculators.graph_construct import GraphConstructor
    from src.estimators.sga import SGA
    from src.utils.ts_eval import calculate_series_error
    from src.ue_metrics.aurc import NEAURC
    from chronos_sga_audit import audit_metrics

    destination=root/'offline_traffic_audit'
    identity=dict(preparation_sha256=sha(root/'preparation_complete.json'), historical_manifest=sha(historical/'manifest.json'))
    if finalized(destination,identity):
        return read_json(destination/'result.json')
    pending=pending_directory(destination)
    windows=read_json(root/'datasets/traffic/windows.json')
    lookup={str(row['id']):row['index'] for row in windows}
    with np.load(root/'datasets/traffic/inputs.npz') as z:
        contexts=z['contexts'].copy()
        seasonal=z['seasonal_errors'].copy()
    with np.load(root/'datasets/traffic/sealed_targets.npz') as z:
        targets=z['targets'].copy()
    items,points,comparisons,old_scores=[],[],[],[]
    manifest=read_json(historical/'manifest.json')
    for path in sorted((historical/'full').iterdir()):
        if time.monotonic()-start>limit_seconds:
            raise TimeoutError('Offline audit limit; partial results preserved')
        if not path.is_dir():
            continue
        marker=read_json(path/'complete.json')
        if marker['status']!='finalized' or marker['manifest_sha256']!=sha(historical/'manifest.json'):
            raise ValueError('Historical checkpoint not finalized under expected manifest')
        for name,digest in marker['files'].items():
            if sha(path/name)!=digest:
                raise ValueError('Historical checkpoint changed')
        old=read_json(path/'result.json');sid=old['series_id'];index=lookup[sid]
        with np.load(path/'multiple.npz') as z:
            values=z['values'].copy();ent=z['top20_entropy'].copy();probs=z['top20_probabilities'].copy()
            context=z['context'].copy()
        with np.load(path/old['forecast_source']) as z:
            point=z['forecast_median20'].copy()
        np.testing.assert_array_equal(contexts[index],context)
        responses=[dict(**{'predicted series':a.tolist()},prob_info=build_token_entropy(p.tolist())) for a,p in zip(values,probs)]
        native_entropy=-np.asarray([r['prob_info']['neg entropy'] for r in responses])
        np.testing.assert_allclose(native_entropy,ent,rtol=0,atol=1e-12)
        local=sga_author_code(values,ent,old['seasonal_scale'])['sga_author_code']
        items.append(dict(id=sid,responses=responses,seasonal_error=old['seasonal_scale']))
        points.append(dict(id=sid,context=context.tolist(),y_true=targets[index].tolist(),y_pred=point.tolist(),freq='h'))
        old_scores.append(old['sga']['score'])
        comparisons.append(dict(id=sid,local_score=local,saved_score=old['sga']['score'],
            entropy_max_error=float(np.max(abs(native_entropy-ent))),
            current_vs_old_seasonal_difference=float(seasonal[index]-old['seasonal_scale'])))
    graph_cfg=OmegaConf.load(Path(preparation['author_path'])/'config/graph_cfg/default.yaml')
    (pending/'same-time_dtw').mkdir()
    graphs=GraphConstructor()(items,str(pending),graph_cfg)
    native_scores=SGA()(graphs)
    errors=calculate_series_error(points,'mase')
    ids=[row['id'] for row in items if row['id'] in errors]
    u=[native_scores[k] for k in ids];loss=[errors[k] for k in ids]
    native_metric=NEAURC()(u,loss)
    independent_metric=audit_metrics(np.asarray(u),np.asarray(loss))
    for row in comparisons:
        row['native_score']=float(native_scores[row['id']])
        row['native_saved_error']=abs(row['native_score']-row['saved_score'])
        row['native_local_error']=abs(row['native_score']-row['local_score'])
    result=dict(status='complete',inference_calls=0,sources=len(ids),NEAURC=float(native_metric),
        independent_metrics=independent_metric,
        max_native_saved_error=max(x['native_saved_error'] for x in comparisons),
        max_native_local_error=max(x['native_local_error'] for x in comparisons),
        max_entropy_error=max(x['entropy_max_error'] for x in comparisons),
        max_context_seasonality_difference=max(abs(x['current_vs_old_seasonal_difference']) for x in comparisons),
        historical_generation=dict(dtype=manifest['dtype'],batch_size=1,seed=manifest['seed']),
        native_generation_not_executed=True,elapsed_seconds=time.monotonic()-start,
        conclusion='Saved paths audit only. Graph/entropy/metric parity does not establish native batch64 generation or published-table parity.')
    write_json(pending/'per_source.json',comparisons)
    write_json(pending/'result.json',result)
    seal(pending,destination,identity)
    return result


def scale_and_loss_audit(root,historical):
    """Change only the recomputed context scale/loss evaluation on the saved paths."""
    import numpy as np
    import pandas as pd
    from omegaconf import OmegaConf
    start=time.monotonic()
    prep=read_json(root/'preparation_complete.json')
    sys.path.insert(0,prep['author_path'])
    from src.stat_calculators.graph_construct import GraphConstructor
    from src.estimators.sga import SGA
    from src.utils.ts_eval import calculate_series_error
    from src.ue_metrics.aurc import NEAURC
    destination=root/'offline_traffic_scale_loss_audit'
    identity=dict(saved_path_audit=sha(root/'offline_traffic_audit/complete.json'),
                  prepared_traffic=sha(root/'datasets/traffic/complete.json'))
    if finalized(destination,identity):return read_json(destination/'result.json')
    pending=pending_directory(destination)
    windows=read_json(root/'datasets/traffic/windows.json');lookup={str(x['id']):x['index'] for x in windows}
    with np.load(root/'datasets/traffic/inputs.npz') as z:contexts=z['contexts'].copy();scales=z['seasonal_errors'].copy()
    with np.load(root/'datasets/traffic/sealed_targets.npz') as z:targets=z['targets'].copy()
    table_path=historical.parent/'native_bridge_evaluation/per_source_native_bridge.csv'
    reference=pd.read_csv(table_path).set_index('series_id')
    points=[];graph_inputs=[]
    for path in sorted((historical/'full').iterdir()):
        if not path.is_dir():continue
        for filename,digest in read_json(path/'complete.json')['files'].items():
            if sha(path/filename)!=digest:raise ValueError('Historical raw changed')
        old=read_json(path/'result.json');sid=old['series_id'];i=lookup[sid]
        with np.load(path/'multiple.npz') as z:values=z['values'].copy();entropy=z['top20_entropy'].copy()
        with np.load(path/old['forecast_source']) as z:point=z['forecast_median20'].copy()
        responses=[{'predicted series':a.tolist(),'prob_info':{'neg entropy':(-e).tolist()}} for a,e in zip(values,entropy)]
        graph_inputs.append(dict(id=sid,responses=responses,seasonal_error=float(scales[i])))
        points.append(dict(id=sid,context=contexts[i].tolist(),y_true=targets[i].tolist(),y_pred=point.tolist(),freq='h'))
    (pending/'same-time_dtw').mkdir()
    graph_cfg=OmegaConf.load(Path(prep['author_path'])/'config/graph_cfg/default.yaml')
    graphs=GraphConstructor()(graph_inputs,str(pending),graph_cfg)
    scores=SGA()(graphs);losses=calculate_series_error(points,'mase')
    comparisons=[dict(id=k,score_change=float(scores[k]-reference.loc[k,'score']),
                      mase_change=float(losses[k]-reference.loc[k,'MASE_median20'])) for k in losses]
    ne=NEAURC()([scores[k] for k in losses],list(losses.values()))
    result=dict(status='complete',inference_calls=0,sources=len(losses),NEAURC=float(ne),
        max_score_change=max(abs(x['score_change']) for x in comparisons),
        max_mase_change=max(abs(x['mase_change']) for x in comparisons),
        changed_graph_node_counts=sum(len(g['G']['nodes'])!=int(reference.loc[g['id'],'graph_nodes']) for g in graphs),
        reference_table_sha256=sha(table_path),elapsed_seconds=time.monotonic()-start,
        interpretation='Original pinned GluonTS MASE and context seasonal scale on identical saved forecasts; no new generation.')
    write_json(pending/'per_source.json',comparisons);write_json(pending/'result.json',result)
    seal(pending,destination,identity)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--historical',type=Path,required=True)
    p.add_argument('--limit-seconds',type=float,default=300)
    p.add_argument('--scale-loss',action='store_true')
    args=p.parse_args()
    result=scale_and_loss_audit(args.root.resolve(),args.historical.resolve()) if args.scale_loss else audit(args.root.resolve(),args.historical.resolve(),args.limit_seconds)
    print(json.dumps(result,indent=2))
