"""Standalone scientific figures from sealed contribution-sprint reductions."""
from __future__ import annotations
import argparse
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from chronos_consequence_information import context_impulse
from benchmark_chronos_methodological import load,save,digest
from analyze_chronos_contribution import finalize,validate_reduction
from results_io import publish_directory

SHORT={'monash_london_smart_meters':'London','monash_electricity_hourly':'Electricity','monash_weather':'Weather','monash_pedestrian_counts':'Pedestrian','monash_traffic':'Traffic'}
COLORS={'unchanged':'#234f77','persistent':'#c1701a','ar1':'#21835c','arp':'#925aa8'}


def export(fig,out,name):
    fig.savefig(out/(name+'.png'),dpi=180,bbox_inches='tight');fig.savefig(out/(name+'.pdf'),bbox_inches='tight');plt.close(fig)


def main(args):
    root=Path(args.root);out=root/'figures_v2'
    if out.exists():raise FileExistsError(out)
    temp=out.with_suffix('.pending');temp.mkdir();shutil.copyfile(Path(__file__),temp/'executed_plot_script.py')
    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'savefig.facecolor':'white'})
    for folder in ('historical','prospective_review','replication_review','characterization'):validate_reduction(root/folder)
    if (root/'full_token_review/complete.json').exists():
        validate_reduction(root/'full_token_review');validate_reduction(root/'partition_resolution')
        full=pd.read_csv(root/'full_token_review/measurements.csv');full=full[full.support.eq('fixed22')&full.law.eq('unchanged')].set_index('dataset_id').loc[list(SHORT)]
        ci=pd.read_csv(root/'full_token_review/conditional_MC_intervals.csv');curves=pd.read_csv(root/'partition_resolution/curves.csv');fig,axes=plt.subplots(1,2,figsize=(12,4.4));x=np.arange(5)
        for offset,quantity,color,label in [(-.16,'full_B','#234f77','All 50 tokens'),(.16,'coarse_B','#c1701a','G / most-likely A / residual')]:
            z=ci[ci.quantity.eq(quantity)].set_index('dataset_id').loc[list(SHORT)];axes[0].errorbar(x+offset,z.estimate,yerr=np.array([z.estimate-z.CI95_low,z.CI95_high-z.estimate]),fmt='o',ms=5,capsize=3,color=color,label=label)
        axes[0].axhline(0,color='.65',lw=.8);axes[0].set_xticks(x,[SHORT[d] for d in SHORT],rotation=20);axes[0].set_ylabel('Between-law energy (RMS / context IQR)');axes[0].set_title('Same exhaustive paths; full versus coarse label');axes[0].legend(fontsize=8)
        for ds,part in curves.groupby('dataset_id',sort=False):
            axes[1].plot(part.explicit_probability_mass,part.estimated_information_retention,'o-',ms=3,label=SHORT[ds]);two=part[part.explicit_singletons.eq(2)];axes[1].plot(two.explicit_probability_mass,two.estimated_information_retention,'s',ms=6,color=axes[1].lines[-1].get_color())
        axes[1].axhline(0,color='.7',lw=.7);axes[1].axhline(1,color='.7',lw=.7);axes[1].set_xlabel('Probability mass of explicit highest-q tokens');axes[1].set_ylabel('Estimated coarse / full information');axes[1].set_title('Fixed post-reference grid: 0,1,2,4,8,16,32,50 tokens');axes[1].legend(fontsize=7)
        fig.text(.01,-.025,'Five fixed contexts; adaptive full-support reference. Intervals describe finite-ensemble bootstrap uncertainty, with no established boundary coverage. Negative estimates retained.',fontsize=8)
        fig.tight_layout();export(fig,temp,'full_token_resolution')
    summary=pd.read_csv(root/'characterization/weighted_summaries.csv');test=pd.read_csv(root/'historical/tests.csv');p=summary[(summary.b==0)&summary.support.eq('fixed22')]
    datasets=list(SHORT);fig,axes=plt.subplots(1,2,figsize=(11,4))
    for k,law in enumerate(COLORS):
        z=p[p.law.eq(law)].set_index('dataset_id').loc[datasets];x=np.arange(5)+(k-1.5)*.16
        axes[0].errorbar(x,100*z.B_total_ratio,yerr=100*np.array([z.B_total_ratio-z.ratio_CI95_low,z.ratio_CI95_high-z.B_total_ratio]),fmt='o',ms=4,capsize=2,color=COLORS[law],label=law)
    axes[0].axhline(0,color='.6',lw=.8);axes[0].set_xticks(range(5),[SHORT[d] for d in datasets],rotation=20);axes[0].set_ylabel('Coarse-label between / total energy (%)');axes[0].set_title('b0; strict22; signed cross-block estimates');axes[0].legend(fontsize=8,ncol=2)
    for b,col in zip((0,4,9),('#234f77','#21835c','#925aa8')):
        counts=test[test.b.eq(b)].groupby('dataset_id').p_holm4.apply(lambda v:sum(v<=.05)).reindex(datasets)
        axes[1].plot(range(5),counts,'o-',label=f'b{b}',color=col)
    axes[1].set_xticks(range(5),[SHORT[d] for d in datasets],rotation=20);axes[1].set_ylabel('Sources rejecting all four laws');axes[1].set_title('Separate Holm320 family at each position');axes[1].legend()
    fig.text(.01,-.02,'Old inspected cohort; bootstrap within fixed datasets is descriptive. Coarse grouping gives a population lower bound, not all-token information.',fontsize=8)
    fig.tight_layout();export(fig,temp,'weighted_information')
    profiles=pd.read_csv(root/'prospective_review/profiles.csv');tests=pd.read_csv(root/'prospective_review/tests.csv');fig,axes=plt.subplots(3,3,figsize=(12,9),sharex=True)
    for ax,(_,row) in zip(axes.flat,tests.iterrows()):
        z=profiles[profiles.window_id.eq(row.window_id)]
        for block,style in ((0,'-'),(1,'--')):
            a=z[z.block.eq(block)];ax.plot(a.lag,a.delta_mean,style,label=f'block{block}',color=('#234f77' if block==0 else '#21835c'))
        h=np.arange(1,32);ax.plot(h,np.repeat(row.J_iqr,31),':',color=COLORS['persistent'],label='persistent J');ax.plot(h,row.J_iqr*row.phi**h,':',color='.4',label='context AR1')
        ax.axhline(0,color='.7',lw=.6);ax.axvspan(22.5,31,color='.95');ax.set_title(f'{SHORT[row.dataset_id]} {row.series_id}\nq={row.q50:.3f}; J/IQR={row.J_iqr:.3f}; Holm3={row.p_holm3:.3g}',fontsize=9)
        ax.set_xlabel('Strict post-fork lag');ax.set_ylabel('Mean A - G / context IQR')
    axes[0,0].legend(fontsize=7);fig.suptitle('All nine new-source common-alternative cases; two independent N50 blocks',y=1.01)
    fig.tight_layout();export(fig,temp,'prospective_all_cases')
    profiles=pd.read_csv(root/'replication_review/profiles.csv');named=pd.read_csv(root/'replication_review/named_cases.csv');fig,axes=plt.subplots(2,2,figsize=(11,7))
    with np.load(root/'targeted/contexts.npz') as contexts:
        for ax,(_,row) in zip(axes.flat,named.iterrows()):
            z=profiles[profiles.window_id.eq(row.window_id)&profiles.token.eq(row.token)];h=np.arange(1,32-int(row.b));w=next(w['window'] for w in load(root/'targeted/cohort.json')['windows'] if w['window']['window_id']==row.window_id);fit=context_impulse(contexts[row.window_id],w['lag'])
            for block,style in ((0,'-'),(1,'--')):
                a=z[z.block.eq(block)];se=np.sqrt((a.G_sd**2+a.A_sd**2)/100);ax.plot(a.lag,a.delta_mean,style,label=f'fresh N100 block{block}',color=('#234f77' if block==0 else '#21835c'));ax.fill_between(a.lag,a.delta_mean-1.96*se,a.delta_mean+1.96*se,alpha=.12,color=('#234f77' if block==0 else '#21835c'))
            ax.plot(h,np.repeat(row.J_iqr,len(h)),':',color=COLORS['persistent'],label='persistent J');ax.plot(h,row.J_iqr*w['lag1']**h,':',color=COLORS['ar1'],label='context AR1');ax.plot(h,row.J_iqr*fit['impulse'][h],':',color=COLORS['arp'],label='context AR(p)')
            ax.axhline(0,color='.7',lw=.6);ax.axvspan(22.5,max(h),color='.95');ax.set_title(f'{SHORT[row.dataset_id]} {row.series_id} / b{int(row.b)} / a{int(row.token)}\nq={row.q50:.5g}; J/IQR={row.J_iqr:.3f}; fresh Holm4={row.holm_named4:.3g}')
            ax.set_xlabel('Strict post-fork lag');ax.set_ylabel('Mean A - G / context IQR')
    axes[0,0].legend(fontsize=7);fig.text(.01,-.02,'Shading: approximate pointwise 95% Monte Carlo mean intervals; no simultaneous or source-population coverage. Four fixed old contexts, fresh paths.',fontsize=8)
    fig.tight_layout();export(fig,temp,'fixed_case_replications')
    if (root/'precision_review/complete.json').exists():
        validate_reduction(root/'precision_review');d=pd.read_csv(root/'precision_review/by_context.csv');fig,axes=plt.subplots(1,2,figsize=(11,4));x=np.arange(len(d))
        for k,(column,label,color) in enumerate([('FPA_variance','FPA','#234f77'),('MC_variance','Natural HT','#c1701a'),('MC_centered_variance','Pilot-centered HT','#21835c'),('MC_poststratified_variance','Natural poststratification','#925aa8')]):axes[0].bar(x+(k-1.5)*.2,d[column],.19,label=label,color=color)
        axes[0].set_yscale('log');axes[0].set_ylabel('Sample variance across eight fresh repetitions');axes[0].legend(fontsize=7)
        uncertainty=pd.read_csv(root/'uncertainty_supplement/variance_ratio_intervals.csv');uncertainty=uncertainty[uncertainty.comparator.eq('MC_poststratified')].set_index('window_id').loc[d.window_id]
        axes[1].errorbar(x,d.variance_ratio_poststratified,yerr=np.array([d.variance_ratio_poststratified.to_numpy()-uncertainty.CI95_low.to_numpy(),uncertainty.CI95_high.to_numpy()-d.variance_ratio_poststratified.to_numpy()]),fmt='o',capsize=4,label='vs natural poststratification',color='#925aa8');axes[1].axhline(.8,color='.5',ls=':',label='predefined 20% target');axes[1].axhline(1,color='.7',lw=.6);axes[1].set_yscale('log');axes[1].set_ylabel('FPA / natural estimator variance');axes[1].set_title('Descriptive paired-bootstrap intervals; eight repetitions');axes[1].legend(fontsize=7)
        for ax in axes:ax.set_xticks(x,[SHORT[s] for s in d.dataset_id],rotation=20)
        fig.suptitle('Same coarse B_energy estimand; 192 fresh paths/method/repetition; pilot cost charged');fig.tight_layout();export(fig,temp,'precision_cost_control')
    save(temp/'manifest.json',dict(status='complete',source_sha256=digest(Path(__file__)),formats=['PNG180dpi','PDF'],figure_files=[p.name for p in temp.iterdir() if p.suffix in ('.png','.pdf')],raw_inputs='Only checksum-verified atomically finalized reductions'))
    finalize(temp);publish_directory(temp,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
