"""Persistent, externally bounded offline analysis/test controller; no inference.

Each attempt is charged in full, including failures. A crashed controller's
unfinished reservation is conservatively charged on resume. Windows Job Objects
contain redirector/child processes and kill descendants on controller exit.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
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


def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def utc():return datetime.now(timezone.utc).isoformat()


def main(args):
    root=Path(args.root).resolve()
    if not root.is_relative_to((ROOT/'result').resolve()) or not re.fullmatch(r'[A-Za-z0-9_-]+',args.stage):
        raise ValueError('Dedicated result root and simple stage name required')
    argv=args.command
    if argv and argv[0]=='--':argv=argv[1:]
    if not argv:raise ValueError('Explicit offline command required')
    if argv[:2]!=['-m','pytest']:
        script=Path(argv[0]).resolve()
        if not (script.is_relative_to(root) or script.is_relative_to(ROOT/'scripts/viz')) or script.suffix!='.py':
            raise ValueError('Only local analysis scripts or offline pytest are allowed')
    import msvcrt
    with (root/'controller.lock').open('a+b') as lock:
        if not lock.tell():lock.write(b'0');lock.flush()
        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        ledger_path=root/'computation_ledger.json';ledger=load(ledger_path)
        if ledger.get('active'):
            old=ledger.pop('active')
            ledger['charged_seconds']+=old['allocated_seconds']
            ledger['attempts'].append({**old,'status':'controller_interrupted_conservative_charge','charged_seconds':old['allocated_seconds']})
            save_json(ledger_path,ledger)
        available=ledger['ceiling_seconds']-ledger['safety_margin_seconds']-ledger['charged_seconds']
        limit=min(float(args.seconds),available)
        if limit<5:raise RuntimeError('Offline computation ceiling exhausted')
        label=f'{args.stage}_{len(ledger["attempts"]):02d}'
        log_path=root/'logs'/f'{label}.log';log_path.parent.mkdir(exist_ok=True)
        record={'label':label,'stage':args.stage,'start_utc':utc(),'allocated_seconds':limit,
                'command':[str(ROOT/'.venv/Scripts/python.exe'),'-u',*argv],'log':str(log_path.relative_to(root))}
        ledger['active']=record;save_json(ledger_path,ledger)
        env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUDA_VISIBLE_DEVICES='',
                 OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',MPLBACKEND='Agg')
        start=time.perf_counter();job=None;status='error';exit_code=None;last=0.
        try:
            with log_path.open('w',encoding='utf-8') as log:
                job=WindowsJobProcess(record['command'],ROOT,env,log)
                while True:
                    elapsed=time.perf_counter()-start
                    exit_code=job.poll()
                    if exit_code is not None:
                        status='complete' if exit_code==0 else 'failed';break
                    if elapsed>=limit-2:
                        status='hard_timeout';job.kill();job.wait();break
                    if elapsed-last>=10:
                        size=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
                        if size>=107374182-1048576:
                            status='artifact_limit';job.kill();job.wait();break
                        ledger['active']['heartbeat_seconds']=elapsed
                        ledger['active']['artifact_bytes']=size;save_json(ledger_path,ledger);last=elapsed
                    time.sleep(.25)
        finally:
            if job is not None:job.close()
            elapsed=time.perf_counter()-start
            finished={**record,'end_utc':utc(),'wall_seconds':elapsed,'status':status,'exit_code':exit_code}
            ledger.pop('active',None);ledger['charged_seconds']+=elapsed;ledger['attempts'].append(finished)
            save_json(ledger_path,ledger);save_json(root/'jobs'/f'{label}.json',finished)
        print(json.dumps(finished,indent=2),flush=True)
        if status!='complete':
            print(log_path.read_text(encoding='utf-8')[-6000:],flush=True)
            raise SystemExit(1)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True);parser.add_argument('--stage',required=True)
    parser.add_argument('--seconds',type=float,required=True);parser.add_argument('command',nargs=argparse.REMAINDER)
    main(parser.parse_args())
