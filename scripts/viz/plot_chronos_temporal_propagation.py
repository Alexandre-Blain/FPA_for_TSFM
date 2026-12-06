"""Export identical-convention saved-path profiles, including negative cases."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from benchmark_chronos_methodological import load,save,digest,csv
from review_chronos_temporal_propagation import verify
from results_io import publish_directory


def main(args):
    data=Path(args.data);review=Path(args.review);out=Path(args.output)
    if out.exists():raise FileExistsError(out)
    verify(data);verify(review)
    pending=out.with_name(out.name+'.pending');pending.mkdir(exist_ok=False)
    rows=pd.read_csv(data/'candidate_blocks.csv');ix=pd.read_csv(data/'profile_index.csv')
    decisions=pd.read_csv(review/'selected_source_decisions.csv');mean_index=pd.read_csv(review/'mean_ci_index.csv')
    with np.load(data/'profiles.npz',allow_pickle=False) as archive:profiles=archive['profiles'].astype(float)
    with np.load(review/'selected_mean_profiles.npz',allow_pickle=False) as archive:intervals=archive['profiles']
    examples=[]
    # All five maxima are shown irrespective of validation outcome.
    for ds,g in decisions.groupby('dataset_id',sort=True):
        s=g.sort_values(['discovery_min3_ed','window_id'],ascending=[False,True]).iloc[0]
        examples.append(dict(window_id=s.window_id,dataset_id=ds,series_id=s.series_id,b=int(s.b),token=int(s.token),
            selection='largest block0 min3 ED within dataset; all five shown',selected=True))
    # Negative examples chosen solely on discovery persistent discrepancy.
    negatives=rows[rows.block.eq(0)&rows.b.eq(0)].sort_values(['fixed22_persistent_ed','window_id','token'])
    used_datasets=set()
    for s in negatives.itertuples():
        if s.dataset_id in used_datasets:continue
        examples.append(dict(window_id=s.window_id,dataset_id=s.dataset_id,series_id=s.series_id,b=int(s.b),token=int(s.token),
            selection='smallest block0 persistent ED at b0, first two distinct datasets; illustrative compatible laws, not equivalence',selected=False))
        used_datasets.add(s.dataset_id)
        if len(used_datasets)==2:break
    # A supported reversal may be illustrated post hoc, with selection disclosed.
    reversals=decisions[decisions.reject_reversal.astype(bool)].sort_values(['discovery_min3_ed','window_id'],ascending=[False,True])
    if len(reversals):
        s=reversals.iloc[0]
        if not any((e['window_id'],e['b'],e['token'])==(s.window_id,s.b,s.token) for e in examples):
            examples.append(dict(window_id=s.window_id,dataset_id=s.dataset_id,series_id=s.series_id,b=int(s.b),token=int(s.token),
                selection='post-hoc illustration among multiplicity-adjusted secondary reversal rejections; no new validation claim',selected=True))
    colors=['#2166ac','#b2182b'];x=np.arange(1,23)
    effect_rows=[]
    with PdfPages(pending/'temporal_examples.pdf') as pdf:
        for number,e in enumerate(examples):
            mask=ix.window_id.eq(e['window_id'])&ix.b.eq(e['b'])&ix.token.eq(e['token'])
            if mask.sum()!=1:raise ValueError('Example identity mismatch')
            p=profiles[np.flatnonzero(mask)[0],:,:22,:]
            candidate=rows[rows.window_id.eq(e['window_id'])&rows.b.eq(e['b'])&rows.token.eq(e['token'])].set_index('block')
            fig,axes=plt.subplots(1,2,figsize=(11,3.8),layout='constrained')
            ci=None
            if e['selected']:
                mi=mean_index.window_id.eq(e['window_id'])&mean_index.b.eq(e['b'])&mean_index.token.eq(e['token'])
                if mi.sum()!=1:raise ValueError('Selected bootstrap identity mismatch')
                ci=intervals[np.flatnonzero(mi)[0]]
            for block,color in enumerate(colors):
                label=f'block {block}'
                axes[0].plot(x,p[block,:,0],color=color,label=label)
                axes[0].plot(x,p[block,:,7],color=color,ls=':',alpha=.65,label=f'null {block}')
                if ci is not None:axes[0].fill_between(x,ci[block,:,1],ci[block,:,2],color=color,alpha=.12)
                for col,style,name in [(1,'-','A vs G'),(2,'--','A vs G+J'),(3,'-.','A vs AR1'),(4,':','G vs N')]:
                    axes[1].plot(x,p[block,:,col],color=color,ls=style,lw=1.3,alpha=.9,label=f'{name}, {block}')
                d=candidate.loc[block]
                effect_rows.append({**e,'block':block,'q50':d.q50,'prefix_probability':d.prefix_probability,'joint_prefix_token_probability':d.joint_prefix_token_probability,
                    'J_raw':d.J_raw,'J_iqr':d.J_iqr,'phi':d.phi,**{k:d[k] for k in candidate.columns if k.startswith(('fixed22_','early8_','late8_','full_','final8_'))}})
            d=candidate.loc[0]
            axes[0].axhline(d.J_iqr,color='black',ls='--',lw=1,label='persistent J')
            axes[0].plot(x,d.J_iqr*d.phi**x,color='black',ls='-.',lw=1,label='context AR1')
            axes[0].axhline(0,color='grey',lw=.6)
            axes[0].set_ylabel('Signed mean response / context IQR')
            axes[1].set_ylabel('Marginal W1 / context IQR')
            for ax in axes:
                ax.set_xlabel('Relative horizon h-b (forced coordinate excluded)');ax.set_xlim(1,22);ax.grid(alpha=.15)
                ax.legend(fontsize=6,ncol=2)
            title=f"{e['dataset_id'].replace('monash_','')} / {e['series_id']}, b={e['b']}, a={e['token']}; q50={d.q50:.3g}, J/IQR={d.J_iqr:.3g}"
            fig.suptitle(title,fontsize=10)
            pdf.savefig(fig);fig.savefig(pending/f'example_{number+1:02d}.png',dpi=135);plt.close(fig)
    csv(pending/'example_effects.csv',effect_rows);csv(pending/'example_selection.csv',examples)
    # One point per original series: avoids displaying correlated branches as IDs.
    fig,axes=plt.subplots(1,2,figsize=(10,4),layout='constrained')
    for ds,g in decisions.groupby('dataset_id',sort=True):
        e0=np.min(g[[f'fixed22_{m}_ed_block0' for m in ('greedy','persistent','ar1')]].to_numpy(),axis=1)-g.fixed22_null_ed_block0
        e1=np.min(g[[f'fixed22_{m}_ed_block1' for m in ('greedy','persistent','ar1')]].to_numpy(),axis=1)-g.fixed22_null_ed_block1
        axes[0].scatter(e0,e1,s=10,alpha=.65,label=ds.replace('monash_',''))
    limits=[min(axes[0].get_xlim()[0],axes[0].get_ylim()[0]),max(axes[0].get_xlim()[1],axes[0].get_ylim()[1])]
    axes[0].plot(limits,limits,color='grey',lw=.7);axes[0].axhline(0,color='grey',lw=.5);axes[0].axvline(0,color='grey',lw=.5)
    axes[0].set_xlabel('Selected min3 ED - null ED, block 0 / IQR');axes[0].set_ylabel('Same descriptive contrast, block 1 / IQR');axes[0].legend(fontsize=6)
    counts=pd.read_csv(review/'selected_dataset_tests.csv');positions=np.arange(len(counts));width=.36
    axes[1].bar(positions-width/2,counts.ED_IUT_rejections,width,label='ED primary');axes[1].bar(positions+width/2,counts.W1_IUT_rejections,width,label='W1 secondary')
    axes[1].set_xticks(positions,[s.replace('monash_','').replace('_','\n') for s in counts.dataset_id],fontsize=7)
    axes[1].set_ylabel('Selected sources rejecting all three laws (Holm320)');axes[1].legend(fontsize=7)
    fig.savefig(pending/'replication_and_dataset.png',dpi=150);fig.savefig(pending/'replication_and_dataset.pdf');plt.close(fig)
    save(pending/'manifest.json',dict(status='complete',examples=len(examples),data_complete_sha256=digest(data/'complete.json'),review_complete_sha256=digest(review/'complete.json'),
        source_sha256=digest(Path(__file__)),conventions='IQR normalized, relative1..22, identical color/styles, independent G/A blocks; ONE N shared; selected mean 499 whole-path percentile pointwise CIs, not simultaneous; unselected controls lack CIs',
        no_equivalence_claim=True,new_model_draws=0))
    save(pending/'complete.json',dict(status='complete',files={p.relative_to(pending).as_posix():digest(p) for p in pending.rglob('*') if p.is_file()}));publish_directory(pending,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',required=True);p.add_argument('--review',required=True);p.add_argument('--output',required=True)
    main(p.parse_args())
