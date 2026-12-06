"""Finite-law simulation before prospective outcomes; no model imports."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
from chronos_replication import natural_estimators,forced_estimate,allocation_weights,integer_allocation
from results_io import save_json


def main(args):
    root=Path(args.root);target=root/'synthetic_validation.json'
    if target.exists():raise FileExistsError('Keep previous simulation evidence')
    rng=np.random.default_rng(2026120602);q=np.array([.79,.20,.01]);rows=[]
    for name,p in [('null',np.full(3,.3)),('heterogeneous',np.array([.1,.5,.9])),
                   ('rare_stratum',np.array([.3,.3,.95]))]:
        truth=4*(q@(p*p)-(q@p)**2);out={m:[] for m in ['natural_ipw_distance','natural_ht_centered','natural_poststratified','uniform','adaptive']}
        def draw(n):
            labels=rng.choice(3,n,p=q);return (2*(rng.random(n)<p[labels])-1)[:,None].astype(float),labels
        def force(n):
            labels=np.repeat(np.arange(3),n)
            return (2*(rng.random(len(labels))<p[labels])-1)[:,None].astype(float),labels
        for rep in range(2000):
            pilot,_=draw(16);a,la=draw(32);b,lb=draw(32)
            estimates=natural_estimators(a,la,b,lb,q,pilot)
            for key in out:
                if key in estimates:out[key].append(estimates[key])
            a,la=force([8,8,8]);b,lb=force([8,8,8])
            out['uniform'].append(forced_estimate(a,la,b,lb,q))
            pilot,lp=force([4,4,4]);allocation=integer_allocation(24,allocation_weights(pilot,lp,q))
            a,la=force(allocation);b,lb=force(allocation)
            out['adaptive'].append(forced_estimate(a,la,b,lb,q))
        for method,values in out.items():
            values=np.array(values);se=values.std(ddof=1)/np.sqrt(len(values));bias=values.mean()-truth
            rows.append(dict(scenario=name,method=method,truth=truth,mean=float(values.mean()),
                bias=float(bias),Monte_Carlo_SE=float(se),bias_z=float(bias/se),
                variance=float(values.var(ddof=1)),MSE=float(np.mean((values-truth)**2)),
                negative_estimates=int(np.sum(values<0)),repetitions=len(values)))
    valid=all(abs(r['bias_z'])<4.5 for r in rows)
    save_json(target,dict(status='complete',utc=datetime.now(timezone.utc).isoformat(),
        seed=2026120602,rows=rows,unbiasedness_screen_pass=valid,
        rule='Every simulation mean within4.5 empirical Monte Carlo standard errors; exact finite enumerations in unit tests establish identities. This screen does not prove general finite-sample confidence coverage.',
        allocation='One fixed 25%-uniform regularized influence rule; no variant selection',
        natural_mixture_parity='Labels drawn from exact q, then conditional Bernoulli paths. Marginal p is q@p analytically; full B=4 Var_q(p), total energy=4 pbar(1-pbar).',
        rare_strata='All positive q retained, including absent labels; no observed-support renormalization.'))
    print(json.dumps(dict(pass_screen=valid,max_abs_z=max(abs(r['bias_z']) for r in rows)),indent=2))
    if not valid:raise SystemExit(1)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
