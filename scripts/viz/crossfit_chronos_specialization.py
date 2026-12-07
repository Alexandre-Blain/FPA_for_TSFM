"""Match every candidate/oracle to the same held-out within-block U estimator."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from analyze_chronos_specialization import (load,save,sha,csv,finalize,finalized_contexts,FIXED,ORACLES,SUPPORTS,balanced)
from chronos_numerical_partitions import partition,score
from results_io import publish_directory


def main(args):
    source=Path(args.analysis).resolve();out=Path(args.output).resolve()
    if out.exists():raise FileExistsError(out)
    pending=Path(str(out)+'.pending');pending.mkdir(parents=True,exist_ok=False);rows=[]
    for d in finalized_contexts(source):
        meta=load(d/'metadata.json');t=np.array(meta['tokens'],int);q=np.array(meta['q']);v=np.array(meta['values']);g=meta['greedy'];common={k:meta[k] for k in ('cohort','dataset_id','series_id','window_id')}
        for support in SUPPORTS:
            mats={}
            for block in (0,1):
                with np.load(d/'matrices'/f'{support}_U{block}.npz') as f:mats[block]=f['matrix']
            for k in (3,5,9,17):
                for direction in (0,1):
                    evaluation=mats[1-direction];top=partition('prob_top',t,q,v,k,greedy=g);baseline=score(evaluation,q,top)
                    candidate=partition('numeric_quantile',t,q,v,k,greedy=g);practical=score(evaluation,q,candidate)
                    for policy in FIXED+['random_groups','random_singletons']+ORACLES:
                        for rep in range(16) if policy.startswith('random') else [0]:
                            lab=partition(policy,t,q,v,k,greedy=g,seed=2026120609+rep,matrix=mats[direction] if policy in ORACLES else None);result=score(evaluation,q,lab)
                            rows.append(dict(common,support=support,K=k,policy=policy,random_rep=rep,training_block=direction,evaluation_block=1-direction,
                                **result,delta_vs_top=result['B_group_over_T']-baseline['B_group_over_T'],delta_vs_quantile=result['B_group_over_T']-practical['B_group_over_T'],
                                scope='All methods evaluated on identical U block;oracles trained on other original block;directions paired not independent sources'))
    frame=pd.DataFrame(rows);frame.to_csv(pending/'crossfit_per_direction.csv',index=False,lineterminator='\n')
    cols=['cohort','dataset_id','series_id','window_id','support','K','policy'];metrics=['B_group','B_full','T','B_group_over_T','B_full_over_T','loss_over_T','delta_vs_top','delta_vs_quantile'];source_rows=frame.groupby(cols)[metrics].mean().reset_index();source_rows.to_csv(pending/'crossfit_per_source.csv',index=False,lineterminator='\n');summary=[]
    for keys,f in source_rows.groupby(['cohort','support','K','policy']):
        row=dict(zip(['cohort','support','K','policy'],keys));row.update({m:balanced(f,m) for m in metrics});row['panel_retention']=row['B_group_over_T']/row['B_full_over_T'] if abs(row['B_full_over_T'])>1e-12 else np.nan;row['sources']=len(f)
        if keys[1]=='strict22' and keys[2]==9 and min(f.groupby('dataset_id').size())>=2:
            rng=np.random.default_rng(2026120616);draws=[]
            for _ in range(1999):draws.append(np.mean([rng.choice(g.delta_vs_quantile.to_numpy(),len(g),replace=True).mean() for _,g in f.groupby('dataset_id')]))
            row['delta_vs_quantile_source_CI95_low'],row['delta_vs_quantile_source_CI95_high']=np.quantile(draws,[.025,.975])
        summary.append(row)
    panel=pd.DataFrame(summary);panel.to_csv(pending/'matched_estimator_panel_summary.csv',index=False,lineterminator='\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    cohorts=list(panel.cohort.unique());fig,axs=plt.subplots(1,len(cohorts),figsize=(6*len(cohorts),4),squeeze=False)
    for ax,cohort in zip(axs.ravel(),cohorts):
        for policy in FIXED+['random_groups','random_singletons']+ORACLES:
            f=panel[(panel.cohort==cohort)&(panel.support=='strict22')&(panel.policy==policy)];ax.plot(f.K,100*f.panel_retention,marker='o',label=policy)
        ax.set(xlabel='Groups K',ylabel='Panel retained energy dependence (%)',title=cohort+':same held-out U for every policy');ax.legend(fontsize=6)
    fig.tight_layout();fig.savefig(pending/'matched_quality_vs_K.png',dpi=180);fig.savefig(pending/'matched_quality_vs_K.pdf');plt.close(fig)
    save(pending/'provenance.json',dict(input_complete_sha256=sha(source/'complete.json'),source_sha256=sha(Path(__file__)),scope='Fixed-policy and draw-crossfit oracle estimators matched exactly. Primary cheap-policy cross01 estimates remain separate;no same-draw oracle gain claimed.'))
    finalize(pending);publish_directory(pending,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--analysis',required=True);p.add_argument('--output',required=True);main(p.parse_args())
