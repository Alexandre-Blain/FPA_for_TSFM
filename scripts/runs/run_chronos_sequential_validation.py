"""Bounded, offline synthetic validation. Never imports pretrained models."""
from __future__ import annotations

import argparse
from datetime import datetime,timezone,timedelta
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from scientific_batch_store import ScientificBatchStore,atomic_json,seed_for,sha256
from chronos_sequential_validation import (finite_laws,cross_product,pick_freeze,
    exact_cross_moments,independent_anova_exact_rademacher,anova_variance,summarize,anova_between)
from chronos_task_risk import conditional_loss_components,passive_loss_components
from chronos_task_risk_review import passive_control_variate
from chronos_consequence_information import natural_ht_energy
from chronos_contribution_precision import natural_poststratified_energy


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def cells(config):
    result=[]
    for ratio in config['weak_ratios']:
        for rho in config['gaussian_couplings']:
            for outer in config['outer_grid']:
                for inner in config['inner_grid']:
                    result.append(dict(family='gaussian',law='linear',ratio=ratio,rho=rho,
                                       outer=outer,inner=inner,method='cross_product'))
    for law in finite_laws():
        for s,t in [(0,1),(1,3),(3,4)]:
            for outer in config['outer_grid']:
                for inner in config['inner_grid']:
                    for coupling in ['independent','common']:
                        result.append(dict(family='finite',law=law.name,s=s,t=t,outer=outer,
                                           inner=inner,coupling=coupling,method='cross_product'))
                result.append(dict(family='finite',law=law.name,s=s,t=t,outer=outer,
                                   inner=1,coupling='independent',method='pick_freeze_difference'))
    for law in ['spread','rare','nonlinear']:
        for s,t in [(0,1),(1,3),(3,4)]:
            for outer in config['outer_grid']:
                for coupling in ['independent','common']:
                    result.append(dict(family='distributional',law=law,s=s,t=t,outer=outer,
                                       inner=1,coupling=coupling,method='cross_product'))
    for law in ['null','spread','rare','heteroscedastic','event']:
        for n in [2,8,32]:
            for method in ['dense_crossfit','passive_HT','passive_HT_centered','anova','natural_risk',
                           'energy_HT','energy_poststratified']:
                result.append(dict(family='branch',law=law,s=0,t=1,outer=32,inner=n,
                                   coupling='independent',method=method))
    grid=[dict(id=f'cell{i:04}',**c) for i,c in enumerate(result)]
    return grid[:config['cell_limit']] if config.get('cell_limit') else grid


def analytical_checks(config):
    rows=[]
    for law in finite_laws():
        for distributional in [False,True]:
            profile=law.profile(distributional)
            assert np.min(-np.diff(profile))>=-config['exact_atol']
            assert abs(profile[-1])<config['exact_atol']
            for s,t in [(0,1),(1,3),(3,4)]:
                exact=exact_cross_moments(law,s,t,distributional)
                truth=float(profile[s]-profile[t])
                error=abs(exact['mean']-truth)
                if error>config['exact_atol'] or abs(exact['mass']-1)>config['exact_atol']:
                    raise ValueError('Exact enumeration identity failed')
                rows.append(dict(law=law.name,distributional=distributional,s=s,t=t,
                                 truth=truth,enumerated=exact['mean'],variance=exact['variance'],error=error))
    mean,var=independent_anova_exact_rademacher()
    predicted=anova_variance(3,2,1,1,2,1,1)
    assert abs(mean-1)<1e-12 and abs(var-predicted)<1e-12
    rows.append(dict(law='sun_K3_n2_B1',truth=predicted,enumerated=var,error=abs(var-predicted),
                     published_equation10=2+13/36))
    return rows


