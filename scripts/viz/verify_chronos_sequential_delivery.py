"""Read-only deep verification of the finalized offline campaign."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from scientific_batch_store import ScientificBatchStore,sha256
from run_chronos_sequential_validation import sample_batch
from chronos_sequential_validation import finite_laws
from chronos_task_risk import predict_risk


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def main(root,history):
    root=root.resolve();store=ScientificBatchStore(root);protocol=load(root/'protocol.json')
    if not (root/'B_complete.json').exists():raise ValueError('B not finalized')
    for path,h in protocol['sources'].items():
        if sha256(ROOT/path)!=h:raise ValueError('Frozen current source changed')
    for stage in ['C','D']:
        marker=load(root/(stage+'_complete.json'))
        for path,h in marker['files'].items():
            if sha256(root/path)!=h:raise ValueError('Finalized export changed: '+path)
    counts=0;batch_count=0;replays=0;laws={l.name:l for l in finite_laws()}
    for cell in protocol['cells']:
        indices=[]
        for first in range(0,protocol['config']['repeats'],protocol['config']['batch_repeats']):
            part=store.read(f"{cell['id']}_{first:05}")
            if part is None:raise ValueError('Missing batch')
            if part['first']!=first or len(part['means'])!=part['count']:raise ValueError('Invalid replicate count')
            indices.extend(range(first,first+part['count']));batch_count+=1
        if indices!=list(range(protocol['config']['repeats'])):raise ValueError('Replicate lost or duplicated')
        counts+=len(indices)
        if cell['id'] in ['cell0000','cell0107','cell0108','cell0200','cell0400','cell0444','cell0480','cell0584']:
            actual=sample_batch(cell,1,0,protocol['config'],laws)
            saved=store.read(cell['id']+'_00000')
            for key in ['means','unit_variances','coverage','negative']:
                if actual[key][0] is None:assert saved[key][0] is None
                else:np.testing.assert_allclose(actual[key][0],saved[key][0],rtol=0,atol=0)
            replays+=1
    b=load(root/'B_complete.json')
    if counts!=b['replicates'] or sha256(root/'B_summary.csv')!=b['summary_sha256']:
        raise ValueError('B finalized summary changed')
    provenance=load(history/'historical_forecast_provenance.json');historical=0
    for w in provenance['windows']:
        if sha256(history/'historical_forecasts'/(w['window_id']+'.npz'))!=w['copied_npz_sha256']:
            raise ValueError('Historical forecast capture changed')
        if sha256(ROOT/w['old_marker'])!=w['marker_sha256']:
            raise ValueError('Original historical marker changed')
        historical+=1
    c=load(root/'C_protocol.json');archived=0
    for path,h in c['code'].items():
        current=ROOT/path
        if sha256(current)==h:continue
        saved=root/'source_versions/v1'/path
        if not saved.exists() or sha256(saved)!=h:raise ValueError('C source provenance unavailable')
        archived+=1
    frame=pd.read_csv(root/'C_development_features_predictions.csv');errors=[]
    for name,item in load(root/'C_models.json').items():
        for m in item['models']:
            keep=frame.outer_fold.eq(m['fold']);pred=predict_risk(m['model'],frame.loc[keep,item['features']])[0]
            error=float(np.max(abs(pred-frame.loc[keep,'risk_'+name].to_numpy())))
            if error>1e-10:raise ValueError('C prediction replay failed')
            errors.append(error)
    result=dict(status='complete',cells=len(protocol['cells']),batches=batch_count,replicates=counts,
                deterministic_replicate_replays=replays,historical_forecast_captures=historical,
                archived_C_source_versions_verified=archived,C_model_replays=len(errors),
                C_max_abs_prediction_error=max(errors),new_pretrained_inference=0,
                finalized_source_and_export_hashes_verified=True)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--history',type=Path,default=ROOT/'result/sga_risk_night_20261207T182651Z')
    a=p.parse_args();main(a.root,a.history)
