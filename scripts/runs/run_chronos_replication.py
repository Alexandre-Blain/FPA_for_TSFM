"""Measured Windows process-tree supervisor; reuses campaign budget accounting."""
from __future__ import annotations
import argparse
from datetime import datetime
import os
from pathlib import Path
import re
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
from run_chronos_contribution import load,now,total
from results_io import save_json
from windows_job import WindowsJobProcess


def main(args):
    root=Path(args.root).resolve(); plan=load(root/'sprint_plan.json')
    if not root.is_relative_to(ROOT/'result') or not re.fullmatch('[a-zA-Z0-9_-]+',args.stage):
        raise ValueError('Dedicated local result directory and safe stage name required')
    if (root/'complete.json').exists():raise RuntimeError('Completed campaign is closed')
    command=args.command[1:] if args.command[:1]==['--'] else args.command
    if not command:raise ValueError('Explicit Python task required')
    if command[:2]!=['-m','pytest']:
        script=Path(command[0]).resolve()
        if script.suffix!='.py' or not (script.is_relative_to(root) or script.is_relative_to(ROOT/'scripts')):
            raise ValueError('Local research script required')
    import msvcrt
    with (root/f'{args.kind}.lock').open('a+b') as lock:
        if not lock.tell():lock.write(b'0');lock.flush()
        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        deadline=datetime.fromisoformat(plan['hard_deadline_utc'])
        limit=min(args.seconds,(deadline-now()).total_seconds()-30,
                  plan[args.kind+'_seconds_ceiling']-total(root,args.kind)-30)
        if limit<5:raise RuntimeError('Cumulative budget or wall deadline exhausted')
        attempts=root/'attempts';attempts.mkdir(exist_ok=True)
        label=f'{args.kind}_{args.stage}_{now().strftime("%Y%m%dT%H%M%S%fZ")}'
        receipt=attempts/f'{label}.json';log_path=attempts/f'{label}.log'
        argv=[str(ROOT/'.venv/Scripts/python.exe'),'-u',*command]
        record=dict(kind=args.kind,stage=args.stage,start_utc=now().isoformat(),
            allocated_seconds=limit,command=argv,log=log_path.relative_to(root).as_posix(),status='running')
        save_json(receipt,record)
        env=dict(os.environ,HF_HUB_OFFLINE='1',HF_DATASETS_OFFLINE='1',TRANSFORMERS_OFFLINE='1',
            HF_HUB_DISABLE_TELEMETRY='1',CUDA_VISIBLE_DEVICES='',TOKENIZERS_PARALLELISM='false',
            OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MPLBACKEND='Agg')
        start=time.perf_counter();job=None;status='error';code=None;last=-10.;peak=0
        try:
            with log_path.open('w',encoding='utf-8') as log:
                job=WindowsJobProcess(argv,ROOT,env,log)
                while True:
                    elapsed=time.perf_counter()-start;peak=max(peak,job.peak_job_memory())
                    code=job.poll()
                    if code is not None:status='complete' if code==0 else 'failed';break
                    if elapsed>=limit-2 or now()>=deadline:
                        status='timeout';job.kill();job.wait();break
                    if elapsed-last>=10:
                        size=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
                        if size>=plan['artifact_bytes_ceiling']-2**20:
                            status='artifact_limit';job.kill();job.wait();break
                        record.update(heartbeat_seconds=elapsed,artifact_bytes=size,
                                      heartbeat_utc=now().isoformat(),peak_job_memory_bytes=peak)
                        save_json(receipt,record);last=elapsed
                    time.sleep(.25)
        finally:
            if job is not None:job.close()
            record.update(status=status,exit_code=code,wall_seconds=time.perf_counter()-start,
                          peak_job_memory_bytes=peak,end_utc=now().isoformat())
            save_json(receipt,record)
        print(record,flush=True)
        if status!='complete':
            print(log_path.read_text(encoding='utf-8')[-4500:],flush=True);raise SystemExit(1)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',required=True);p.add_argument('--kind',choices=['model','offline'],required=True)
    p.add_argument('--stage',required=True);p.add_argument('--seconds',type=float,required=True)
    p.add_argument('command',nargs=argparse.REMAINDER);main(p.parse_args())
