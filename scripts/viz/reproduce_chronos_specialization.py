"""One-command offline regeneration from finalized saved references/matrices."""
from __future__ import annotations
import argparse
from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
from analyze_chronos_specialization import finalize,save,sha
from results_io import publish_directory


def main(args):
    run=Path(args.root).resolve();out=Path(args.output).resolve()
    if out.exists():raise FileExistsError('Use a NEW regeneration output path')
    pending=Path(str(out)+'.pending');pending.mkdir(parents=True,exist_ok=False)
    commands=[
      ['scripts/viz/analyze_chronos_specialization.py','--cached-from',str(run/'development_v2'),'--output',str(pending/'development')],
      ['scripts/viz/analyze_chronos_specialization.py','--cached-from',str(run/'prospective_analysis_v1'),'--output',str(pending/'prospective')],
      ['scripts/viz/crossfit_chronos_specialization.py','--analysis',str(run/'development_v2'),'--output',str(pending/'crossfit_development')],
      ['scripts/viz/crossfit_chronos_specialization.py','--analysis',str(run/'prospective_analysis_v1'),'--output',str(pending/'crossfit_prospective')],
      ['scripts/viz/review_chronos_specialization.py','--root',str(run),'--output',str(pending/'benchmark')],
      ['scripts/viz/characterize_chronos_specialization.py','--root',str(run),'--cohorts','R','C','P','--development',str(run/'development_v2'),'--output',str(pending/'outcomes')],
      ['scripts/viz/diagnose_chronos_specialization_allocation.py','--output',str(pending/'allocation')],
      ['scripts/viz/export_chronos_specialization_controls.py','--root',str(run),'--output',str(pending/'benchmark_controls')]]
    if args.scope=='primary':
        # All12 prospective sources, all fixed supports/K and matched oracles;
        # bounded allocation/control diagnostics. No outcome-selected subset.
        commands=[commands[i] for i in [1,3,6,7]]
    for command in commands:
        subprocess.run([sys.executable,'-u',*command],cwd=ROOT,check=True)
    pairs={'development':'development_v2','prospective':'prospective_analysis_v1','crossfit_development':'crossfit_development_v1','crossfit_prospective':'crossfit_prospective_v1','benchmark':'benchmark_analysis_v1','outcomes':'outcomes_v1','allocation':'allocation_oracle_v1','benchmark_controls':'benchmark_controls_v1'}
    comparisons=[]
    for new,old in pairs.items():
        if not (pending/new).exists():continue
        expected={p.relative_to(run/old).as_posix() for p in (run/old).rglob('*.csv')}
        actual={p.relative_to(pending/new).as_posix() for p in (pending/new).rglob('*.csv')}
        if expected!=actual:raise RuntimeError('CSV coverage mismatch for '+new)
        for p in (pending/new).rglob('*.csv'):
            previous=run/old/p.relative_to(pending/new)
            if previous.exists():comparisons.append(dict(path=f'{new}/{p.relative_to(pending/new).as_posix()}',identical=p.read_bytes()==previous.read_bytes(),sha256=sha(p)))
    if not comparisons:raise RuntimeError('Empty reproduction comparison')
    save(pending/'reproduction_verification.json',dict(status='pass' if all(r['identical'] for r in comparisons) else 'mismatch',scope=args.scope,stages_reexecuted=[name for name in pairs if (pending/name).exists()],CSV_compared=len(comparisons),comparisons=comparisons,model_calls=0,qualification='Complete markers/dates/source receipts may differ;scientific CSVs compared byte-for-byte;matrix NPZs copied from verified final inputs. Primary scope is a declared complete prospective subset,not a full rerun of the cost/outcome/development analyses.'))
    finalize(pending);publish_directory(pending,out)
    if not all(r['identical'] for r in comparisons):raise RuntimeError('Regeneration mismatch;preserved for review')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--output',required=True);p.add_argument('--scope',choices=['full','primary'],default='full');main(p.parse_args())
