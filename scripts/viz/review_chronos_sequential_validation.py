"""Audit all completed simulation cells against independent moment formulas."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from scientific_batch_store import ScientificBatchStore,atomic_json,sha256
from chronos_sequential_validation import finite_laws
from chronos_sequential_moments import scalar_cross_moments,branch_moments


def main(root):
    root=root.resolve();complete=json.loads((root/'B_complete.json').read_text())
    if sha256(root/'B_summary.csv')!=complete['summary_sha256']:raise ValueError('B summary changed')
    # "null" is a named probability law, not a missing value. Only empty
    # fields are missing; keep numeric columns numeric without losing this law.
    summary=pd.read_csv(root/'B_summary.csv',keep_default_na=False,na_values=['']);store=ScientificBatchStore(root);laws={l.name:l for l in finite_laws()}
    exact=pd.read_csv(root/'A_exact_checks.csv',keep_default_na=False,na_values=['']);rows=[]
    for _,r in summary.iterrows():
        variance=None;signal=None;conditional=None
        if r.family=='gaussian':variance=r.analytic_estimator_variance
        elif r.family=='finite' and r.method=='cross_product':
            m=scalar_cross_moments(laws[r.law],int(r.s),int(r.t),int(r.inner),r.coupling)
            if abs(m['mean']-r.truth)>1e-11:raise ValueError('Independent target parity failed')
            variance=m['variance']/r.outer;signal=m['outer_signal_variance'];conditional=m['mean_conditional_variance']
        elif r.family=='distributional' and r.coupling=='independent':
            match=exact[(exact.law==r.law)&(exact.distributional==True)&(exact.s==r.s)&(exact.t==r.t)]
            variance=float(match.variance.iloc[0])/r.outer
        elif r.family=='branch' and r.method not in ['energy_HT','energy_poststratified']:
            variance=branch_moments(laws[r.law],r.method,int(r.inner),int(r.outer))['variance']
        if variance is not None:
            values=[]
            for p in sorted((root/'batches').glob(r.id+'_*')):
                values.extend(store.read(p.name)['means'])
            x=np.asarray(values);n=len(x);central=x-x.mean();s2=x.var(ddof=1)
            # Standard error of the empirical variance, estimated from fourth
            # moments. Approximation is explicitly diagnostic at rare branches.
            fourth=float(np.mean(central**4))
            vse=np.sqrt(max(0,(fourth-(n-3)/(n-1)*s2*s2)/n))
            rows.append(dict(id=r.id,family=r.family,law=r.law,method=r.method,
                             analytic_variance=variance,empirical_variance=s2,
                             variance_MC_se=vse,variance_z=(s2-variance)/vse if vse>0 else 0.,
                             variance_ratio=s2/variance if variance>0 else np.nan,
                             normal_interval_coverage_known_variance=float(np.mean(abs(x-r.truth)<=1.96*np.sqrt(variance))),
                             outer_signal_variance=signal,mean_conditional_variance=conditional))
    output=root/'B_variance_audit.csv'
    content=pd.DataFrame(rows).to_csv(index=False,lineterminator='\n').encode('utf-8')
    if output.exists():
        if output.read_bytes()!=content:raise ValueError('Refusing to overwrite an existing variance export')
    else:output.write_bytes(content)
    atomic_json(root/'variance_audit_complete.json',dict(status='complete',cells=len(rows),
                 source_sha256={str(p.relative_to(ROOT)):sha256(p) for p in [Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_sequential_moments.py']},
                 flags_abs_z_gt5=int(sum(abs(r['variance_z'])>5 for r in rows)),
                 scope='finite Monte Carlo variance precision, not an equivalence test or Gaussian guarantee'))
    print('VARIANCE_AUDIT_COMPLETE',len(rows))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);main(p.parse_args().root)
