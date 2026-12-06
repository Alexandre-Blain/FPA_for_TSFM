"""Explicitly exploratory stronger numeric controls for the saved-state pilot."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from benchmark_chronos_methodological import save,load,digest
from analyze_chronos_whitebox_topology import regress
from review_chronos_whitebox_topology import verify
from results_io import publish_directory


def main(args):
    begin=time.perf_counter();root=Path(args.root).resolve();data=root/'saved_state_norm_controls';verify(data)
    out=root/'numeric_controls_v1';pending=root/'numeric_controls_v1.pending'
    if out.exists() or pending.exists():raise ValueError('New output required')
    pending.mkdir();f=pd.read_csv(data/'candidates.csv')
    features=load(data/'manifest.json')['feature_groups']
    f['log_jump']=np.log1p(f.J_IQR)
    f['signed_log_jump']=np.sign(f.signed_J_IQR)*f.log_jump
    f['saturating_jump']=f.signed_J_IQR/(1+f.J_IQR)
    f['position_log_jump']=f.b/9*f.log_jump
    f['phi_log_jump']=f.phi*f.log_jump
    extra=['log_jump','signed_log_jump','saturating_jump','position_log_jump','phi_log_jump']
    representations={'gray':features['gray'],'numeric':features['gray']+extra,
                     'geometry':features['geometry'],'numeric_geometry':features['geometry']+extra,
                     'mst':features['mst'],'numeric_mst':features['mst']+extra}
    p,fits,m,s,summary,datasets=regress(f,representations)
    for name,table in [('predictions',p),('source_metrics',m),('selections',s),('summary',summary),('per_dataset',datasets)]:
        table.to_csv(pending/(name+'.csv'),index=False)
    save(pending/'fits.json',fits)
    comparisons=[]
    for scheme in ('source','dataset'):
        for target in ('D','R_persistent','R_ar1','importance'):
            t=m[(m.scheme==scheme)&(m.target==target)].pivot(index='window_id',columns='method',values='regret')
            for baseline,method in [('gray','geometry'),('numeric','geometry'),('numeric','numeric_geometry'),('numeric','numeric_mst')]:
                delta=t[method]-t[baseline]
                comparisons.append(dict(scheme=scheme,target=target,baseline=baseline,method=method,
                    strict_regret_wins=int((delta < -1e-12).sum()),ties=int((abs(delta)<=1e-12).sum()),
                    losses=int((delta>1e-12).sum()),mean_regret_difference=float(delta.mean()),
                    limitation='eight already-inspected sources, secondary exploratory retrieval, no multiplicity-controlled test'))
    pd.DataFrame(comparisons).to_csv(pending/'source_win_counts.csv',index=False)
    save(pending/'manifest.json',dict(status='complete',utc=datetime.now(timezone.utc).isoformat(),
        elapsed_seconds=time.perf_counter()-begin,feature_groups=representations,source_sha256=digest(__file__),
        input_complete_sha256=digest(data/'complete.json'),new_model_seconds=0,new_paths=0,
        timing='secondary exploratory controls specified after norm-sensitivity outputs; no primary gate replacement'))
    save(pending/'complete.json',dict(status='complete',files_sha256={p.name:digest(p) for p in pending.iterdir() if p.is_file()}))
    publish_directory(pending,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
