"""Score the bounded native Traffic bridge only after model collection stops."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,sys,tempfile,time
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from chronos_sga_audit import audit_metrics,source_bootstrap_random_gap
from results_io import publish_directory


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def main(root,collection='native_bridge'):
    start=time.perf_counter();run=root/collection;outroot=root/'native_bridge_evaluation'
    if outroot.exists():raise FileExistsError('Native bridge evaluation finalized')
    # No read of new labels until the supervised model attempt has ended.
    attempts=[load(p) for p in (run/'attempts').glob('model_*.json') if 'stage' in load(p)]
    if not attempts or any(a['status']=='running' for a in attempts):raise ValueError('Collection process not finalized')
    summaries=sorted((run/'attempts').glob('full_*_summary.json'))
    if not summaries:raise ValueError('No finalized collection summary; do not score selectively completed cases')
    collection=load(summaries[-1]);manifest_sha=sha(run/'manifest.json');cohort=load(run/'cohort.json')['windows']
    assert collection['manifest_sha256']==manifest_sha
    out=Path(tempfile.mkdtemp(prefix='.bridge_evaluation_pending_',dir=root))
    # Lock exact predictions/raw manifests before target access, even though
    # this remains a post-result replication diagnostic rather than new test.
    completed=[]
    for w in cohort:
        d=run/'full'/w['series_id']
        if (d/'complete.json').exists():
            m=load(d/'complete.json');assert m['manifest_sha256']==manifest_sha
            for n,h in m['files'].items():assert sha(d/n)==h
            completed.append((w,d,load(d/'result.json')))
    assert len(completed)==collection['windows']
    save(out/'prediction_lock.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),manifest_sha256=manifest_sha,
        collection_summary_sha256=sha(summaries[-1]),source_marker_hashes={w['series_id']:sha(d/'complete.json') for w,d,r in completed},targets_read=False))
    targetfile=root/'native_bridge_inputs/sealed_targets.npz'
    with np.load(targetfile) as data:targets=dict(zip(data['series_ids'].astype(str),data['targets']))
    old=pd.read_csv(ROOT/'result/sga_risk_night_20261207T182651Z/evaluation/benchmark_per_window.csv',float_precision='round_trip')
    previous=old[old.dataset_id.eq('monash_traffic')].set_index('series_id');rows=[];technical=[]
    for w,d,r in completed:
        sid=w['series_id']
        if r['status']!='complete':
            technical.append(dict(series_id=sid,reason=r['status']));continue
        with np.load(d/r['forecast_source']) as a:median=a['forecast_median20'].copy();mean=a['forecast_mean20'].copy()
        y=targets[sid].astype(float);assert hashlib.sha256(targets[sid].tobytes()).hexdigest()==w['future_sha256']
        rows.append(dict(series_id=sid,source_origin=w['forecast_origin'],source_length=w['source_length'],seasonal_scale=w['seasonal_scale'],
            score=r['sga']['score'],graph_nodes=r['sga']['graph_nodes'],graph_edges=r['sga']['graph_edges'],
            MASE_median20=float(np.mean(abs(y-median))/w['seasonal_scale']),MASE_mean20=float(np.mean(abs(y-mean))/w['seasonal_scale']),
            in_previous_16=sid in previous.index,old_MASE=float(previous.loc[sid,'MASE']) if sid in previous.index else np.nan,
            old_SGA=float(previous.loc[sid,'sga']) if sid in previous.index else np.nan,
            once_reused=r['once_reused'],special_tokens=r['multiple']['generated_special_tokens'],
            multiple_eos_admissible_cells=r['multiple']['eos_admissible_cells'],window_seconds=r['wall_seconds'],
            native_tokens_sha256=sha(d/'multiple.npz'),raw_once_source=r['forecast_source']))
    frame=pd.DataFrame(rows);frame.to_csv(out/'per_source_native_bridge.csv',index=False)
    metrics=[];cis=[]
    for group,mask in [('ALL_AVAILABLE',np.ones(len(frame),bool)),('PREVIOUS_16_INTERSECTION',frame.in_previous_16.to_numpy()),('OTHER_SOURCES',~frame.in_previous_16.to_numpy())]:
        f=frame[mask]
        if len(f)<2:continue
        for target in ['MASE_median20','MASE_mean20']:
            for integration in ['trapezoid','discrete']:
                metrics.append(dict(group=group,forecast=target,integration=integration,**audit_metrics(f.score,f[target],integration)))
            b=source_bootstrap_random_gap(f.score,f[target],2026120810+len(cis),4999)
            cis.append(dict(group=group,forecast=target,**b))
    pd.DataFrame(metrics).to_csv(out/'native_bridge_risk_metrics.csv',index=False)
    save(out/'native_bridge_bootstrap.json',cis);pd.DataFrame(cis).to_csv(out/'native_bridge_bootstrap.csv',index=False)
    pd.DataFrame(technical,columns=['series_id','reason']).to_csv(out/'technical_exclusions.csv',index=False)
    save(out/'receipt.json',dict(status='complete',seconds=time.perf_counter()-start,source_targets_sha256=sha(targetfile),
        predictions_lock_sha256=sha(out/'prediction_lock.json'),planned_sources=len(cohort),completed_sources=len(completed),valid_scientific_sources=len(frame),
        previous16_overlap=int(frame.in_previous_16.sum()),collection_status=collection['status'],
        no_fit_or_selection=True,forecast_variants_both_reported=True,
        collection_directory=run.relative_to(root).as_posix(),dtype=load(run/'manifest.json')['dtype'],
        scope='Approximate author-code native H24 replication on existing local Traffic cohort; current libraries/CPU and batch1 seeds differ from author batch64; no exact-paper reproduction claim. Secondary matched16 isolates cohort comparison for this new protocol, not a causal decomposition of original protocol changes.'))
    save(out/'complete.json',dict(status='complete',created_utc=datetime.now(timezone.utc).isoformat(),files={p.name:sha(p) for p in out.iterdir() if p.is_file()}))
    publish_directory(out,outroot);print('NATIVE_TRAFFIC_BRIDGE_SCORED',pd.DataFrame(metrics).to_string(index=False),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--collection',choices=['native_bridge','native_bridge_fp32'],default='native_bridge')
    a=p.parse_args();main(a.root.resolve(),a.collection)
