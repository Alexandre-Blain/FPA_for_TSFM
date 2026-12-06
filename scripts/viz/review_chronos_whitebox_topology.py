"""Independent diagnostics, direct selectors, stability and costs on saved states."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from benchmark_chronos_methodological import load,save,digest
from analyze_chronos_whitebox_topology import rank_correlation
from chronos_whitebox_topology import cloud_descriptors,pair_distances,rips_barcodes
from results_io import publish_directory


def verify(directory):
    marker=load(directory/'complete.json')
    assert marker['status']=='complete'
    for name,value in marker['files_sha256'].items():
        assert digest(directory/name)==value,(directory,name)


def main(args):
    begin=time.perf_counter();root=Path(args.root).resolve();data=root/'saved_state_v1'
    verify(data);out=root/'review_v1';pending=root/'review_v1.pending'
    if out.exists() or pending.exists():raise ValueError('New output required')
    pending.mkdir()
    f=pd.read_csv(data/'candidates.csv');clouds=pd.read_csv(data/'clouds.csv')
    old=ROOT/'result/methodological_sprint_20261203/whitebox_v1';verify(old)
    manifest=load(old/'manifest.json');prefixes=load(old/'candidate_prefixes.json')
    arch=load(Path(load(ROOT/'result/incremental_campaign_20261126T132759Z/model_cache.json')['snapshot'])/'config.json')
    original=load(data/'manifest.json')['capture_manifest']
    capture_cost={r['window_id']:r['encoder_seconds']+r['all_candidate_query_seconds'] for r in original['sources']}
    selected=[];costs=[];dependence=[];stability=[];noise=[]
    with np.load(old/'local_states_and_logits.npz') as z:
        for wid,source in f.groupby('window_id',sort=True):
            source=source.sort_values(['b','token']).reset_index(drop=True)
            # Replay original selection rules on their original full-suffix target.
            prior=[r for r in prefixes if r['window_id']==wid]
            jump=max(prior,key=lambda r:(r['gray_mass_jump'],-r['b'],-r['token']))
            white=max(prior,key=lambda r:(r['whitebox_score'],-r['b'],-r['token']))
            full_cost=float(source.alt_seconds_block1.sum()+source.groupby('b').ref_seconds_block1.first().sum())
            costs.append(dict(window_id=wid,dataset_id=source.iloc[0].dataset_id,
                              capture_seconds=capture_cost[wid],all_candidate_N20_seconds=full_cost,
                              old_jump_b=jump['b'],old_jump_token=jump['token'],
                              old_white_b=white['b'],old_white_token=white['token'],
                              old_same_choice=(jump['b'],jump['token'])==(white['b'],white['token'])))
            for target in ('D','R_persistent','R_ar1','importance'):
                y=source[target+'_block1'].to_numpy()
                proxy={'jump':source.J_IQR.to_numpy(),'hidden_l2':source.hidden_l2.to_numpy(),
                       'cosine':source.hidden_cosine.to_numpy(),'nearest_neighbor':source.neighbor_1.to_numpy(),
                       'mst_total':source.h0_delete_total.to_numpy(),'next_w1':source.next_w1.to_numpy(),
                       'probability':source.mass.to_numpy()}
                for method,score in proxy.items():
                    # Preserve both conditional and probability-weighted ranking.
                    if target=='importance' and method!='probability':score=score*source.mass.to_numpy()
                    i=int(np.argmax(score));r=source.iloc[i]
                    overhead=capture_cost[wid] if method not in ('jump','probability') else 0.
                    selected.append(dict(window_id=wid,dataset_id=r.dataset_id,target=target,method=method,
                         b=int(r.b),token=int(r.token),q50=float(r.q50),mass=float(r.mass),
                         retrieved=float(y[i]),oracle=float(y.max()),regret=float(y.max()-y[i]),
                         expected_uniform_retrieved=float(y.mean()),selector_seconds=overhead,
                         composed_selected_N20_seconds=overhead+r.alt_seconds_block1+r.ref_seconds_block1,
                         all_candidate_N20_seconds=full_cost,
                         limitation='composed archived CPU costs; no runtime-matched prospective reference'))
            for b,group in source.groupby('b',sort=True):
                # The exact five saved states, including the greedy reference.
                tag=f'{wid}_b{b}_t'
                tokens=[int(k[len(tag):].split('_')[0]) for k in z.files if k.startswith(tag) and k.endswith('_hidden')]
                greedy=next(t for t in tokens if t not in set(group.token))
                tokens=sorted(tokens);gi=tokens.index(greedy)
                x=np.array([z[f'{tag}{t}_hidden'] for t in tokens],float)
                normed=x/np.linalg.norm(x,axis=1)[:,None]
                normalized,details=cloud_descriptors(normed,gi)
                raw,raw_details=cloud_descriptors(x,gi)
                dist=pair_distances(x);indices=np.triu_indices(5,1)
                numeric=abs(np.subtract.outer(tokens,tokens))
                coefficient=np.linalg.lstsq(np.c_[np.ones(5),np.asarray(tokens)-greedy],x,rcond=None)[0]
                residual=x-np.c_[np.ones(5),np.asarray(tokens)-greedy]@coefficient
                fit_r2=1.-np.sum(residual**2)/np.sum((x-x.mean(0))**2)
                dependence.append(dict(window_id=wid,b=int(b),hidden_vs_numeric_pair_rank=rank_correlation(dist[indices],numeric[indices]),
                    in_cloud_linear_numeric_state_R2=float(fit_r2),unit_norm_H1_bars=len(details['h1']),
                    raw_H1_bars=len(raw_details['h1']),
                    null_W1=float(pd.read_csv(data/'nulls.csv').query('window_id==@wid and b==@b').iloc[0].null_W1)))
                for removed in range(5):
                    if removed==gi:continue  # reference must remain available
                    keep=[i for i in range(5) if i!=removed]
                    sub,sub_details=cloud_descriptors(x[keep],keep.index(gi))
                    alternatives=[i for i in keep if i!=gi]
                    for feature in ('neighbor_1','h0_delete_total','h0_delete_max','h1_delete_total'):
                        original_scores=[raw[i][feature] for i in alternatives]
                        reduced_scores=[sub[keep.index(i)][feature] for i in alternatives]
                        stability.append(dict(window_id=wid,b=int(b),removed_token=tokens[removed],feature=feature,
                            rank_agreement=rank_correlation(original_scores,reduced_scores),
                            same_argmax=int(np.argmax(original_scores))==int(np.argmax(reduced_scores)),
                            subset_h1_bars=len(sub_details['h1']),
                            cardinality='5 to 4, then candidate deletion 4 to 3; same surviving alternatives'))
            for target in ('D','R_persistent','R_ar1','importance'):
                noise.append(dict(window_id=wid,target=target,
                     block_rank=rank_correlation(source[target+'_block0'],source[target+'_block1']),
                     block_RMSE=float(np.sqrt(np.mean((source[target+'_block0']-source[target+'_block1'])**2)))))
    selectors=pd.DataFrame(selected);costs=pd.DataFrame(costs);dep=pd.DataFrame(dependence);stab=pd.DataFrame(stability)
    selector_summary=selectors.groupby(['target','method']).agg(retrieved=('retrieved','mean'),regret=('regret','mean'),
        uniform_retrieved=('expected_uniform_retrieved','mean'),selector_seconds=('selector_seconds','mean'),
        composed_selected_N20_seconds=('composed_selected_N20_seconds','mean')).reset_index()
    for name,table in [('direct_selectors',selectors),('direct_selector_summary',selector_summary),('costs',costs),
                       ('quantization_and_scale',dep),('subsampling_stability',stab),('target_noise',pd.DataFrame(noise))]:
        table.to_csv(pending/(name+'.csv'),index=False)
    # H1 descriptors are all zero, so adding them must leave every prediction identical.
    pred=pd.read_csv(data/'predictions.csv')
    keys=['scheme','target','window_id','b','token']
    joined=pred.query("method=='mst'").merge(pred.query("method=='h1'"),on=keys,suffixes=('_mst','_h1'))
    maximum=float(abs(joined.prediction_mst-joined.prediction_h1).max())
    assert maximum<1e-12
    gate=dict(H1_nonzero=False,H1_vs_MST_max_prediction_difference=maximum,
              primary_promising_gate='FAIL: no H1 variation in the frozen construction',
              H0_beyond_MST='mathematically identical; not an independent topological mechanism',
              old_selector_same_choices=int(costs.old_same_choice.sum()),sources=len(costs),
              architecture=dict(decoder_blocks=arch['num_decoder_layers'],encoder_blocks=arch['num_layers'],hidden_dimension=arch['d_model']),
              capture='final decoder_hidden_states[-1], after final norm/dropout in eval; b+1 logits after consuming candidate; preceding greedy prefix and shared encoder',
              available='120 final-layer state vectors and120 full vocabulary logits; no intermediate layers, attention, JVP or VJP saved',
              construction_B='not executable from existing captures; layerwise states require separately budgeted replay; no concatenation or inferred layers',
              elapsed_seconds=time.perf_counter()-begin,utc=datetime.now(timezone.utc).isoformat())
    save(pending/'review.json',gate)
    plot(data,pending,selector_summary,dep)
    save(pending/'complete.json',dict(status='complete',files_sha256={p.name:digest(p) for p in pending.iterdir() if p.is_file()}))
    publish_directory(pending,out)
    print(gate,flush=True)


def plot(data,out,selectors,dep):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    summary=pd.read_csv(data/'summary.csv');fig,axes=plt.subplots(2,2,figsize=(11,8),layout='constrained')
    methods=['gray','local','geometry','mst','h1','next_distribution']
    for scheme,marker in [('source','o'),('dataset','s')]:
        values=summary.query('scheme==@scheme and target=="D"').set_index('method').loc[methods]
        axes[0,0].plot(range(6),values.rmse,marker=marker,label='Hold out '+scheme)
    axes[0,0].set(xticks=range(6),xticklabels=['Gray','L2/cos','Geometry','+MST','+H1','Next q50'],ylabel='W1 target RMSE / context IQR',title='Continuous prediction: no added geometry benefit')
    axes[0,0].tick_params(axis='x',rotation=20);axes[0,0].legend(fontsize=8)
    axes[0,1].scatter(dep.hidden_vs_numeric_pair_rank,dep.in_cloud_linear_numeric_state_R2)
    axes[0,1].set(xlabel='Hidden/numeric pair-distance rank correlation',ylabel='Within-cloud linear numeric fit R²',title='Quantization is a strong competing explanation')
    order=['jump','hidden_l2','cosine','nearest_neighbor','mst_total','next_w1','probability']
    values=selectors.query('target=="D"').set_index('method').loc[order]
    axes[1,0].barh(order,values.regret,color='#427591');axes[1,0].set(xlabel='Mean top-1 W1 regret / IQR (lower is better)',title='Direct conditional-consequence selectors')
    clouds=pd.read_csv(data/'clouds.csv')
    axes[1,1].hist(clouds.anisotropy,bins=np.linspace(.7,1,7),color='#427591')
    axes[1,1].set(xlabel='Fraction of centered state variation in PC1',ylabel='Candidate clouds (n=24)',title='0/24 clouds have positive-lifetime H1 loops')
    fig.suptitle('Chronos-T5-mini: eight previously inspected sources; saved-state feasibility only',fontsize=12)
    fig.savefig(out/'whitebox_topology_saved_state.png',dpi=180)
    with PdfPages(out/'whitebox_topology_saved_state.pdf') as pdf:pdf.savefig(fig)
    plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