def sample_batch(cell,reps,first,config,laws):
    means=[];variances=[];coverage=[];negative=[]
    started=time.perf_counter()
    outer=cell['outer'];inner=cell['inner']
    for rep in range(first,first+reps):
        rng=np.random.default_rng(seed_for(config['master_seed'],'B',cell['id'],rep))
        if cell['family']=='gaussian':
            b=cell['ratio'];v=2*(1-b)*(1-cell['rho'])/inner
            delta=rng.normal(0,np.sqrt(2*b),outer)
            d0=delta+rng.normal(0,np.sqrt(v),outer)
            d1=delta+rng.normal(0,np.sqrt(v),outer)
            values=d0*d1/2;truth=b
        elif cell['family']=='branch':
            law=laws[cell['law']];groups=law.groups(1);q=np.array([g[2] for g in groups])
            n=inner;method=cell['method'];z=law.outcome
            blocks=[law.draw(0,0,rng.random(2*n)) for _ in range(2)]
            labels=[law.labels(1)[ix] for ix in blocks]
            zz=[z[ix] for ix in blocks]
            truth=float(law.profile()[0]-law.profile()[1])
            # Each simulation replicate is the independent unit. No spurious
            # confidence interval is built from correlated products within it.
            if method=='dense_crossfit':
                forced=[[z[law.draw(1,g,rng.random(n))] for _ in range(2)] for g,_,_ in groups]
                estimate=conditional_loss_components(forced,q)['between']
            elif method=='passive_HT':
                estimate=passive_loss_components(zz[0],labels[0],zz[1],labels[1],q)['between']
            elif method=='passive_HT_centered':
                # Analytic independent reference: no pilot cost, oracle CV
                # diagnostic only, never advertised as a deployable advantage.
                estimate=passive_control_variate(zz[0],labels[0],zz[1],labels[1],q,float(law.probability@z))['between']
            elif method=='anova':
                prefixes=law.labels(1)[law.draw(0,0,rng.random(outer))]
                ix=law.draw(1,prefixes[:,None],rng.random((outer,n)))
                estimate=anova_between(z[ix])
            elif method=='natural_risk':
                estimate=float(np.concatenate(zz).mean());truth=float(law.probability@z)
            else:
                paths=[law.paths[ix] for ix in blocks]
                function=natural_ht_energy if method=='energy_HT' else natural_poststratified_energy
                estimate=function(paths[0],labels[0],paths[1],labels[1],q)
                # Existing kernels use RMS; historical B is 2*Hilbert D.
                truth=2*float(law.profile(True)[0]-law.profile(True)[1])/np.sqrt(law.horizon)
            means.append(float(estimate));variances.append(None);coverage.append(None)
            negative.append(float(estimate<0));continue
        else:
            law=laws[cell['law']];dist=cell['family']=='distributional'
            profile=law.profile(dist);truth=float(profile[cell['s']]-profile[cell['t']])
            if cell['method']=='pick_freeze_difference':
                values=pick_freeze(law,cell['s'],outer,rng)-pick_freeze(law,cell['t'],outer,rng)
            else:
                values=cross_product(law,cell['s'],cell['t'],outer,inner,rng,
                                     cell['coupling'],dist)
        mean=float(values.mean());var=float(values.var(ddof=1));se=np.sqrt(var/outer)
        means.append(mean);variances.append(var);coverage.append(bool(abs(mean-truth)<=1.96*se))
        negative.append(float(np.mean(values<0)))
    return dict(first=first,count=reps,means=means,unit_variances=variances,
                coverage=coverage,negative=negative,truth=truth,seconds=time.perf_counter()-started,
                seed_rule='SHA256(master,stage,cell_id,replicate_id); independent PCG64 per replicate')


def aggregate(root,config,grid):
    store=ScientificBatchStore(root);rows=[]
    for cell in grid:
        parts=[]
        for first in range(0,config['repeats'],config['batch_repeats']):
            part=store.read(f"{cell['id']}_{first:05}")
            if part is not None:parts.append(part)
        if not parts:continue
        values=np.concatenate([p['means'] for p in parts]);truth=parts[0]['truth']
        r=dict(**cell,**summarize(values,truth),complete=len(values)==config['repeats'],
               empirical_ci_coverage=float(np.mean([x for p in parts for x in p['coverage'] if x is not None])) if cell['family']!='branch' else np.nan,
               mean_outer_unit_variance=float(np.mean([x for p in parts for x in p['unit_variances'] if x is not None])) if cell['family']!='branch' else np.nan,
               outer_unit_negative_fraction=float(np.mean([x for p in parts for x in p['negative']])),
               measured_synthetic_seconds=sum(p['seconds'] for p in parts),
               sample_count_per_estimate=4*cell['outer']*cell['inner'])
        r['bias_flag']=bool(abs(r['bias_z'])>config['bias_z_limit'])
        r['relative_se_single_estimate']=np.sqrt(r['variance'])/abs(truth) if truth else np.nan
        r['outer_required_for_25pct_se']=(r['mean_outer_unit_variance']/(config['precision_relative_se']*truth)**2) if truth else np.nan
        if cell['family']=='branch':
            r['sample_count_per_estimate']=(cell['outer']*cell['inner'] if cell['method']=='anova' else 4*cell['inner'])
        r['status']='INVESTIGATE' if r['bias_flag'] else ('GO_ESTIMATION' if truth and r['relative_se_single_estimate']<=.25 else 'INCONCLUSIVE_PRECISION')
        if cell['family']=='gaussian':
            b=cell['ratio'];v=2*(1-b)*(1-cell['rho'])/cell['inner']
            r['analytic_outer_variance']=v*v/4+v*b+2*b*b
            r['analytic_estimator_variance']=r['analytic_outer_variance']/cell['outer']
            r['outer_signal_variance']=2*b*b
            r['mean_conditional_variance']=v*v/4+v*b
        rows.append(r)
    pd.DataFrame(rows).to_csv(Path(root)/'B_summary.csv',index=False,lineterminator='\n')
    return rows


