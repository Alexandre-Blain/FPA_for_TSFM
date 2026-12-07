"""Independent saved-output and seeded-null reproduction, without inference."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
from pathlib import Path
import sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from chronos_translation_shape import normalize,distance_matrix,energies,crossfit
from analyze_chronos_translation_shape import checked,check_time,windows,read,COORDS,null_draw,simulation_statistics
from analyze_chronos_specialization import load,save,csv,finalize


def main(root,output=None):
    # A later manual verification writes into a NEW result directory and has a
    # separate ten-minute cap. Never reopen/modify the completed input sprint.
    if output is None:
        check_time(root);out=root/'reproduction'
    else:
        out=output.resolve()
        if not out.is_relative_to(ROOT/'result') or out.is_relative_to(root):
            raise ValueError('Later verification requires a new result directory outside the input sprint')
    out.mkdir(exist_ok=False);start=time.perf_counter();rows=[]
    for cohort in ('P','R'):
        checked(root/('analysis_'+cohort));checked(root/('calibration_'+cohort));checked(root/('standard_null_'+cohort))
        for wi,(run,w) in enumerate(windows(cohort)):
            if output is None:check_time(root)
            if time.perf_counter()-start>600:raise TimeoutError('Ten-minute verification cap')
            t,q,v,paths,context,g,labs,receipt=read(cohort,run,w)
            d=root/('analysis_'+cohort)/w['window_id'];checked(d);table=pd.read_csv(d/'methods.csv')
            z=normalize(paths,context,w['context_iqr'],COORDS['strict22'])
            for support,coords in COORDS.items():
                # Direct transformation of saved raw paths, independent of stored
                # transformed matrices, then exact same-estimator score parity.
                result,matrices,_=crossfit(z[...,coords-1],q,g,labs)
                target=table[(table.support==support)&(table.method=='centered')].iloc[0]
                for key in ('B','T','greedy_ED'):
                    error=abs(result[key]-target[key]);rows.append(dict(cohort=cohort,window_id=w['window_id'],
                        check='raw_to_centered_'+support+'_'+key,max_abs_error=error,passed=bool(np.isclose(result[key],target[key],rtol=3e-11,atol=1e-10))))
                for method in ('unchanged','AR','flexible','centered','standardized'):
                    stats=[]
                    for b in (0,1):
                        with np.load(d/(support+'_'+method+'_U'+str(b)+'.npz')) as data:m=data['matrix']
                        stats.append(energies(m,q,g,labs))
                    target=table[(table.support==support)&(table.method==method)].iloc[0]
                    for key in stats[0]:
                        value=np.mean([s[key] for s in stats]);error=abs(value-target[key])
                        rows.append(dict(cohort=cohort,window_id=w['window_id'],check='matrix_to_csv_'+support+'_'+method+'_'+key,
                            max_abs_error=error,passed=bool(np.isclose(value,target[key],rtol=3e-11,atol=1e-10))))
            families=('gaussian','pooled','greedy') if cohort=='P' else ('pooled',)
            for family in families:
                directory=root/('calibration_'+cohort)/(w['window_id']+'_'+family);checked(directory)
                r=load(directory/'receipt.json');expected=pd.read_csv(directory/'null_draws.csv');rng=np.random.default_rng(r['seed'])
                for repetition in range(2):
                    values=simulation_statistics(null_draw(rng,family,z,q,g),q,g,labs)
                    errors=[];valid=True
                    for key,value in values.items():
                        goal=expected.iloc[repetition][key]
                        valid &= bool(np.isclose(value,goal,rtol=3e-11,atol=1e-10,equal_nan=True))
                        if np.isfinite(value) and np.isfinite(goal):errors.append(abs(value-goal))
                    rows.append(dict(cohort=cohort,window_id=w['window_id'],check='seeded_null_'+family+'_'+str(repetition),max_abs_error=max(errors),passed=valid))
            for family in (('pooled','greedy') if cohort=='P' else ('pooled',)):
                directory=root/('standard_null_'+cohort)/(w['window_id']+'_'+family);checked(directory)
                r=load(directory/'receipt.json');expected=pd.read_csv(directory/'null_draws.csv');rng=np.random.default_rng(r['seed'])
                residual=z-z.mean(2,keepdims=True);pool=residual[:,g].reshape(-1,22) if family=='greedy' else residual.reshape(-1,22)
                sig=np.sqrt(z.var(2,ddof=1).mean(0));common=pool.std(0)*np.sqrt(z.shape[2]/(z.shape[2]-1))
                multiplier=np.divide(sig,common[None,:],out=np.zeros_like(sig),where=common[None,:]>1e-12)
                for repetition in range(2):
                    x=null_draw(rng,family,z,q,g)*multiplier[None,:,None,:];errors=[];valid=True
                    for support,coords in COORDS.items():
                        values=crossfit(x[...,coords-1],q,g,labs,standardize=True)[0]
                        for key,value in values.items():
                            goal=expected.iloc[repetition][support+'_standard_'+key]
                            valid &= bool(np.isclose(value,goal,rtol=3e-11,atol=1e-10,equal_nan=True));errors.append(abs(value-goal))
                    rows.append(dict(cohort=cohort,window_id=w['window_id'],check='seeded_scale_null_'+family+'_'+str(repetition),max_abs_error=max(errors),passed=valid))
            print('REPRODUCED',cohort,w['series_id'],flush=True)
    csv(out/'reproduction_checks.csv',rows)
    save(out/'receipt.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),seconds=time.perf_counter()-start,
        checks=len(rows),all_passed=all(r['passed'] for r in rows),max_absolute_error=max(r['max_abs_error'] for r in rows),
        raw_to_centered_sources=32,seeded_repetitions_per_source_family=2,
        scope='Every saved energy matrix rescored; every source raw-centered pipeline recomputed; first two complete null vectors per family and per location-scale null regenerated from recorded seeds. No claim to rerun all399 draws.',
        numerical_tolerance='rtol3e-11,atol1e-10; signed values retained; new triangular kernel versus original full-row kernel calibration checked'))
    if not all(r['passed'] for r in rows):raise AssertionError('Saved scientific result not reproduced')
    finalize(out);print('REPRODUCTION_PASS',len(rows),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--output',type=Path);a=p.parse_args()
    main(a.root.resolve(),a.output)
