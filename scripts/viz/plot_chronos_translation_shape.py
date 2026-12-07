"""Standalone scientific figures from finalized translation/shape review only."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from analyze_chronos_translation_shape import checked,windows,read,normalize,COORDS
from analyze_chronos_specialization import finalize


def main(root):
    review=root/'review';checked(review);out=root/'figures';out.mkdir(exist_ok=False)
    source=pd.read_csv(review/'per_source_methods.csv');panel=pd.read_csv(review/'panel_methods.csv')
    null=pd.read_csv(review/'null_quantiles_panel.csv');nullsource=pd.read_csv(review/'null_quantiles_by_source.csv')
    primary=source[(source.cohort=='P')&(source.support=='strict22')]
    ordered=['unchanged','AR','flexible','centered'];labels=['Sans translation','AR du contexte','Flexible R20 → P12','Centres hors bloc']
    colors=['#747474','#3a70a6','#b48a00','#b53e4d']
    fig,axes=plt.subplots(1,3,figsize=(15,4.8))
    for k,(column,title) in enumerate([('mean_response_MSE','Erreur sur le déplacement moyen'),
                                      ('greedy_ED_over_Traw','ED à la loi gloutonne / T brut'),
                                      ('B_over_Traw','Dépendance complète B / T brut')]):
        ax=axes[k]
        for i,method in enumerate(ordered):
            frame=primary[primary.method==method];p=panel[(panel.cohort=='P')&(panel.support=='strict22')&(panel.method==method)].iloc[0]
            values=np.sqrt(frame[column]) if k==0 else frame[column]*100
            center=np.sqrt(p[column]) if k==0 else p[column]*100
            ax.scatter(i+np.linspace(-.11,.11,len(frame)),values,color=colors[i],s=20,alpha=.7)
            ax.plot([i-.2,i+.2],[center,center],color='black',lw=2)
        if k:
            metric='center_greedy_ED' if k==1 else 'center_B'
            for offset,family,color in [(-.16,'pooled','#164d27'),(.16,'greedy','#6a4b83')]:
                f=null[(null.cohort=='P')&(null.support=='strict22')&(null.calibration=='common_law')&
                       (null.family==family)&(null.metric==metric)]
                if len(f):
                    p=f.iloc[0];ax.errorbar(3+offset,p['median']*100,
                        yerr=[[100*(p['median']-p.q025)],[100*(p.q975-p['median'])]],fmt='s',
                        color=color,capsize=4,ms=4,label='Nul ajusté '+family+' [2,5;97,5]%')
        ax.axhline(0,color='#aaaaaa',lw=.8);ax.set_xticks(range(4),labels,rotation=25,ha='right')
        ax.set_title(title,fontsize=11);ax.set_ylabel('IQR du contexte' if k==0 else 'Points de pourcentage de T brut')
        if k==1:ax.legend(fontsize=7)
    fig.suptitle('Chronos-T5-mini · q50 · b=0 · P12 rétrospectif · pas stricts 1–22\nPoints: séries; trait noir: moyenne équilibrée par dataset (racine de MSE à gauche)',fontsize=12)
    fig.tight_layout();fig.savefig(out/'translation_shape_main.png',dpi=180);fig.savefig(out/'translation_shape_main.pdf');plt.close(fig)
    # Every primary source is shown, including near-null and influential cases.
    cen=primary[primary.method=='centered'].sort_values(['dataset_id','series_id']);fig,ax=plt.subplots(figsize=(11,6))
    y=np.arange(len(cen))
    for j,(_,row) in enumerate(cen.iterrows()):
        ax.plot(row.B_over_Traw*100,j,'o',color='#b53e4d',label='Résidu observé' if j==0 else None)
        for off,family,color in [(-.13,'pooled','#164d27'),(.13,'greedy','#6a4b83')]:
            f=nullsource[(nullsource.cohort=='P')&(nullsource.window_id==row.window_id)&
                         (nullsource.support=='strict22')&(nullsource.calibration=='common_law')&
                         (nullsource.family==family)&(nullsource.metric=='center_B')].iloc[0]
            ax.plot([f.q025*100,f.q975*100],[j+off,j+off],color=color,lw=3,
                    label='Nul '+family+' [2,5;97,5]%' if j==0 else None)
    ax.set_yticks(y,[r.dataset_id.replace('monash_','')+' / '+r.series_id for _,r in cen.iterrows()]);ax.invert_yaxis()
    ax.axvline(0,color='grey',lw=.7);ax.set_xlabel('B recentré / T brut, points de pourcentage')
    ax.set_title('Toutes les 12 séries : résidu face au bruit de centrage N=32/token/bloc')
    ax.legend(fontsize=8);fig.tight_layout();fig.savefig(out/'residual_vs_null_all_sources.png',dpi=180);plt.close(fig)
    # Global moment diagnostics, retaining signed independent-block products.
    mo=pd.read_csv(review/'per_source_moment_diagnostics.csv');mo=mo[(mo.cohort=='P')&(mo.support=='strict22')].sort_values(['dataset_id','series_id'])
    fig,axes=plt.subplots(1,2,figsize=(13,5))
    for ax,col,title in zip(axes,['variance_cross_normalized','covariance_cross_normalized'],
                            ['Contraste de variance, produit entre blocs','Contraste de covariance temporelle, produit entre blocs']):
        ax.axhline(0,color='grey',lw=.7);ax.scatter(range(len(mo)),mo[col],color='#b53e4d')
        for j,(_,row) in enumerate(mo.iterrows()):
            f=nullsource[(nullsource.cohort=='P')&(nullsource.window_id==row.window_id)&(nullsource.support=='strict22')&
                (nullsource.calibration=='common_law')&(nullsource.family=='pooled')&(nullsource.metric==col)].iloc[0]
            ax.plot([j,j],[f.q025,f.q975],color='#164d27',lw=2)
        ax.set_xticks(range(len(mo)),mo.series_id,rotation=75);ax.set_title(title,fontsize=10)
        ax.set_ylabel('Rapport descriptif normalisé; valeurs signées')
    fig.suptitle('Écarts à la branche gloutonne; vert: nul empirique poolé, N=32 et mêmes poids q50')
    fig.tight_layout();fig.savefig(out/'dispersion_covariance_all_sources.png',dpi=180);plt.close(fig)
    # Prospectively specified London audit. Token2078 is named by the request,
    # not selected because the newly measured residual looked favorable.
    wid='66d4c85877b852409ada5f3729c51c4cc1016152a3e96aa8fa6678147871dbe4'
    d=root/'analysis_P'/wid
    if d.exists():
        with np.load(d/'strict22_dispersion_covariance.npz') as data:
            var=data['variance'];tokens=data['tokens'];q=data['q']
        fig,axes=plt.subplots(1,2,figsize=(11,4))
        for b in (0,1):
            axes[0].plot(np.arange(1,23),q@var[b],label='Variance q-pondérée bloc '+str(b))
            if 2078 in tokens:
                i=int(np.flatnonzero(tokens==2078)[0]);axes[1].plot(np.arange(1,23),var[b,i],label='2078 bloc '+str(b))
        for ax in axes:ax.set_xlabel('Pas strictement post-fork');ax.set_ylabel('Variance / IQR contexte²');ax.legend(fontsize=8)
        axes[0].set_title('London T000624 — tous les tokens inclus');axes[1].set_title('Token2078 — diagnostic ciblé demandé')
        fig.tight_layout();fig.savefig(out/'london_T000624_block_audit.png',dpi=180);plt.close(fig)
        run,w=next((run,w) for run,w in windows('P') if w['window_id']==wid)
        t,p,decoded,paths,context,g,labs,receipt=read('P',run,w)
        z=normalize(paths,context,w['context_iqr'],COORDS['strict22'])
        if 2078 in t:
            i=int(np.flatnonzero(t==2078)[0]);fig,axes=plt.subplots(1,2,figsize=(11,4))
            for b,ax in enumerate(axes):
                for path in z[b,i]:ax.plot(np.arange(1,23),path,color='#b53e4d',alpha=.25,lw=.6)
                ax.plot(np.arange(1,23),z[b,i].mean(0),color='#b53e4d',lw=2,label='2078 moyenne')
                ax.plot(np.arange(1,23),z[b,g].mean(0),color='black',lw=2,label='glouton moyenne')
                ax.set_title('Bloc '+str(b)+' — tous les '+str(z.shape[2])+' chemins/token')
                ax.set_xlabel('Pas strictement post-fork');ax.set_ylabel('(Valeur − dernier contexte) / IQR');ax.legend(fontsize=8)
            fig.suptitle('London T000624 · token2078 · q50='+format(p[i],'.5g')+' · IQR='+format(w['context_iqr'],'.6g'))
            fig.tight_layout();fig.savefig(out/'london_token2078_all_saved_paths.png',dpi=180);plt.close(fig)
    power=pd.read_csv(review/'synthetic_typeI_power.csv')
    if len(power):
        fig,ax=plt.subplots(figsize=(10,4));p=power[(power.support=='strict22')&(power.transformation=='center')]
        names=[r.family+' / '+str(r.amplitude) for _,r in p.iterrows()]
        ax.errorbar(range(len(p)),p.rate,yerr=[p.rate-p.Wilson_low,p.Wilson_high-p.rate],fmt='o',capsize=4)
        ax.axhline(.025,color='grey',ls='--',label='Queue nulle nominale 2,5%');ax.set_ylim(-.02,1.02)
        ax.set_xticks(range(len(p)),names,rotation=25,ha='right');ax.set_ylabel('Fréquence de dépassement du quantile nul 97,5%')
        ax.set_title('Scénarios synthétiques fixés; même q50 et N=32 que la première fenêtre P12');ax.legend(fontsize=8)
        fig.tight_layout();fig.savefig(out/'known_model_typeI_power.png',dpi=180);plt.close(fig)
    finalize(out);print('FIGURES_COMPLETE',out,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    main(p.parse_args().root.resolve())
