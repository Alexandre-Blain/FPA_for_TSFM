"""Deterministic result/math audit; consumes saved completed checkpoints only."""
from __future__ import annotations
import argparse,math
from datetime import datetime,timezone
from pathlib import Path
import sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from chronos_gaussian_audit import (gaussian_distance_matrix,gaussian_rms_mean,expected_centered_energy,
    conditional_null_risk_interval,predictive_validation_upper,binomial_upper)
from chronos_shape_power import scenario_parameters,rank_threshold,quantile_mc_interval,wilson,PRIMARY
from chronos_translation_shape import normalize,distance_matrix
from analyze_chronos_translation_shape import checked,check_time,read,windows,COORDS
from analyze_chronos_specialization import load,save,csv,sha,finalize

POWER=ROOT/'result/shape_power_sizing_20261207T145628Z'
TRANS=ROOT/'result/translation_shape_20261207T102337Z'


def gaussian_audit(root):
    out=root/'gaussian_expectations';out.mkdir(exist_ok=False);rows=[];convergence=[];start=time.perf_counter()
    protocol=load(POWER/'power_protocol.json');checked(POWER/'profiles')
    for ci in (0,1):
        with np.load(POWER/'profiles'/f'{ci}.npz') as data:
            q=data['q'];v=data['decoded_values'];sd=data['sd'];g=int(data['greedy']);iqr=float(data['iqr'])
        matrices={}
        for family,amp in [('validation_null',0.),('scale',.25),('scale',.5),('covariance',.3),('covariance',.6)]:
            check_time(root);p=scenario_parameters(v,q,g,sd,iqr,family,amp);cov=p['covariance']
            m=gaussian_distance_matrix(cov,256);fine=gaussian_distance_matrix(cov,512)
            error=float(np.max(abs(m-fine)));assert error<1e-10,(ci,family,amp,error)
            convergence.append(dict(context_index=ci,family=family,amplitude=amp,orders='256/512',max_absolute_difference=error))
            matrices[(family,amp)]=fine
            common_cov=np.einsum('k,kij->ij',q,cov)
            common_distance=gaussian_rms_mean(2*common_cov,512)
            for n in (32,64,128):
                cell=POWER/'cells'/f'context{ci}_N{n}';checked(cell)
                path=next(cell.glob('*_'+family+'_'+str(amp)+'.csv'));frame=pd.read_csv(path)
                actual=frame.center_B.to_numpy();expected=expected_centered_energy(fine,q,n)
                oldnull=expected_centered_energy(matrices[('validation_null',0.)],q,n)
                common=expected_centered_energy(np.full((len(q),len(q)),common_distance),q,n)
                se=float(actual.std(ddof=1)/np.sqrt(len(actual)))
                rows.append(dict(context_index=ci,N=n,family=family,amplitude=amp,**expected,
                    population_B_over_T=expected['population_B']/expected['population_T'],
                    original_null_expected_B=oldnull['expected_centered_B'],
                    mean_alt_minus_original_null=expected['expected_centered_B']-oldnull['expected_centered_B'],
                    mean_matched_common_covariance_null_B=common['expected_centered_B'],
                    mean_alt_minus_matched_common_null=expected['expected_centered_B']-common['expected_centered_B'],
                    observed_MC_mean=actual.mean(),observed_MC_SE=se,
                    mean_error_in_MC_SE=(actual.mean()-expected['expected_centered_B'])/se,
                    note='Exact Gaussian expectation plus deterministic quadrature; comparisons of means only, not a recalibrated test/power. The pooled-covariance null is an explanatory counterfactual, not run as a new Monte Carlo experiment.'))
    csv(out/'gaussian_population_and_centering_bias.csv',rows);csv(out/'quadrature_convergence.csv',convergence)
    save(out/'receipt.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),seconds=time.perf_counter()-start,random_draws=0,
        derivation='Mii unchanged; offdiagonal Mij inflates by sqrt(1+1/N). E[Bhat]=Bpop+(sqrt(1+1/N)-1)*sum_i!=j q_i q_j Mij.',
        norms='E RMS Gaussian via Laplace-transform integral, t=u^2,u=s/(1-s), Gauss-Legendre on[0,1]. 256/512 convergence and scalar/isotropic/singular closed-form regression tests.',
        post_result=True))
    finalize(out)


