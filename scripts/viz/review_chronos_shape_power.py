"""Review finalized known-model sizing cells, preserving null/MC boundaries."""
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
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from chronos_shape_power import (PRIMARY,rank_threshold,monte_carlo_tail,wilson,quantile_mc_interval,
    scenario_parameters,draw,statistics,seed_rng)
from analyze_chronos_translation_shape import checked,check_time
from analyze_chronos_specialization import load,save,csv,sha,finalize

SECONDARY=('covariance_cross_frob_squared','variance_cross_squared',
           'lag1_covariance_cross','lag4_covariance_cross','lag8_covariance_cross')


def review(root):
    check_time(root,closure=True);protocol=load(root/'power_protocol.json');out=root/'review';out.mkdir(exist_ok=False)
    results=[];thresholds=[];raw=[];counts=[];gate=[]
    for cell in protocol['cell_order']:
        ci,n=cell['context_index'],cell['N'];directory=root/'cells'/f'context{ci}_N{n}'
        if not directory.exists():continue
        checked(directory);meta=protocol['contexts'][ci]
        cal=pd.read_csv(next(directory.glob('0_calibration_null_*.csv')))
        metrics=PRIMARY+tuple(k for k in SECONDARY if k in cal.columns)
        m=len(cal);calibration={k:cal[k].to_numpy() for k in metrics}
        cut={};bonf={};intervals={}
        for key in metrics:
            threshold,rank=rank_threshold(calibration[key],protocol['alpha'])
            bthreshold,brank=rank_threshold(calibration[key],protocol['alpha']/len(PRIMARY))
            interval=quantile_mc_interval(calibration[key],1-protocol['alpha'])
            intervals[key]=interval;cut[key]=threshold;bonf[key]=bthreshold
            thresholds.append(dict(context_index=ci,window_id=meta['window_id'],N=n,metric=key,calibration_repetitions=m,
                threshold=threshold,order_rank=rank,finite_mc_unconditional_alpha_bound=(m+1-rank)/(m+1),
                bonferroni_threshold=bthreshold,bonferroni_rank=brank,bonferroni_component_alpha_bound=(m+1-brank)/(m+1),
                null_mean=cal[key].mean(),null_sd=cal[key].std(ddof=1),**{'q975_mc_'+k:v for k,v in interval.items()}))
        for path in sorted(directory.glob('*.csv')):
            data=pd.read_csv(path);raw.extend(data.to_dict('records'))
            counts.append(dict(context_index=ci,N=n,file=path.relative_to(root).as_posix(),repetitions=len(data),sha256=sha(path)))
            if path.name.startswith('0_'):continue
            family=data.family.iloc[0];amp=float(data.amplitude.iloc[0]);total=len(data)
            joint=np.zeros(total,dtype=bool)
            for key in metrics:
                v=data[key].to_numpy();success=int((v>cut[key]).sum());lo,hi=wilson(success,total)
                p=monte_carlo_tail(calibration[key],v)
                assert np.array_equal(p<=protocol['alpha'],v>cut[key])
                if key in PRIMARY:joint|=v>bonf[key]
                interval=intervals[key]
                results.append(dict(context_index=ci,window_id=meta['window_id'],dataset_id=meta['dataset_id'],series_id=meta['series_id'],
                    N=n,family=family,amplitude=amp,metric=key,repetitions=total,exceedances=success,rate=success/total,
                    Wilson_low=lo,Wilson_high=hi,threshold=cut[key],statistic_mean=data[key].mean(),
                    calibration_only_rate_lower=float((v>interval['high']).mean()),
                    calibration_only_rate_upper=float((v>interval['low']).mean()),
                    role='primary' if key in PRIMARY else 'secondary_previously_fixed_moment_lag',
                    interval_scope='Wilson conditional on shared fitted threshold; quantile bracket is separate calibration-only sensitivity, not a simultaneous CI or real-series uncertainty.'))
            success=int(joint.sum());lo,hi=wilson(success,total)
            results.append(dict(context_index=ci,window_id=meta['window_id'],dataset_id=meta['dataset_id'],series_id=meta['series_id'],
                N=n,family=family,amplitude=amp,metric='any_three_bonferroni',repetitions=total,exceedances=success,rate=success/total,
                Wilson_low=lo,Wilson_high=hi,threshold=np.nan,statistic_mean=np.nan,
                calibration_only_rate_lower=np.nan,calibration_only_rate_upper=np.nan,
                interval_scope='Fixed any-of-three Bonferroni rule; same independent calibration per metric. Shared-path dependence requires no independence assumption for union bound.'))
    frame=pd.DataFrame(results)
    for (ci,n,family,amp),group in frame[frame.family!='validation_null'].groupby(['context_index','N','family','amplitude']):
        energy=group[group.metric=='center_B'].iloc[0];joint=group[group.metric=='any_three_bonferroni'].iloc[0]
        gate.append(dict(context_index=int(ci),N=int(n),family=family,amplitude=float(amp),
            primary_energy_rate=energy.rate,primary_energy_Wilson_upper=energy.Wilson_high,
            primary_energy_verdict='demonstrated_shortfall' if energy.Wilson_high<.8 else ('target_supported_conditionally' if energy.Wilson_low>=.8 else 'MC_indeterminate'),
            fixed_any3_rate=joint.rate,fixed_any3_Wilson_upper=joint.Wilson_high,
            fixed_any3_verdict='demonstrated_shortfall' if joint.Wilson_high<.8 else ('target_supported_conditionally' if joint.Wilson_low>=.8 else 'MC_indeterminate')))
    csv(out/'power_typeI_by_context_N_metric.csv',results);csv(out/'null_thresholds_and_mc_precision.csv',thresholds)
    csv(out/'all_simulation_statistics.csv',raw);csv(out/'finalized_cell_counts.csv',counts);csv(out/'power_target_gate.csv',gate)
    fig,axes=plt.subplots(2,3,figsize=(13,7),sharex=True,sharey=True)
    families=[('scale',.25),('scale',.5),('covariance',.3),('covariance',.6),('shape_t5',.5),('shape_t5',1.)]
    styles=[('center_B','Energy','o'),('covariance_cross_normalized','Covariance','s'),('variance_cross_normalized','Variance','^'),('any_three_bonferroni','Any3 Bonf.','x')]
    for ax,(family,amp) in zip(axes.flat,families):
        for ci in (0,1):
            for key,label,marker in styles:
                a=frame[(frame.context_index==ci)&(frame.family==family)&(frame.amplitude==amp)&(frame.metric==key)].sort_values('N')
                if a.empty:continue
                ax.errorbar(a.N+(ci-.5)*2,a.rate,yerr=[a.rate-a.Wilson_low,a.Wilson_high-a.rate],label=label+f' C{ci}',marker=marker,linestyle='-' if ci==0 else '--',capsize=2,alpha=.8)
        ax.axhline(.8,color='black',linestyle=':',linewidth=1);ax.set_title(f'{family}, amplitude {amp}');ax.set_xticks([32,64,128]);ax.set_ylim(-.03,1.03);ax.grid(alpha=.2)
    axes[0,0].set_ylabel('Detection rate, conditional Wilson 95%');axes[1,0].set_ylabel('Detection rate, conditional Wilson 95%')
    axes[1,1].set_xlabel('Independent paths per token and block (two blocks)')
    handles,labels=axes[0,0].get_legend_handles_labels();fig.legend(handles,labels,ncol=4,loc='lower center',fontsize=8)
    fig.suptitle('Known-model power only; fixed q50 in two manifest-order contexts; no new Chronos draws')
    fig.tight_layout(rect=(0,.08,1,.95));fig.savefig(out/'shape_power_sizing.png',dpi=150);fig.savefig(out/'shape_power_sizing.pdf');plt.close(fig)
    save(out/'specialization_result_summary.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),
        finalized_cells=len({(c['context_index'],c['N']) for c in counts}),planned_cells=6,total_simulated_experiments=sum(c['repetitions'] for c in counts),
        calibration_repetitions_per_cell=protocol['calibration_repetitions'],evaluation_repetitions_per_scenario=protocol['evaluation_repetitions_per_scenario'],
        scope='Known Gaussian/common-t-mixture laws only, two fixed q profiles. Conditional Wilson intervals exclude calibration uncertainty; independent calibration quantile precision and sensitivity reported separately.',
        gate=gate,no_new_model_draws=True))
    finalize(out)


