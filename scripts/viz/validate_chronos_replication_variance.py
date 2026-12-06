"""Exact two-sample IPW variance and finite-law simulation, no model calls."""
import argparse
from datetime import datetime,timezone
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
from results_io import save_json


def finite_ipw(q,conditional_probabilities,n):
    q=np.asarray(q,float);p=np.asarray(conditional_probabilities,float)
    labels=np.repeat(np.arange(len(q)),2);values=np.tile([-1.,1.],len(q))
    probability=(q[:,None]*np.column_stack((1-p,p))).reshape(-1)
    same=labels[:,None]==labels[None,:]
    h=(1-np.where(same,1/q[labels[:,None]],0.))*abs(values[:,None]-values[None,:])
    mean=float(probability@h@probability);projection=h@probability
    var_projection=float(probability@((projection-mean)**2))
    var_h=float(probability@(h*h)@probability-mean**2)
    variance=2*var_projection/n+(var_h-2*var_projection)/(n*n)
    return dict(mean=mean,variance=variance,projection_variance=var_projection,
                kernel_variance=var_h,probabilities=probability,kernel=h)


def main(args):
    root=Path(args.root);target=root/'ipw_variance_validation.json'
    if target.exists():raise FileExistsError('Keep previous validation')
    rng=np.random.default_rng(2026120610);q=[.79,.20,.01];n=32;repeats=10000;rows=[]
    for name,p in [('null',[.3,.3,.3]),('heterogeneous',[.1,.5,.9]),('rare_stratum',[.3,.3,.95])]:
        theory=finite_ipw(q,p,n);prob=theory['probabilities'];h=theory['kernel']
        a=rng.choice(len(prob),size=(repeats,n),p=prob);b=rng.choice(len(prob),size=(repeats,n),p=prob)
        estimates=h[a[:,:,None],b[:,None,:]].mean((1,2))
        variance=float(estimates.var(ddof=1));mean=float(estimates.mean());centered=estimates-mean
        fourth=float(np.mean(centered**4))
        variance_se=float(np.sqrt(max(0,(fourth-(repeats-3)/(repeats-1)*variance**2)/repeats)))
        mean_se=np.sqrt(theory['variance']/repeats)
        rows.append(dict(scenario=name,truth=theory['mean'],analytic_variance=theory['variance'],
            empirical_mean=mean,empirical_variance=variance,mean_z=float((mean-theory['mean'])/mean_se),
            variance_z=float((variance-theory['variance'])/variance_se),variance_SE=variance_se,
            repetitions=repeats,n_each_independent_block=n))
    passed=all(abs(r['mean_z'])<4.5 and abs(r['variance_z'])<4.5 for r in rows)
    save_json(target,dict(status='complete',utc=datetime.now(timezone.utc).isoformat(),pass_screen=passed,
        seed=2026120610,rows=rows,
        derivation='For symmetric H=(1-I(W=Wprime)/q(W))*rho(Y,Yprime), E H=B. Let a(Z)=E[H|Z]-B, sigma1^2=Var(a), sigmaH^2=Var(H). Independent n-by-n block cross-mean has exact variance2*sigma1^2/n+(sigmaH^2-2*sigma1^2)/n^2. Finite categorical law computes all kernel moments exactly.',
        timing='Additional synthetic audit while prospective references collect; no prospective outcomes inspected, no estimator or frozen rule changed. Exact special-case variance and finite-expectation checks already passed before freeze.'))
    print(rows,flush=True)
    if not passed:raise SystemExit(1)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