def saved_result_audit(root):
    out=root/'saved_result_checks'
    version=1
    while out.exists():
        version+=1;out=root/('saved_result_checks_v'+str(version))
    out.mkdir(exist_ok=False);checks=[];maxerror=0.
    # Independent arithmetic rather than calling the implementation's energy helper.
    for cohort in ('P','R'):
        checked(TRANS/('analysis_'+cohort))
        for d in (TRANS/('analysis_'+cohort)).iterdir():
            if not d.is_dir() or d.name.startswith('.'):continue
            checked(d);methods=pd.read_csv(d/'methods.csv')
            for row in methods.to_dict('records'):
                vals=[]
                for block in (0,1):
                    with np.load(d/f'{row["support"]}_{row["method"]}_U{block}.npz') as data:
                        m=data['matrix'];q=data['q'];tokens=data['tokens']
                    with np.load(d/'weights_labels.npz') as data:g=int(np.flatnonzero(tokens==data['greedy'])[0])
                    total=sum(float(q[i]*q[j]*m[i,j]) for i in range(len(q)) for j in range(len(q)))
                    within=sum(float(q[i]*m[i,i]) for i in range(len(q)))
                    ed=sum(float(q[i]*(2*m[i,g]-m[i,i]-m[g,g])) for i in range(len(q)))
                    vals.append((total-within,total,ed))
                expected=np.mean(vals,axis=0);actual=np.array([row['B'],row['T'],row['greedy_ED']])
                err=float(max(abs(actual-expected)));maxerror=max(maxerror,err);assert np.allclose(actual,expected,rtol=2e-11,atol=1e-12)
                checks.append(dict(cohort=cohort,window_id=d.name,support=row['support'],method=row['method'],max_absolute_error=err))
    # Rebuild all378 power/type-I table rows from original frozen simulation CSVs.
    published=pd.read_csv(POWER/'review/power_typeI_by_context_N_metric.csv');powerchecks=[]
    for (ci,n),group in published.groupby(['context_index','N']):
        cell=POWER/'cells'/f'context{ci}_N{n}';checked(cell)
        cal=pd.read_csv(next(cell.glob('0_calibration_null_*.csv')))
        for (family,amp),rows in group.groupby(['family','amplitude']):
            data=pd.read_csv(next(cell.glob('*_'+family+'_'+str(amp)+'.csv')))
            for row in rows.to_dict('records'):
                metric=row['metric']
                if metric=='any_three_bonferroni':
                    reject=np.zeros(len(data),bool)
                    for key in PRIMARY:
                        # Independent order-statistic threshold reference.
                        rank=math.ceil((len(cal)+1)*(1-.025/3));reject|=data[key].to_numpy()>np.sort(cal[key])[rank-1]
                else:
                    rank=math.ceil((len(cal)+1)*.975);cut=np.sort(cal[metric])[rank-1];reject=data[metric].to_numpy()>cut
                count=int(reject.sum());assert count==row['exceedances']
                lo,hi=wilson(count,len(data));assert abs(lo-row['Wilson_low'])<1e-14 and abs(hi-row['Wilson_high'])<1e-14
                powerchecks.append(dict(context_index=int(ci),N=int(n),family=family,amplitude=amp,metric=metric,exceedances=count,passed=True))
    csv(out/'independent_energy_rescoring.csv',checks);csv(out/'independent_power_count_checks.csv',powerchecks)
    # Literal saved-path distances on all N paths for a fixed subset of tokens.
    selected=[windows('P')[0][1]['window_id'],windows('P')[1][1]['window_id'],windows('R')[0][1]['window_id']]
    selected += [w['window_id'] for run,w in windows('P') if w['series_id']=='T000624']
    literal=[];impacts=[]
    sources=[(c,run,w) for c in ('P','R') for run,w in windows(c)]
    for cohort,run,w in sources:
        check_time(root)
        t,q,v,paths,context,g,labs,receipt=read(cohort,run,w);ids=np.unique([0,g,len(t)-1]);d=TRANS/('analysis_'+cohort)/w['window_id']
        for support,coords in COORDS.items():
            z=normalize(paths,context,w['context_iqr'],coords)
            with np.load(d/(support+'_mean_profiles.npz')) as p:pred={'unchanged':np.zeros((len(t),len(coords))),'AR':p['AR_shift'],'flexible':p['flexible_shift']}
            for method in ('unchanged','AR','flexible','centered','standardized'):
                for b in (0,1):
                    if method in pred:y=z[b]-pred[method][:,None,:]
                    else:
                        y=z[b]-z[1-b].mean(1)[:,None,:]
                        if method=='standardized':y=y/np.maximum(z[1-b].std(1,ddof=1),.01)[:,None,:]
                    with np.load(d/f'{support}_{method}_U{b}.npz') as p:stored=p['matrix']
                    corrected=distance_matrix(y)
                    old_B=float(q@stored@q-q@np.diag(stored));new_B=float(q@corrected@q-q@np.diag(corrected))
                    old_T=float(q@stored@q);new_T=float(q@corrected@q)
                    impacts.append(dict(cohort=cohort,window_id=w['window_id'],dataset_id=w['dataset_id'],support=support,method=method,block=b,
                        old_B=old_B,new_B=new_B,old_T=old_T,new_T=new_T,
                        max_matrix_change=float(np.max(abs(stored-corrected)))))
                    if w['window_id'] not in selected:continue
                    errs=[];new_errs=[]
                    for i in ids:
                        for j in ids:
                            pair=np.linalg.norm(y[i][:,None,:]-y[j][None,:,:],axis=-1)/np.sqrt(len(coords))
                            if i==j:expected=float(pair[~np.eye(len(pair),dtype=bool)].mean())
                            else:expected=float(pair.mean())
                            errs.append(abs(expected-stored[i,j]))
                            new_errs.append(abs(expected-corrected[i,j]))
                    err=max(errs)
                    new_error=max(new_errs)
                    assert new_error<1e-10,(cohort,w['window_id'],method,new_error)
                    literal.append(dict(cohort=cohort,window_id=w['window_id'],support=support,method=method,block=b,N=paths.shape[2],token_indices=';'.join(map(str,ids)),historical_max_absolute_error=err,corrected_max_absolute_error=new_error))
    csv(out/'literal_raw_path_distances.csv',literal)
    csv(out/'all_matrix_kernel_impact.csv',impacts)
    frame=pd.DataFrame(impacts).groupby(['cohort','window_id','dataset_id','support','method'],as_index=False)[['old_B','new_B','old_T','new_T']].mean()
    raw=frame[frame.method=='unchanged'].set_index(['cohort','window_id','support'])
    for i,row in frame.iterrows():
        ref=raw.loc[(row.cohort,row.window_id,row.support)]
        frame.loc[i,'old_B_over_Town']=row.old_B/row.old_T;frame.loc[i,'new_B_over_Town']=row.new_B/row.new_T
        frame.loc[i,'old_B_over_Traw']=row.old_B/ref.old_T if row.method!='standardized' else np.nan
        frame.loc[i,'new_B_over_Traw']=row.new_B/ref.new_T if row.method!='standardized' else np.nan
    csv(out/'source_score_kernel_impact.csv',frame.to_dict('records'))
    panel=frame.groupby(['cohort','support','method','dataset_id'],as_index=False).mean(numeric_only=True).groupby(['cohort','support','method'],as_index=False).mean(numeric_only=True)
    csv(out/'panel_kernel_impact.csv',panel.to_dict('records'))
    save(out/'receipt.json',dict(energy_rows=len(checks),power_rows=len(powerchecks),literal_matrix_subsets=len(literal),
        max_energy_rescore_error=maxerror,max_historical_literal_distance_error=max(x['historical_max_absolute_error'] for x in literal),
        max_corrected_literal_distance_error=max(x['corrected_max_absolute_error'] for x in literal),recomputed_real_matrices=len(impacts),
        max_real_matrix_change=max(x['max_matrix_change'] for x in impacts),all_passed=True,
        scope='All320 source/support/method rows rescored by explicit sums; all378 power counts and conditional Wilson intervals rebuilt. All640 real U matrices recomputed from original saved paths with corrected kernel; 80 literal full-N subsets across four sources. Historical fitted nulls not fully regenerated; no new paths/simulations.'))
    finalize(out)
    save(root/'active_audit.json',dict(saved_result_directory=out.name))


