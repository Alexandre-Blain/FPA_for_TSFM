"""Freeze all local Traffic sources at last H24 for a bounded code bridge."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,sys,tempfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/data')]
import bootstrap  # noqa:F401,E402
import numpy as np
from prepare_chronos_incremental import row_batches
from results_io import publish_directory


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def main(root):
    dest=root/'native_bridge_inputs'
    if dest.exists():raise FileExistsError('Inputs already frozen')
    old=ROOT/'result/sga_risk_night_20261207T182651Z'
    cohort=load(old/'test_cohort.json');sources=[s for s in cohort['local_sources'] if s['dataset']=='monash_traffic']
    assert len(sources)==1
    for s in sources:assert sha(ROOT/s['path'])==s['sha256']
    contexts=[];targets=[];windows=[];exclusions=[]
    for source,series,values,times in row_batches(sources):
        series=str(series);a=np.array(values.to_numpy(zero_copy_only=False),dtype=np.float32,copy=True);origin=len(a)-24
        if origin<512:
            exclusions.append(dict(series_id=series,reason='fewer_than512_pre_horizon'));continue
        c=a[origin-512:origin];y=a[origin:];d=float(np.mean(abs(c[24:].astype(float)-c[:-24].astype(float))))
        # No rejection based on target difficulty. Missing data are explicit technical exclusions.
        if not np.isfinite(c).all() or not np.isfinite(y).all() or d<=1e-12:
            exclusions.append(dict(series_id=series,reason='nonfinite_or_degenerate_context_or_target'));continue
        contexts.append(c);targets.append(y)
        windows.append(dict(rank=len(windows),series_id=series,source_file=source['path'],source_sha256=source['sha256'],
            source_length=len(a),forecast_origin=origin,context_sha256=hashlib.sha256(c.tobytes()).hexdigest(),
            origin_timestamp=str(times[origin].as_py()),H=24,C=512,lag=24,seasonal_scale=d,
            future_sha256=hashlib.sha256(y.tobytes()).hexdigest()))
    assert len(windows)>=800 and len({w['series_id'] for w in windows})==len(windows)
    out=Path(tempfile.mkdtemp(prefix='.bridge_inputs_pending_',dir=root))
    ids=np.array([w['series_id'] for w in windows])
    with (out/'inputs.npz').open('xb') as f:np.savez_compressed(f,contexts=np.array(contexts),series_ids=ids,seasonal_scale=np.array([w['seasonal_scale'] for w in windows]))
    with (out/'sealed_targets.npz').open('xb') as f:np.savez_compressed(f,targets=np.array(targets),series_ids=ids)
    save(out/'cohort.json',dict(status='frozen_before_new_inference',created_utc=datetime.now(timezone.utc).isoformat(),
        N=len(windows),sources=sources,windows=windows,exclusions=exclusions,order='Original local dataset iteration order, no outcome-based selection.',
        forecast_targets_not_visible_to_collector=True,minimum_context=512,full_paper_data_revision_unverified=True))
    save(out/'complete.json',dict(status='complete',files={p.name:sha(p) for p in out.iterdir() if p.is_file()}))
    publish_directory(out,dest);print('ALL_TRAFFIC_FROZEN',len(windows),len(exclusions),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);main(p.parse_args().root.resolve())
