"""Independent coverage, parity, redundancy, per-source and cost review."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from benchmark_chronos_methodological import load,save,digest
from analyze_chronos_layer_replay import verify,LAYERS
from analyze_chronos_whitebox_topology import rank_correlation
from chronos_whitebox_topology import pair_distances
from results_io import publish_directory


def main(args):
    begin=time.perf_counter();root=Path(args.root).resolve();data=root/'analysis_v1';verify(data)
    out=root/'review_v1';pending=root/'review_v1.pending';pending.mkdir()
    frame=pd.read_csv(data/'candidates.csv');prediction=pd.read_csv(data/'predictions.csv')
    source=pd.read_csv(data/'source_metrics.csv');summary=pd.read_csv(data/'summary.csv');ds=pd.read_csv(data/'per_dataset.csv')
    tables=[];gate=[];coverage=[];noise=[];quant=[];parity_rows=[]
    queries=load(root/'preflight/queries.json');capture=verify(root/'capture')
    for wid,value in capture['window_markers'].items():
        path=root/'capture'/wid;verify(path);assert digest(path/'complete.json')==value
        q=[q for q in queries if q['window_id']==wid]
        for check in load(path/'checks.json'):parity_rows.append(dict(window_id=wid,**check))
        with np.load(path/'hidden_states.npz') as z:
            for f in q:
                tokens=f['selected_tokens'];b=f['b'];n=np.asarray(tokens,float)
                xvar=abs(np.subtract.outer(n,n));indices=np.triu_indices(5,1)
                for t in tokens:np.testing.assert_array_equal(z[f'b{b}_t{t}_decoder_ids'],[0,*f['prefix'],t])
                for index,layer in enumerate(LAYERS):
                    x=np.array([z[f'b{b}_t{t}_final'][-1] if layer=='final' else z[f'b{b}_t{t}_blocks'][index,-1] for t in tokens],float)
                    fit=np.c_[np.ones(5),n-n[0]];res=x-fit@np.linalg.lstsq(fit,x,rcond=None)[0]
                    quant.append(dict(window_id=wid,dataset_id=f['dataset_id'],b=b,layer=layer,
                        numeric_pair_rank=rank_correlation(pair_distances(x)[indices],xvar[indices]),
                        in_cloud_numeric_R2=float(1-np.sum(res**2)/np.sum((x-x.mean(0))**2))))
    for pool,f in frame.groupby('pool',sort=False):
        for (wid,b),cell in f.groupby(['window_id','b']):
            coverage.append(dict(pool=pool,window_id=wid,b=int(b),labeled_alternatives=len(cell),
                min_q50=float(cell.q50.min()),max_q50=float(cell.q50.max()),q_ge05=int((cell.q50>=.05).sum()),
                deliberate_extremes=int(cell.deliberate_extreme.sum()),influential_count=int(cell.is_influential.sum())))
            for target in ['D','R_persistent','R_ar1','importance']:
                noise.append(dict(pool=pool,window_id=wid,b=int(b),target=target,
                    block_rank=rank_correlation(cell[target+'_block0'],cell[target+'_block1']),
                    block_RMSE=float(np.sqrt(np.mean((cell[target+'_block0']-cell[target+'_block1'])**2)))))
        for scheme in ['source','dataset']:
            for target in ['D','R_persistent','R_ar1','importance']:
                s=source.query('pool==@pool and scheme==@scheme and target==@target')
                baseline=s.query('method=="Numeric_G1"').set_index('window_id')
                for method in ['G0','G1','Numeric',*['G2_'+l for l in [*LAYERS,'multi']],*['MST_'+l for l in [*LAYERS,'multi']]]:
                    m=s.query('method==@method').set_index('window_id')
                    delta=m.regret-baseline.regret
                    for wid in m.index:
                        tables.append(dict(pool=pool,scheme=scheme,target=target,method=method,window_id=wid,
                            dataset_id=m.loc[wid].dataset_id,series_id=m.loc[wid].series_id,
                            rmse=float(np.sqrt(m.loc[wid].mse)),baseline_rmse=float(np.sqrt(baseline.loc[wid].mse)),
                            regret=float(m.loc[wid].regret),baseline_regret=float(baseline.loc[wid].regret),
                            regret_difference=float(delta.loc[wid]),spearman=float(m.loc[wid].spearman)))
                    d=ds.query('pool==@pool and scheme==@scheme and target==@target')
                    ref=d.query('method=="Numeric_G1"').set_index('dataset_id')
                    met=d.query('method==@method').set_index('dataset_id');ratio=met.rmse/ref.rmse
                    gate.append(dict(pool=pool,scheme=scheme,target=target,method=method,
                        datasets_at_least10pct_RMSE_gain=int((ratio<=.9).sum()),
                        source_regret_wins=int((delta < -1e-12).sum()),source_regret_ties=int((abs(delta)<=1e-12).sum()),
                        source_regret_losses=int((delta>1e-12).sum()),
                        gate_pass=bool((ratio<=.9).sum()>=3)))
    # T0 is an exact alias of MST, with no duplicate columns or extra fitting.
    keys=['pool','scheme','target','window_id','b','token','layer']
    t=prediction[prediction.method.str.startswith('T0_')].copy();t['layer']=t.method.str[3:]
    m=prediction[prediction.method.str.startswith('MST_')].copy();m['layer']=m.method.str[4:]
    merged=t.merge(m,on=keys,validate='one_to_one',suffixes=('_t','_m'))
    maximum=float(abs(merged.prediction_t-merged.prediction_m).max());assert maximum==0
    gate=pd.DataFrame(gate)
    assert not gate.query("pool=='all' and scheme=='dataset' and target=='D' and method.str.startswith('G2_')",engine='python').gate_pass.any()
    for name,value in [('per_source_effects',pd.DataFrame(tables)),('gates',gate),('coverage',pd.DataFrame(coverage)),
                       ('target_noise',pd.DataFrame(noise)),('quantization',pd.DataFrame(quant)),('parity',pd.DataFrame(parity_rows))]:
        value.to_csv(pending/(name+'.csv'),index=False)
    # Descriptive resampling of fixed cross-validated source score pairs only.
    # Fits and N20 target uncertainty are held fixed; this is not a significance test.
    rng=np.random.default_rng(2026120409);stability=[]
    effects=pd.DataFrame(tables)
    for (pool,scheme),g in effects.query("target=='D' and method=='G2_multi'").groupby(['pool','scheme']):
        values=g.regret_difference.to_numpy();ix=rng.integers(len(values),size=(1999,len(values)))
        lo,hi=np.quantile(values[ix].mean(1),[.025,.975])
        stability.append(dict(pool=pool,scheme=scheme,method='G2_multi',mean_regret_difference=float(values.mean()),
            descriptive_resampling_025=float(lo),descriptive_resampling_975=float(hi),
            units='8 source score pairs; fits and noisy N20 targets fixed; no calibrated coverage or confirmatory inference'))
    pd.DataFrame(stability).to_csv(pending/'descriptive_source_resampling.csv',index=False)
    receipts=[load(p) for p in (root/'attempts').glob('model_*.json')];assert len(receipts)==1 and receipts[0]['status']=='complete'
    costs=pd.read_csv(data/'costs.csv').query('pool=="all"').copy()
    costs['estimated_acquire_and_describe_seconds']=costs.model_load_amortized+costs.encoder_tokenization_seconds+costs.prefix_seconds+costs.candidate_capture_seconds+costs.feature_seconds
    costs.to_csv(pending/'selection_costs.csv',index=False)
    save(pending/'decision.json',dict(status='complete',decision='C',
        rationale='No layer or predefined multilayer summary meets the continuous incremental gate; rare-extreme/split dependence and numerical controls explain the favorable selection signals. Stop this branch for now.',
        qualification='Selected early layers have favorable full-pool point estimates; retain them, but no general or independently confirmed selection advantage.',
        T0_MST_max_prediction_difference=maximum,parity_checks=len(parity_rows),
        model_process_seconds=receipts[0]['wall_seconds'],model_ceiling_seconds=300,new_sampled_paths=0,
        max_parity_abs_error=max(r['max_abs_error'] for r in parity_rows),combined_tolerance='atol3e-5 plus rtol3e-5, not a pure absolute3e-5 bound',
        no_further_model_inference=True,elapsed_seconds=time.perf_counter()-begin,utc=datetime.now(timezone.utc).isoformat()))
    plot(summary,pd.DataFrame(tables),pending)
    save(pending/'complete.json',dict(status='complete',files_sha256={p.name:digest(p) for p in pending.iterdir() if p.is_file()}))
    publish_directory(pending,out)


def plot(summary,effects,out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    methods=['G0','Numeric','Numeric_G1','G2_block0','G2_block1','G2_block2','G2_block3','G2_final','G2_multi','MST_multi']
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    labels=['Gray','Numeric','Num+G1','Block0','Block1','Block2','Block3','Final','Multilayer','Multi+MST']
    for ax,pool,title in [(axes[0,0],'all','Full labeled pool:96 alternatives'),(axes[0,1],'without_all_extremes','Probability-ranked pool:72 alternatives')]:
        for scheme,marker in [('source','o'),('dataset','s')]:
            s=summary.query('pool==@pool and target=="D" and scheme==@scheme').set_index('method').loc[methods]
            ax.plot(range(len(methods)),s.rmse,marker=marker,label='Hold out '+scheme)
        ax.set(xticks=range(len(methods)),xticklabels=labels,ylabel='Consequence RMSE / IQR',title=title)
        ax.tick_params(axis='x',rotation=40,labelsize=8);ax.legend(fontsize=8)
    for scheme,marker in [('source','o'),('dataset','s')]:
        for method,color in [('Numeric_G1','#497b99'),('G2_block0','#ce8545'),('G2_multi','#5e9465')]:
            values=[]
            for pool in ['all','without_influential','without_all_extremes']:
                values.append(summary.query('pool==@pool and scheme==@scheme and target=="D" and method==@method').iloc[0].regret)
            axes[1,0].plot(range(3),values,marker=marker,color=color,ls='-' if scheme=='source' else '--',label=method+' / '+scheme)
    axes[1,0].set(xticks=range(3),xticklabels=['All','Drop one extreme','Drop all extremes'],ylabel='Within-prefix top-1 regret / IQR',title='Selection effect depends on pool and split')
    axes[1,0].legend(fontsize=7)
    e=effects.query('pool=="all" and scheme=="source" and target=="D" and method=="G2_multi"').sort_values('series_id')
    axes[1,1].barh(e.series_id,-e.regret_difference,color=['#497b99' if x<=0 else '#ce8545' for x in e.regret_difference])
    axes[1,1].axvline(0,color='black',lw=.8);axes[1,1].set(xlabel='Numeric+G1 regret minus multilayer regret / IQR',title='All eight sources retained')
    fig.suptitle('Bounded Chronos layer replay: exploratory evidence supports decision C',fontsize=12)
    fig.savefig(out/'layer_replay_controls.png',dpi=180)
    with PdfPages(out/'layer_replay_controls.pdf') as pdf:pdf.savefig(fig)
    plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
