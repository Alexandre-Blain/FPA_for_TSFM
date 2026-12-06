"""Bounded local contribution sprint: one model worker and one offline worker.

Each worker lives in a native Windows Job. Receipts are independently atomic;
no concurrent writer shares a ledger file. Interrupted reservations charge their
full allocation on resume. This launcher never downloads, installs or runs Git.
"""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa: E402,F401
from results_io import save_json
from windows_job import WindowsJobProcess


def load(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def now():return datetime.now(timezone.utc)
def total(root,kind):
    value=0.
    for path in (root/'attempts').glob(kind+'_*.json'):
        d=load(path)
        value+=d['wall_seconds'] if d.get('status') in ('complete','failed','timeout','artifact_limit','error') else d['allocated_seconds']
    return value


def main(args):
    root=Path(args.root).resolve();plan=load(root/'sprint_plan.json')
    if not root.is_relative_to(ROOT/'result') or not re.fullmatch('[a-zA-Z0-9_-]+',args.stage):raise ValueError('Dedicated local result directory required')
    if (root/'complete.json').exists():raise RuntimeError('Completed sprint is closed')
    command=args.command[1:] if args.command[:1]==['--'] else args.command
    if not command:raise ValueError('Explicit Python task required')
    if command[:2]!=['-m','pytest']:
        script=Path(command[0]).resolve()
        if script.suffix!='.py' or not (script.is_relative_to(root) or script.is_relative_to(ROOT/'scripts')):raise ValueError('Local research script required')
    import msvcrt
    with (root/f'{args.kind}.lock').open('a+b') as lock:
        if not lock.tell():lock.write(b'0');lock.flush()
        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        deadline=datetime.fromisoformat(plan['hard_deadline_utc'])
        remaining=(deadline-now()).total_seconds()-30
        available=plan[args.kind+'_seconds_ceiling']-total(root,args.kind)-30
        limit=min(args.seconds,remaining,available)
        if limit<5:raise RuntimeError('Cumulative or wall deadline exhausted')
        (root/'attempts').mkdir(exist_ok=True)
        label=f'{args.kind}_{args.stage}_{now().strftime("%Y%m%dT%H%M%S%fZ")}'
        receipt=root/'attempts'/f'{label}.json';log_path=root/'attempts'/f'{label}.log'
        argv=[str(ROOT/'.venv/Scripts/python.exe'),'-u',*command]
        record=dict(kind=args.kind,stage=args.stage,start_utc=now().isoformat(),allocated_seconds=limit,command=argv,log=log_path.relative_to(root).as_posix(),status='running')
        save_json(receipt,record)
        env=dict(os.environ,HF_HUB_OFFLINE='1',HF_DATASETS_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',CUDA_VISIBLE_DEVICES='',
            TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MPLBACKEND='Agg')
        start=time.perf_counter();job=None;status='error';code=None;last=-10.
        try:
            with log_path.open('w',encoding='utf-8') as log:
                job=WindowsJobProcess(argv,ROOT,env,log)
                while True:
                    elapsed=time.perf_counter()-start;code=job.poll()
                    if code is not None:status='complete' if code==0 else 'failed';break
                    if elapsed>=limit-2 or now()>=deadline:
                        status='timeout';job.kill();job.wait();break
                    if elapsed-last>=10:
                        size=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
                        if size>=plan['artifact_bytes_ceiling']-2**20:
                            status='artifact_limit';job.kill();job.wait();break
                        record.update(heartbeat_seconds=elapsed,artifact_bytes=size,heartbeat_utc=now().isoformat());save_json(receipt,record);last=elapsed
                    time.sleep(.25)
        finally:
            if job is not None:job.close()
            record.update(status=status,exit_code=code,wall_seconds=time.perf_counter()-start,end_utc=now().isoformat());save_json(receipt,record)
        print(json.dumps(record,indent=2),flush=True)
        if status!='complete':
            print(log_path.read_text(encoding='utf-8')[-4500:],flush=True);raise SystemExit(1)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--kind',choices=['model','offline'],required=True)
    p.add_argument('--stage',required=True);p.add_argument('--seconds',type=float,required=True);p.add_argument('command',nargs=argparse.REMAINDER)
    main(p.parse_args())
