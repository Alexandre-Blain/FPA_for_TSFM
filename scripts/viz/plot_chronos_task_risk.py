"""Standalone scientific figures from the finalized prospective risk benchmark."""
from pathlib import Path
import argparse,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from analyze_chronos_task_risk import load,checked,save


def main(root):
    checked(root/'evaluation');out=root/'review_assets';out.mkdir(exist_ok=False)
    verdicts=load(root/'evaluation/verdicts.json');selection=load(root/'calibration/selection.json')
    metrics=pd.read_csv(root/'evaluation/risk_metrics.csv');curves=pd.read_csv(root/'evaluation/risk_coverage_curves.csv')
    costs=pd.read_csv(root/'evaluation/method_component_costs.csv');cal=pd.read_csv(root/'evaluation/calibration_bins.csv')
    pairs=[(selection['best_SGA'],'SGA retenu'),(selection['FPA_alone'],'FPA seule'),
        (selection['primary_candidate'],'SGA + FPA retenu'),(selection['primary_baseline'],'Passif retenu'),('mc_rq_full','MC indépendant')]
    methods=[];labels={}
    for name,label in pairs:
        if name not in methods:methods.append(name);labels[name]=label
        else:labels[name]+=' / '+label
    colors=plt.cm.tab10(np.linspace(0,.8,len(methods)))
    fig,ax=plt.subplots(figsize=(8,5))
    for name,color in zip(methods,colors):
        data=curves[(curves.method==name)&(curves.dataset_id=='ALL')]
        ax.plot(data.coverage,data.risk,label=labels[name],color=color,lw=2)
    benchmark=pd.read_csv(root/'evaluation/benchmark_per_window.csv');y=benchmark.MASE.to_numpy();n=len(y)
    coverage=np.arange(1,n+1)/n;ax.plot(coverage,np.cumsum(np.sort(y))/np.arange(1,n+1),'k:',label='Oracle (évaluation seulement)')
    ax.axhline(y.mean(),color='gray',ls='--',label='Sélection aléatoire attendue')
    ax.set(xlabel='Couverture acceptée',ylabel='Risque moyen réalisé (MASE)',title=f'Risque sélectif, {n} nouvelles sources / {verdicts["datasets"]} datasets')
    ax.grid(alpha=.2);ax.legend(fontsize=8);fig.tight_layout()
    fig.savefig(out/'task_risk_coverage.png',dpi=180);fig.savefig(out/'task_risk_coverage.pdf');plt.close(fig)
    fig,(left,right)=plt.subplots(1,2,figsize=(11,4.7))
    primary=metrics[(metrics.target=='MASE')&(metrics.dataset_id=='ALL')].set_index('method');reference=selection['best_SGA'];base=primary.loc[reference,'AURC']
    for name,color in zip(methods,colors):
        mean_cost=costs[costs.method==name].total_component_seconds.mean();gain=100*(base-primary.loc[name,'AURC'])/base
        left.scatter(mean_cost,gain,s=75,color=color,label=labels[name]);left.annotate(labels[name],(mean_cost,gain),xytext=(4,4),textcoords='offset points',fontsize=7)
    left.axhline(0,color='gray',lw=1);left.set(xlabel='Composants mesurés (s/fenêtre), démarrage amorti',ylabel='Réduction AURC vs SGA retenu (%)',title='Performance et coût : verdicts séparés');left.grid(alpha=.2)
    datasets=sorted(set(benchmark.dataset_id));candidate=selection['primary_candidate'];baseline=selection['primary_baseline'];gains=[]
    for ds in datasets:
        table=metrics[(metrics.target=='MASE')&(metrics.dataset_id==ds)].set_index('method')
        gains.append(100*(table.loc[baseline,'AURC']-table.loc[candidate,'AURC'])/table.loc[baseline,'AURC'])
    right.bar(np.arange(len(datasets)),gains,color=['#25804c' if v>0 else '#ae4a42' for v in gains]);right.axhline(0,color='gray',lw=1)
    right.set_xticks(np.arange(len(datasets)),[s.replace('monash_','').replace('_','\n') for s in datasets],fontsize=8)
    right.set(ylabel='Réduction AURC candidat vs passif retenu (%)',title='Direction au sein de chaque dataset');right.grid(axis='y',alpha=.2)
    fig.suptitle('Coûts reconstruits depuis composants partagés, pas des déploiements isolés chronométrés',fontsize=9)
    fig.tight_layout();fig.savefig(out/'task_risk_gain_and_cost.png',dpi=180);fig.savefig(out/'task_risk_gain_and_cost.pdf');plt.close(fig)
    fig,ax=plt.subplots(figsize=(6,5));maximum=0
    for name,label in [(selection['primary_candidate'],'Candidat calibré'),('sga_cal','SGA calibré'),('fpa_rq_full','Risque brut sous q50'),('mc_rq_full','MC indépendant brut')]:
        data=cal[cal.method==name]
        if len(data):
            ax.plot(data.mean_predicted,data.mean_observed,'o-',label=label);maximum=max(maximum,data.mean_predicted.max(),data.mean_observed.max())
    ax.plot([0,maximum],[0,maximum],'k:',label='Identité');ax.set(xlabel='MASE prédite moyenne',ylabel='MASE observée moyenne',title='Calibration descriptive — bins fixés sur entraînement');ax.legend(fontsize=8);ax.grid(alpha=.2)
    fig.tight_layout();fig.savefig(out/'task_risk_calibration.png',dpi=180);fig.savefig(out/'task_risk_calibration.pdf');plt.close(fig)
    save(out/'figure_receipt.json',dict(status='complete',source='finalized evaluation only',new_model_draws=0,figures=3,raw_losses_or_axes_truncated=False))
    print('SCIENTIFIC_FIGURES_COMPLETE',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);main(p.parse_args().root.resolve())