def reproduce(root):
    check_time(root,closure=True);protocol=load(root/'power_protocol.json');out=root/'reproduction';out.mkdir(exist_ok=False)
    start=time.perf_counter();errors=[];count=0
    for cell in protocol['cell_order']:
        ci,n=cell['context_index'],cell['N'];directory=root/'cells'/f'context{ci}_N{n}'
        if not directory.exists():continue
        checked(directory)
        with np.load(root/'profiles'/f'{ci}.npz') as data:
            q=data['q'];v=data['decoded_values'];sd=data['sd'];g=int(data['greedy']);iqr=float(data['iqr'])
        for path in directory.glob('*.csv'):
            frame=pd.read_csv(path);fi=int(path.name.split('_')[0])
            for row in frame.iloc[:2].to_dict('records'):
                check_time(root,closure=True);p=scenario_parameters(v,q,g,sd,iqr,row['family'],row['amplitude'])
                value=statistics(draw(seed_rng(protocol['seed'],ci,n,fi,int(row['repetition'])),n,p,sd),q,g)
                for key,actual in value.items():
                    errors.append(abs(actual-row[key]));assert np.isclose(actual,row[key],rtol=3e-11,atol=1e-10),(path,key)
                    count+=1
    save(out/'receipt.json',dict(checks=count,max_absolute_error=max(errors),all_passed=True,seconds=time.perf_counter()-start,
        scope='First two independently regenerated full-vector simulations per finalized cell and RNG family; not all simulated experiments rerun.'))
    finalize(out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('stage',choices=['review','reproduce'])
    a=p.parse_args();root=a.root.resolve()
    if not root.is_relative_to(ROOT/'result') or (root/'complete.json').exists():raise ValueError('Open bounded local root required')
    (review if a.stage=='review' else reproduce)(root)