def calibration_audit(root):
    out=root/'calibration_risk';out.mkdir(exist_ok=False);rows=[]
    for m in (199,399):
        for label,alpha in [('individual',.025),('any3_component',.025/3)]:
            rank=math.ceil((m+1)*(1-alpha));interval=conditional_null_risk_interval(m,rank)
            rows.append(dict(calibration_repetitions=m,rule=label,rank=rank,target=alpha,**interval))
    csv(out/'calibration_conditional_risk_distribution.csv',rows)
    save(out/'london_6_of_99_interpretation.json',dict(fixed_p025_binomial_probability_at_least6=binomial_upper(99,.025,6),
        repeated_calibration_beta_binomial_probability_at_least6=predictive_validation_upper(199,195,99,6),
        scope='Exact known continuous-null order-statistic and predictive calculations. Does not fit a posterior to the observed6/99, nor imply real-law validity.'))
    finalize(out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);a=p.parse_args();root=a.root.resolve()
    if not root.is_relative_to(ROOT/'result') or (root/'complete.json').exists():raise ValueError('Open dedicated audit root required')
    check_time(root)
    for job,directory in [(gaussian_audit,'gaussian_expectations'),(saved_result_audit,'saved_result_checks'),(calibration_audit,'calibration_risk')]:
        if (root/directory/'complete.json').exists():checked(root/directory)
        else:job(root)
    print('DETERMINISTIC_AUDIT_COMPLETE',flush=True)