def main(args):
    config=load(args.config);root=args.root.resolve()
    store=ScientificBatchStore(root,config['scientific_output_bytes'])
    source_paths=[Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_sequential_validation.py',
                  ROOT/'code/chronos_fpa/runtime/scientific_batch_store.py',args.config.resolve()]
    source_hashes={str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p):sha256(p) for p in source_paths}
    if not (root/'protocol.json').exists():
        mission_path=root/'mission.json'
        start=datetime.fromisoformat(load(mission_path)['mission_start_utc']) if mission_path.exists() else datetime.now(timezone.utc)
        atomic_json(root/'protocol.json',dict(config=config,started_utc=start.isoformat(),
                    deadline_utc=(start+timedelta(hours=config['wall_hours'])).isoformat(),
                    work_deadline_utc=(start+timedelta(hours=config['wall_hours'],minutes=-config['closure_minutes'])).isoformat(),
                    sources=source_hashes,cells=cells(config),new_inference_allowed=False))
    protocol=load(root/'protocol.json')
    if protocol['sources']!=source_hashes:
        raise ValueError('Frozen code/config changed; preserve run and create a new protocol version')
    finalized_a=store.read('A_exact')
    if finalized_a is None:
        checks=analytical_checks(config);store.publish('A_exact',checks)
    else:
        checks=finalized_a
    if not (root/'A_complete.json').exists():
        pd.DataFrame(checks).to_csv(root/'A_exact_checks.csv',index=False,lineterminator='\n')
        atomic_json(root/'A_complete.json',dict(status='complete',checks=len(checks),sha256=sha256(root/'A_exact_checks.csv')))
    elif load(root/'A_complete.json')['sha256']!=sha256(root/'A_exact_checks.csv'):
        raise ValueError('Finalized A export changed')
    if args.check_only:
        print('A_COMPLETE',flush=True);return
    if (root/'B_complete.json').exists():
        if load(root/'B_complete.json')['summary_sha256']!=sha256(root/'B_summary.csv'):
            raise ValueError('Finalized B export changed')
        print('B_ALREADY_COMPLETE',flush=True);return
    grid=protocol['cells'];laws={l.name:l for l in finite_laws()};published=0
    for cell in grid:
        for first in range(0,config['repeats'],config['batch_repeats']):
            key=f"{cell['id']}_{first:05}"
            if store.read(key) is not None:continue
            if datetime.now(timezone.utc)>=datetime.fromisoformat(protocol['work_deadline_utc']):
                aggregate(root,config,grid);print('WORK_DEADLINE_STOP',flush=True);return
            count=min(config['batch_repeats'],config['repeats']-first)
            part=sample_batch(cell,count,first,config,laws)
            store.publish(key,part);published+=1
            atomic_json(root/'progress.json',dict(status='running',cell=cell['id'],next_rep=first+count,
                        new_batches=published,bytes=store.bytes_used(),utc=datetime.now(timezone.utc).isoformat()))
            if first==0:print(cell['id'],cell['family'],cell['law'],flush=True)
            if args.max_new_batches and published>=args.max_new_batches:
                aggregate(root,config,grid);print('CONTROLLED_INTERRUPTION',flush=True);return
    rows=aggregate(root,config,grid)
    atomic_json(root/'B_complete.json',dict(status='complete',cells=len(rows),replicates=sum(r['repeats'] for r in rows),
                bias_flags=sum(r['bias_flag'] for r in rows),summary_sha256=sha256(root/'B_summary.csv'),
                utc=datetime.now(timezone.utc).isoformat(),bytes=store.bytes_used()))
    print('B_COMPLETE',len(rows),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',required=True,type=Path)
    p.add_argument('--config',type=Path,default=ROOT/'configs/chronos_sequential/night_validation_v1.json')
    p.add_argument('--max-new-batches',type=int,default=0)
    p.add_argument('--check-only',action='store_true')
    main(p.parse_args())
