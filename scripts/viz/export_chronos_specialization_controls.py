"""Explicit signed MSE intervals and cost gates from frozen benchmark outputs."""
import argparse,hashlib,json,os
from pathlib import Path
import numpy as np
import pandas as pd
p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--output');args=p.parse_args()
run=Path(args.root).resolve();r=run/'benchmark_analysis_v1';out=Path(args.output).resolve() if args.output else run/'benchmark_controls_v1'
if out.exists():raise FileExistsError(out)
pending=Path(str(out)+'.pending');pending.mkdir(parents=True,exist_ok=False)
rows=[]
for path in r.glob('*_bootstrap.npz'):
    target=path.name.removesuffix('_bootstrap.npz')
    with np.load(path,allow_pickle=False) as f:
        for i,method in enumerate(f['methods']):
            a=f['corrected_MSE'][:,i];q=np.quantile(a,[.025,.975])
            rows.append(dict(target=target,method=str(method),MSE_signed_CI95_low=q[0],MSE_signed_CI95_high=q[1],
                positive_MSE_fraction=float(np.mean(a>0)),bootstrap_repetitions=len(a),
                qualification='Unconditional signed-MSE quantiles; frozen RMSE/gain intervals condition on positive MSE. Not exact finite-sample confidence guarantees.'))
assert rows
pd.DataFrame(rows).to_csv(pending/'signed_MSE_intervals.csv',index=False,lineterminator='\n')
decisions=json.loads((r/'benchmark_decisions.json').read_text());rows=[]
for d in decisions:
    ratio=d['paired_mean_cost_ratio'];fraction=d['sources_within_cost_band']
    rows.append(dict(target=d['target'],candidate=d['candidate'],comparator=d['best_comparator'],
        paired_mean_cost_ratio=ratio,sources_within_band_fraction=fraction,
        frozen_relative_cost_gate_passed=.8<=ratio<=1.25 and fraction>=.8,
        valid_gain_bootstrap_fraction=d['valid_gain_bootstrap_fraction'],
        uncertainty_scope='Gain interval conditional on both corrected MSE positive; no automatic efficiency claim.'))
pd.DataFrame(rows).to_csv(pending/'cost_compliance.csv',index=False,lineterminator='\n')
(pending/'complete.json').write_text(json.dumps(dict(status='complete',source_benchmark_marker_sha256=hashlib.sha256((r/'complete.json').read_bytes()).hexdigest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in pending.glob('*.csv')}),indent=2)+'\n')
os.replace(pending,out)
print(pd.DataFrame(rows).to_string(index=False))
