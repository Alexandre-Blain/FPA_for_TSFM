"""Saved-state geometry/topology pilot; no pretrained model or sampling calls."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'code/chronos_fpa'), str(ROOT/'scripts/viz')]
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from benchmark_chronos_methodological import load, save, digest, complete_snapshot
from chronos_methodological_features import grouped_records
from chronos_distances import empirical_w1_by_horizon
from chronos_temporal_propagation import context_phi, temporal_supports, checked_groups
from chronos_propagation_baselines import predicted_paths
from chronos_whitebox_topology import cloud_descriptors, fixed_ridge, q50_numpy, numeric_w1_and_js
from results_io import publish_directory

GRAY = ['log_q50', 'entropy', 'signed_J_IQR', 'J_IQR', 'b', 'log_prefix_mass', 'phi']
LOCAL = GRAY + ['hidden_l2', 'hidden_cosine']
GEOMETRY = LOCAL + ['neighbor_1', 'neighbor_2', 'neighbor_3', 'neighbor_4', 'centered_radius', 'anisotropy', 'effective_rank']
MST = GEOMETRY + ['h0_delete_total', 'h0_delete_max', 'h0_delete_entropy']
FEATURES = {'gray': GRAY, 'local': LOCAL, 'geometry': GEOMETRY, 'mst': MST,
            'h1': MST + ['h1_delete_total', 'h1_delete_max', 'h1_delete_entropy'],
            'next_distribution': GRAY + ['next_w1', 'next_js']}


def rank_correlation(a, b):
    a, b = pd.Series(a).rank().to_numpy(), pd.Series(b).rank().to_numpy()
    return float(np.corrcoef(a, b)[0, 1]) if min(a.std(), b.std()) > 0 else np.nan


def regress(frame, feature_groups=None):
    feature_groups = FEATURES if feature_groups is None else feature_groups
    predictions, fits = [], []
    targets = ['D', 'R_persistent', 'R_ar1', 'importance']
    for scheme, column in [('source', 'window_id'), ('dataset', 'dataset_id')]:
        for heldout in sorted(frame[column].unique()):
            train = frame[frame[column] != heldout]
            test = frame[frame[column] == heldout]
            assert not set(train.window_id) & set(test.window_id)
            for target in targets:
                for method, columns in feature_groups.items():
                    begin = time.perf_counter()
                    pred, fit = fixed_ridge(train[columns], train[target+'_block0'], test[columns])
                    elapsed = time.perf_counter()-begin
                    fits.append(dict(scheme=scheme, heldout=heldout, target=target, method=method,
                                     train_source_ids=sorted(train.window_id.unique()), columns=columns,
                                     fit=fit, fit_predict_seconds=elapsed))
                    for (_, row), value in zip(test.iterrows(), pred):
                        predictions.append({k: row[k] for k in ('window_id','dataset_id','series_id','b','token')} |
                                           dict(scheme=scheme, target=target, method=method, prediction=float(value),
                                                truth=float(row[target+'_block1'])))
    p = pd.DataFrame(predictions)
    metrics, selections = [], []
    for key, group in p.groupby(['scheme', 'target', 'method', 'window_id'], sort=True):
        scheme, target, method, wid = key
        row = dict(scheme=scheme, target=target, method=method, window_id=wid,
                   dataset_id=group.iloc[0].dataset_id, series_id=group.iloc[0].series_id)
        y, pred = group.truth.to_numpy(), group.prediction.to_numpy()
        chosen = int(np.argmax(pred))  # frame is deterministically b/token sorted
        metrics.append(row | dict(mse=float(np.mean((pred-y)**2)), mae=float(np.mean(abs(pred-y))),
                                  spearman=rank_correlation(pred, y), regret=float(y.max()-y[chosen]),
                                  retrieved=float(y[chosen]), oracle=float(y.max())))
        for b, cloud in group.groupby('b'):
            chosen_row = cloud.iloc[int(np.argmax(cloud.prediction))]
            selections.append(row | dict(b=int(b), token=int(chosen_row.token), consequence=float(chosen_row.truth),
                                         oracle=float(cloud.truth.max()), regret=float(cloud.truth.max()-chosen_row.truth)))
    m = pd.DataFrame(metrics)
    summary = m.groupby(['scheme','target','method']).agg(mse=('mse','mean'),mae=('mae','mean'),
                  spearman=('spearman','mean'),regret=('regret','mean'),retrieved=('retrieved','mean')).reset_index()
    summary['rmse'] = np.sqrt(summary.mse)
    per_dataset = m.groupby(['scheme','target','method','dataset_id']).agg(mse=('mse','mean'),
                  regret=('regret','mean'),spearman=('spearman','mean')).reset_index()
    per_dataset['rmse'] = np.sqrt(per_dataset.mse)
    return p, fits, m, pd.DataFrame(selections), summary, per_dataset


def main(args):
    begin = time.perf_counter()
    root = Path(args.root).resolve()
    plan = load(root/'sprint_plan.json')
    out = root/args.output
    pending = out.with_name(out.name+'.pending')
    if out.exists() or pending.exists() or not out.is_relative_to(root):
        raise ValueError('New dedicated output required')
    pending.mkdir()
    old = ROOT/'result/methodological_sprint_20261203/whitebox_v1'
    run = ROOT/'result/incremental_campaign_20261126T132759Z'
    complete = load(old/'complete.json')
    if complete['status'] != 'complete' or digest(old/'complete.json') != plan['source_complete_sha256']:
        raise ValueError('Saved capture marker changed')
    for name, value in complete['files_sha256'].items():
        if digest(old/name) != value:
            raise ValueError('Saved capture changed: '+name)
    old_rows = pd.read_csv(old/'candidates.csv')
    manifest = load(old/'manifest.json')
    cache = load(run/'model_cache.json')
    config_path = Path(cache['snapshot'])/'config.json'
    assert digest(config_path) == cache['files']['config.json']['sha256']
    # Deterministic tokenizer construction; model weights are never loaded.
    import torch
    from chronos_io import ChronosConfigLite, create_tokenizer_from_config
    mc = ChronosConfigLite(**load(config_path)['chronos_config'])
    tokenizer = create_tokenizer_from_config(mc)
    arrays = np.load(old/'local_states_and_logits.npz')
    rows, clouds, bars, sources, nulls, timing = [], [], [], [], [], []
    distance_arrays = {}
    for w in plan['cohort']:
        wid = w['window_id']
        marker, records = complete_snapshot(run/'H1'/wid)
        natural = next(a for m, a in records if m['identity']['role'] == 'natural')
        context, greedy_tokens = natural['context'], natural['greedy_tokens']
        assert hashlib.sha256(context.tobytes()).hexdigest() == w['context_sha256']
        iqr = float(np.subtract(*np.percentile(context, [75,25])))
        phi = context_phi(context)
        _, _, scale = tokenizer.context_input_transform(torch.from_numpy(context)[None])
        grid = tokenizer.output_transform(torch.arange(mc.n_tokens)[None,None], scale).numpy()[0,0]
        for f in [f for f in load(run/'H1'/wid/'forks.json') if f['b'] in plan['positions']]:
            b, selected, g = f['b'], list(f['selected_tokens']), f['greedy']
            if len(selected) != 5:
                raise ValueError('Frozen five-candidate construction required')
            coords = temporal_supports(b)['fixed22']
            tokens, weights, groups = grouped_records(records, f)
            gi = selected.index(g)
            states = np.array([arrays[f'{wid}_b{b}_t{t}_hidden'] for t in selected])
            logits = np.array([arrays[f'{wid}_b{b}_t{t}_logits'] for t in selected])
            assert states.shape == (5,384) and logits.shape == (5,4096)
            start = time.perf_counter()
            features, details = cloud_descriptors(states, gi)
            feature_seconds = time.perf_counter()-start
            cloud_id = f'{wid}_b{b}'
            distance_arrays[cloud_id] = details.pop('distances')
            bars.append(dict(cloud_id=cloud_id, tokens=selected, **details))
            clouds.append(dict(window_id=wid,dataset_id=w['dataset_id'],b=b,n_points=len(selected),
                               h1_bars=len(details['h1']),h1_total=sum(d-a for a,d in details['h1']),
                               **{k:details[k] for k in ('scale','anisotropy','effective_rank')}))
            q = [q50_numpy(z, mc.n_special_tokens) for z in logits]
            refpair = groups[tokens.index(g)]
            null = [a['values'] for m,a in records if m['identity']['role']=='null' and m['identity']['position']==b]
            assert len(null)==1 and len(null[0])==20
            nulls.append(dict(window_id=wid,dataset_id=w['dataset_id'],b=b,
                              null_W1=float(empirical_w1_by_horizon(refpair[1][1]['values'][:,coords],null[0][:,coords]).mean()/iqr)))
            for i,t in enumerate(selected):
                if t == g:
                    continue
                pair = groups[tokens.index(t)]
                mass = f['greedy_prefix_mass']*f['probabilities'][str(t)]
                J = f['candidate_values'][str(t)]-f['candidate_values'][str(g)]
                row = dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],b=b,token=t,
                           q50=f['probabilities'][str(t)],p_sel=f['p_sel_selected'][str(t)],
                           entropy=f['entropy_q50'],prefix_mass=f['greedy_prefix_mass'],mass=mass,
                           log_q50=np.log(f['probabilities'][str(t)]),log_prefix_mass=np.log(f['greedy_prefix_mass']),
                           signed_J_IQR=J/iqr,J_IQR=abs(J)/iqr,phi=phi,**features[i])
                row['next_w1'],row['next_js']=numeric_w1_and_js(q[i],q[gi],grid/iqr)
                for block in (0,1):
                    gm,ga = refpair[block];am,aa = pair[block]
                    ref,alt=ga['values'],aa['values']
                    checked_groups(ref,alt,null[0],b)
                    for m,a in ((gm,ga),(am,aa)):
                        np.testing.assert_array_equal(a['tokens'][:,:b],np.tile(greedy_tokens[:b],(20,1)))
                        assert np.all(a['tokens'][:,b]==m['identity']['token'])
                        np.testing.assert_array_equal(grid[a['tokens'][:,b]],a['values'][:,b])
                    assert np.isclose(alt[0,b]-ref[0,b],J,atol=1e-10)
                    for target,model in [('D','greedy'),('R_persistent','persistent'),('R_ar1','ar1')]:
                        pred=ref[:,coords] if model=='greedy' else predicted_paths(ref,b,J,phi,coords,model)
                        row[target+f'_block{block}']=float(empirical_w1_by_horizon(pred,alt[:,coords]).mean()/iqr)
                    row[f'importance_block{block}']=mass*row[f'D_block{block}']
                    row[f'alt_id_block{block}']=am['task_id'];row[f'ref_id_block{block}']=gm['task_id']
                    row[f'alt_seconds_block{block}']=am['metadata']['generation_seconds']
                    row[f'ref_seconds_block{block}']=gm['metadata']['generation_seconds']
                previous=old_rows[(old_rows.window_id==wid)&(old_rows.b==b)&(old_rows.token==t)].iloc[0]
                np.testing.assert_allclose(previous.hidden_displacement,row['hidden_l2'],rtol=2e-6)
                full=empirical_w1_by_horizon(refpair[1][1]['values'][:,b+1:],pair[1][1]['values'][:,b+1:]).mean()/iqr
                np.testing.assert_allclose(full,previous.heldout_W1_full_IQR,rtol=1e-12)
                rows.append(row)
            timing.append(dict(window_id=wid,b=b,geometry_and_ph_seconds=feature_seconds))
        sources.append(dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],
                            snapshot_id=marker['snapshot_id'],complete_sha256=digest(run/'H1'/wid/'complete.json'),
                            ensembles=len(records),paths=sum(len(a['values']) for _,a in records)))
        print('AUDITED',w['dataset_id'],w['series_id'],flush=True)
    arrays.close()
    frame=pd.DataFrame(rows).sort_values(['window_id','b','token']).reset_index(drop=True)
    feature_groups = {k:list(v) for k,v in FEATURES.items()}
    if args.norm_controls:
        for name in feature_groups:
            feature_groups[name] += ['q50']
            if name in ('local','geometry','mst','h1'):
                feature_groups[name] += ['relative_l2','unit_chord','norm_ratio']
    predictions,fits,metrics,selections,summary,per_dataset=regress(frame,feature_groups)
    correlations=[]
    for feature in FEATURES['h1']+['next_w1','next_js']:
        for target in ('D','R_persistent','R_ar1','importance'):
            values=[rank_correlation(group[feature],group[target+'_block1']) for _,group in frame.groupby('window_id')]
            correlations.append(dict(feature=feature,target=target,mean_source_spearman=float(np.nanmean(values)) if np.isfinite(values).any() else np.nan,defined_sources=int(np.isfinite(values).sum())))
    for name,table in [('candidates',frame),('clouds',pd.DataFrame(clouds)),('predictions',predictions),('source_metrics',metrics),
                       ('selections',selections),('summary',summary),('per_dataset',per_dataset),('correlations',pd.DataFrame(correlations)),
                       ('nulls',pd.DataFrame(nulls)),('feature_times',pd.DataFrame(timing))]:
        table.to_csv(pending/(name+'.csv'),index=False)
    save(pending/'barcodes.json',bars);save(pending/'fits.json',fits);save(pending/'sources.json',sources)
    np.savez_compressed(pending/'pairwise_distances.npz',**distance_arrays)
    repeatability={target:rank_correlation(frame[target+'_block0'],frame[target+'_block1']) for target in ('D','R_persistent','R_ar1','importance')}
    save(pending/'manifest.json',dict(status='complete',utc=datetime.now(timezone.utc).isoformat(),
         elapsed_seconds=time.perf_counter()-begin,model_seconds=0,new_paths=0,sources=len(sources),candidates=len(frame),
         clouds=len(clouds),hidden_points=sum(c['n_points'] for c in clouds),
         repeatability_spearman=repeatability,feature_groups=feature_groups,norm_controls=args.norm_controls,plan_sha256=digest(root/'sprint_plan.json'),
         capture_complete_sha256=digest(old/'complete.json'),capture_manifest=manifest,
         source_sha256={str(p.relative_to(ROOT)):digest(p) for p in (Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_whitebox_topology.py')},
         limits='eight previously inspected original sources, four datasets, selected cloud five points, final-layer only; no causal or matched-runtime advantage claim'))
    save(pending/'complete.json',dict(status='complete',files_sha256={p.name:digest(p) for p in pending.iterdir() if p.is_file()}))
    publish_directory(pending,out)
    print(summary.to_string(index=False),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True);parser.add_argument('--output',default='saved_state_v1')
    parser.add_argument('--norm-controls',action='store_true',help='Explicit later sensitivity; original feature groups remain the default')
    main(parser.parse_args())
