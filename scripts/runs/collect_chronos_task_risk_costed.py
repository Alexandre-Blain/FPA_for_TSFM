"""Measure whole prospective window acquisition through atomic finalization."""
from __future__ import annotations
from datetime import datetime,timezone
from pathlib import Path
import argparse,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import collect_chronos_task_risk as worker
from results_io import save_json

original=worker.collect_window


def measured(run,w,bundle,mode,design,startup_share):
    receipt=run/'window_timing'/mode/(w['window_id']+'.json');receipt.parent.mkdir(parents=True,exist_ok=True)
    directory=run/'test_acquisition/test'/w['window_id'] if mode=='test' else run/'development'/w['window_id']
    already=(directory/'complete.json').exists();start=time.perf_counter();utc=datetime.now(timezone.utc).isoformat()
    try:result=original(run,w,bundle,mode,design,startup_share)
    except Exception as exc:
        if not receipt.exists():save_json(receipt,dict(status='failed',start_utc=utc,end_utc=datetime.now(timezone.utc).isoformat(),wall_seconds=time.perf_counter()-start,error=repr(exc)))
        raise
    seconds=time.perf_counter()-start
    if not receipt.exists():
        save_json(receipt,dict(status='complete' if not already else 'completed_before_timing_replay',start_utc=utc,end_utc=datetime.now(timezone.utc).isoformat(),
            wall_seconds=seconds if not already else None,retrieval_seconds=seconds if already else None,
            window_id=w['window_id'],dataset_id=w['dataset_id'],paths_new=result['paths_new'],
            scope='Whole window including setup, both acquisition arms, genuine entropy replay/graphs, feature extraction, checksums and atomic window finalization. Excludes this outer timer-receipt write; supervisor measures entire process. Not a standalone-method timer.'))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--mode',choices=['development','test'],required=True);a=p.parse_args()
    worker.collect_window=measured;worker.main(a)
