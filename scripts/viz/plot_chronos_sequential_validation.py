"""Standalone scientific figures from finalized offline validation exports."""
from pathlib import Path
import argparse,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def main(root):
    root=root.resolve();out=root/'figures';out.mkdir(exist_ok=True)
    c=pd.read_csv(root/'C_metrics.csv');c=c[c.dataset_id=='ALL']
    d=pd.read_csv(root/'D_panel_rank_stability.csv');d=d[(d.multiplier==1)&(d.permutation>0)]
    fig,ax=plt.subplots(1,2,figsize=(12,4),layout='constrained')
    labels=[s.replace('context_passive','ctx+passive').replace('_','+') for s in c.method]
    ax[0].barh(labels,c.AURC,color=['#4c78a8']*3+['#72b7b2']*2+['#f58518']*3)
    ax[0].set_xlabel('OOF AURC, lower is better');ax[0].set_title('176 historical development sources')
    datasets=sorted(d.dataset.unique())
    ax[1].boxplot([d[d.dataset==ds].rank_spearman for ds in datasets],tick_labels=datasets,showfliers=True)
    ax[1].set_ylabel('Rank correlation vs original path order');ax[1].set_title('24 fixed pools/dataset, 20 permutations')
    fig.savefig(out/'development_and_sga_order.png',dpi=180);plt.close(fig)
    if (root/'D_weighted_recombinations.csv').exists():
        walks=pd.read_csv(root/'D_weighted_recombinations.csv')
        counts=pd.read_csv(root/'D_order_threshold_graphs.csv')
        counts=counts[(counts.multiplier==1)&(counts.permutation==0)]
        joined=walks.merge(counts[['dataset','id','unobserved_graph_path_fraction']],on=['dataset','id'])
        fig,axis=plt.subplots(figsize=(7,4),layout='constrained')
        for dataset,g in joined.groupby('dataset'):
            axis.scatter(100*g.unobserved_graph_path_fraction,100*g.unobserved_walk_weight_fraction,label=dataset,alpha=.8)
        axis.set_xlabel('Unobserved root-to-terminal graph paths (%)')
        axis.set_ylabel('GC weight from unobserved subwalks (%)')
        axis.set_title('48 fixed pools, alpha=0.1; counts are not probabilities')
        axis.legend();fig.savefig(out/'recombined_counts_and_weights.png',dpi=180);plt.close(fig)
    if (root/'B_complete.json').exists():
        b=pd.read_csv(root/'B_summary.csv');b=b[(b.family=='gaussian')&(b.outer==128)&(b.ratio>0)]
        fig,ax=plt.subplots(1,2,figsize=(11,4),layout='constrained')
        for n in sorted(b.inner.unique()):
            part=b[(b.rho==0)&(b.inner==n)].sort_values('ratio')
            ax[0].loglog(part.ratio,part.relative_se_single_estimate,marker='o',label=f'n={int(n)} / arm / block')
        ax[0].axhline(.25,color='gray',linestyle='--',label='25% relative SE')
        ax[0].set_xlabel('Population between/total variance');ax[0].set_ylabel('SD(estimator) / target')
        ax[0].set_title('Weak signal, 128 outer prefixes');ax[0].legend(fontsize=8)
        for rho in sorted(b.rho.unique()):
            part=b[(b.inner==16)&(b.rho==rho)].sort_values('ratio')
            ax[1].loglog(part.ratio,part.outer_required_for_25pct_se,marker='o',label=f'within-block noise corr={rho:g}')
        ax[1].set_xlabel('Population between/total variance');ax[1].set_ylabel('Estimated outer units for 25% SE')
        ax[1].set_title('Conditional noise and outer signal variance');ax[1].legend(fontsize=8)
        fig.savefig(out/'weak_effect_precision.png',dpi=180);plt.close(fig)
    print('FIGURES',out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);main(p.parse_args().root)
