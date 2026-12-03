"""Bounded offline methodological sprint on immutable H1/H2 checkpoints.

No pretrained-model imports or inference. Run via --help. The controlling
process imposes a hard offline wall ceiling; every attempt gets its own output.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from ensemble_store import read_snapshot
from results_io import save_json, publish_directory
from chronos_incremental import future_events, EVENT_NAMES, stratified_estimate
from chronos_incremental_features import FPA_FEATURES
from chronos_methodological import (fit_ridge, ranking_metrics, weighted_crps,
    choose_cost_endpoint, allocate_recorded_batches, gray_selector)
from chronos_methodological_features import represent_fork, grouped_records


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def clean(value):
    if isinstance(value,np.ndarray):return clean(value.tolist())
    if isinstance(value,np.generic):return clean(value.item())
    if isinstance(value,float) and not np.isfinite(value):return None
    if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [clean(v) for v in value]
    return value


def save(path,value):save_json(path,clean(value))


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def csv(path,rows):
    (rows if isinstance(rows,pd.DataFrame) else pd.DataFrame(rows)).to_csv(path,index=False,lineterminator='\n')


def complete_snapshot(directory):
    """Only a complete window's frozen IDs; verify arrays and bound file hashes."""
    marker=load(directory/'complete.json')
    if marker.get('status')!='complete':raise ValueError('Incomplete window')
    for name,expected in marker['files'].items():
        if digest(directory/name)!=expected:raise ValueError('Finalized window file changed: '+str(directory/name))
    snapshot=read_snapshot(directory/'ensembles',marker['object_ids'],marker['scope'])
    if snapshot['snapshot_id']!=marker['snapshot_id'] or snapshot['manifest_sha256']!=marker['manifest_sha256']:
        raise ValueError('Finalized snapshot changed')
    return marker,snapshot['records']


def bootstrap_effect(a,b,y,groups,seed,repeats,kind='rank'):
    """Paired dataset-then-source bootstrap, fits fixed; no p-values."""
    a,b,y=map(np.asarray,(a,b,y));g=np.asarray(groups);unique=np.unique(g)
    rng=np.random.default_rng(seed);values=[]
    for _ in range(repeats):
        ix=np.concatenate([rng.choice(np.flatnonzero(g==group),np.sum(g==group),replace=True)
                           for group in rng.choice(unique,len(unique),replace=True)])
        if kind=='rank':
            delta=ranking_metrics(a[ix],y[ix])['NEAURC']-ranking_metrics(b[ix],y[ix])['NEAURC']
        else:delta=float(np.mean(a[ix]-b[ix]))
        values.append(delta)
    finite=np.asarray(values)[np.isfinite(values)]
    if len(finite)<.9*repeats:raise ValueError('Too many undefined bootstrap estimands')
    lo,hi=np.quantile(finite,[.025,.975])
    return {'CI95_low':float(lo),'CI95_high':float(hi),'bootstrap_repeats':repeats,
            'bootstrap_unit':'dataset then source; fitted models and shared pilots fixed; channel dependence unresolved'}


def h1_representations(run,windows,out,config,receipts):
    rows=[];fork_rows=[];b2_rows=[];extra_rows=[];timings=[]
    target_file=run/'sealed_targets.npz'
    receipts['inputs'][str(target_file.relative_to(ROOT))]=digest(target_file)
    with np.load(target_file,allow_pickle=False) as archive:targets={k:archive[k].copy() for k in archive.files}
    for index,w in enumerate(windows):
        wid=w['window_id'];directory=run/'H1'/wid;marker,records=complete_snapshot(directory)
        receipts['snapshots'][wid]={'phase':'H1','marker_sha256':digest(directory/'complete.json'),'snapshot_id':marker['snapshot_id'],'objects':len(records)}
        fs=load(directory/'features.json');forks=[f for f in load(directory/'forks.json') if f['b'] in config['h1_positions']]
        if [f['b'] for f in forks]!=config['h1_positions']:raise ValueError('Missing H1 positions')
        naturals=sorted([(m,a) for m,a in records if m['identity']['role']=='natural'],key=lambda x:x[0]['identity']['block'])
        if [len(a['values']) for m,a in naturals]!=[20,20,20]:raise ValueError('Incomplete natural N60')
        natural=np.concatenate([a['values'] for m,a in naturals]);context=naturals[0][1]['context'];greedy=naturals[0][1]['greedy_values'];point=natural.mean(0)
        if hashlib.sha256(context.tobytes()).hexdigest()!=w['context_sha256']:raise ValueError('Context identity mismatch')
        started=time.perf_counter()
        reps=[represent_fork(records,f,context,greedy,point) for f in forks]
        feature_seconds=time.perf_counter()-started
        masses=np.array([r['prefix_mass'] for r in reps]);normal=masses.sum()
        def weighted(name):return float(sum(r['prefix_mass']*r[name] for r in reps)/normal)
        values={name:weighted(name) for name in ('W1_weighted_fixed22','W1_weighted_full','ED_weighted_full','event_E3_gap','event_mean_gap','late_abs_deviation','late_mean_between','late_mean_within','event_E3_between')}
        values['W1_unweighted_fixed22']=float(np.mean([r['W1_unweighted_fixed22'] for r in reps]))
        values['W1_q_only_fixed22']=float(np.mean([r['W1_weighted_fixed22'] for r in reps]))
        values['event_E3_probability_b0']=float(reps[0]['event_probability'][2])
        values['late_natural_sd']=float(natural[:,24:32].mean(1).std(ddof=1)/fs['context_iqr'])
        seed=config['seed']+int(wid[:8],16)
        policy_cost={}
        for policy in ('first','random','entropy','mass_jump','pilot_E3'):
            if policy=='pilot_E3':chosen=max(range(len(reps)),key=lambda j:(reps[j]['prefix_mass']*reps[j]['event_E3_gap_block0'],-reps[j]['b']))
            else:chosen=gray_selector(forks,policy,seed)
            r=reps[chosen]
            values['sparse_'+policy]=r['event_E3_gap_block1']
            cost=(sum(r['block0_seconds'] for r in reps)+r['block1_seconds']) if policy=='pilot_E3' else r['generation_seconds']
            policy_cost[policy]=cost
            fork_rows.append({'window_id':wid,'dataset_id':w['dataset_id'],'kind':'selector','policy':policy,'b':r['b'],
                'generation_seconds':cost,'heldout_block1_mass_consequence':r['prefix_mass']*r['event_E3_gap_block1'],
                'heldout_block1_total':sum(v['prefix_mass']*v['event_E3_gap_block1'] for v in reps),
                'retrospective':'saved positions only; timings include full saved setup separately'})
        for r in reps:fork_rows.append({'window_id':wid,'dataset_id':w['dataset_id'],'kind':'fork',**{k:v for k,v in r.items() if k!='event_probability'}})
        # Observed futures enter evaluation AFTER all representations are fixed.
        target=targets[wid]
        if target.shape!=(32,) or not np.isfinite(target).all():raise ValueError('Observed H32 target missing')
        mae=float(abs(point-target).mean())
        row={k:w[k] for k in ('window_id','dataset_id','series_id','split','matched_cost_member','frequency','domain','exposure')}
        row.update(**fs,**values,MASE=mae/fs['seasonal_scale'],MAE_IQR=mae/fs['context_iqr'])
        natural_event=future_events(natural,context,greedy)[:,2].mean();truth=float(future_events(target[None],context,greedy)[0,2])
        row.update(event_E3_natural=float(natural_event),event_E3_truth=truth)
        tokens,weights,groups=grouped_records(records,forks[0])
        mixture=np.concatenate([np.concatenate([a['values'] for m,a in pair]) for pair in groups])
        wm=np.concatenate([np.repeat(weight/40,40) for weight in weights])
        for label,paths,prob in [('natural_N60',natural,np.repeat(1/60,60)),('b0_stratified',mixture,wm)]:
            crps=float(np.mean([weighted_crps(paths[:,t],prob,target[t]) for t in range(32)])/fs['context_iqr'])
            pe=float(natural_event if label=='natural_N60' else values['event_E3_probability_b0'])
            b2_rows.append({'window_id':wid,'dataset_id':w['dataset_id'],'split':w['split'],'method':label,
                            'CRPS_empirical_IQR':crps,'Brier_E3':(pe-truth)**2,'probability':pe,'truth':truth,
                            'paths':len(paths),'warning':'Empirical distributions, unequal acquisition budgets; no calibration advantage follows from lower B1 noise'})
        # Same fixed N60 forecast and target for extra-MC feature comparisons.
        extra=[a['values'] for m,a in records if m['identity']['role']=='matched_natural']
        if extra:
            all_paths=np.concatenate([natural,*extra]);updated=dict(row)
            updated['interval80_iqr']=float(np.mean(np.quantile(all_paths,.9,axis=0)-np.quantile(all_paths,.1,axis=0))/fs['context_iqr'])
            updated['mean_sd_iqr']=float(all_paths.std(0,ddof=1).mean()/fs['context_iqr']);extra_rows.append(updated)
        natural_seconds=sum(m['metadata']['generation_seconds'] for m,a in naturals)
        sga_seconds=sum(m['metadata'].get('sga_replay_seconds',0)+m['metadata'].get('sga_graph_seconds',0) for m,a in naturals)
        fpa_seconds=sum(m['metadata']['generation_seconds'] for m,a in records if m['identity']['role'] in ('conditional','residual','null'))
        extra_seconds=sum(m['metadata']['generation_seconds'] for m,a in records if m['identity']['role']=='matched_natural')
        timing={'window_id':wid,'shared_setup_seconds':marker['setup_seconds'],'amortized_load_seconds':marker['worker_model_loading_seconds'],
                'natural_seconds':natural_seconds,'SGA_seconds':sga_seconds,'FPA_seconds':fpa_seconds,
                'extra_natural_seconds':extra_seconds,'sprint_all_feature_seconds':feature_seconds,
                **{f'sparse_{p}_seconds':s for p,s in policy_cost.items()}}
        timings.append(timing);rows.append(row)
        if (index+1)%40==0:print(f'H1 representations {index+1}/{len(windows)}',flush=True)
    frame=pd.DataFrame(rows)
    # Exact historical train-only metadata vocabulary, including redundant
    # columns retained for parity with the frozen Ridge design.
    for field in ('dataset_id','frequency','domain','exposure'):
        for category in sorted(frame.loc[frame['split'].eq('train'),field].unique()):
            name='meta_'+field+'='+category
            frame[name]=frame[field].eq(category).astype(float)
            for row in extra_rows:row[name]=float(row[field]==category)
    csv(out/'H1_features_and_losses.csv',frame);csv(out/'H1_forks_and_selectors.csv',fork_rows)
    csv(out/'H1_B2_raw_scores.csv',b2_rows);csv(out/'H1_component_costs.csv',timings)
    return frame,pd.DataFrame(extra_rows),pd.DataFrame(timings),pd.DataFrame(b2_rows)


def h1_evaluation(frame,extra,costs,out,config):
    core=config['core_features'];control=config['capacity_control']
    variants={'core':core,'passive_capacity':core+[control],
        'unweighted_generic':core+['W1_unweighted_fixed22'],
        'probability_generic':core+['W1_weighted_fixed22'],
        'q_only_generic':core+['W1_q_only_fixed22'],
        'full_suffix_generic':core+['W1_weighted_full'],
        'task_E3':core+['event_E3_gap'],
        'task_numeric':core+['late_abs_deviation'],
        'between':core+['late_mean_between'],'within':core+['late_mean_within'],
        **{'sparse_'+p:core+['sparse_'+p] for p in ('first','random','entropy','mass_jump','pilot_E3')}}
    # Explicit target-alignment correction using the full historical feature
    # designs. These are not capacity-matched to each other; kept separate.
    conventional=[k for k in load(ROOT/config['historical_run']/'H1'/frame.iloc[0]['window_id']/'features.json') if k not in FPA_FEATURES]
    metadata=[k for k in frame if k.startswith('meta_')]
    variants['historical_M1_raw']=conventional+metadata
    variants['historical_M3_raw']=conventional+list(FPA_FEATURES)+metadata
    variants['historical_M1_log']=conventional+metadata
    variants['historical_M3_log']=conventional+list(FPA_FEATURES)+metadata
    metrics=[];predictions=[];fits=[];comparisons=[];all_scores={}
    for population,data in [('full',frame),('extra_MC_subset',frame[frame['matched_cost_member']].copy())]:
        train=data['split'].eq('train').to_numpy();val=data['split'].eq('validation').to_numpy()
        definitions=variants if population=='full' else {k:variants[k] for k in ('passive_capacity','probability_generic','task_E3','between','sparse_mass_jump')}
        if population!='full':definitions={**definitions,'extra_natural':core+[control]}
        for target in ('MASE','MAE_IQR'):
            y=data[target].to_numpy()
            for name,columns in definitions.items():
                source=data
                if name=='extra_natural':source=extra.set_index('window_id').loc[data['window_id']].reset_index()
                x=source[columns].to_numpy(float);transform='log1p' if name.endswith('_log') else 'raw'
                clipped=None if name.startswith('historical_') else config['training_z_bound']
                started=time.perf_counter();fit=fit_ridge(x[train],y[train],x[val],y[val],x,config['ridge_alphas'],transform,clipped)
                score=fit['prediction'];learning=time.perf_counter()-started
                fit['features']=columns;fit.update(population=population,target_name=target,method=name,training_N=int(train.sum()),validation_N=int(val.sum()),fit_predict_seconds=learning)
                fits.append(fit);all_scores[(population,target,name)]=score
                for i,(_,r) in enumerate(data.iterrows()):
                    predictions.append({'population':population,'target':target,'method':name,'window_id':r['window_id'],'dataset_id':r['dataset_id'],'split':r['split'],'loss':y[i],'score':score[i]})
                for cohort,mask in [('internal',data['split'].eq('test').to_numpy()),('Weather_OOD',data['split'].eq('ood_test').to_numpy())]:
                    if not mask.any():raise ValueError('Missing evaluation split')
                    for dataset,keep in [('ALL',mask),*[(d,mask&data['dataset_id'].eq(d).to_numpy()) for d in sorted(data.loc[mask,'dataset_id'].unique())]]:
                        for integration in ('trapezoid','discrete'):
                            metrics.append({'population':population,'target':target,'method':name,'cohort':cohort,'dataset_id':dataset,'integration':integration,
                                'feature_count':len(columns),'alpha':fit['alpha'],'negative_scores':int(np.sum(score[keep]<0)),
                                **ranking_metrics(score[keep],y[keep],integration),
                                'raw_loss_MSE':float(np.mean((score[keep]-y[keep])**2)) if transform=='raw' else np.nan})
            reference='passive_capacity' if population=='full' else 'extra_natural'
            candidates=['probability_generic','full_suffix_generic','task_E3','task_numeric','between','within','sparse_mass_jump','sparse_pilot_E3'] if population=='full' else ['probability_generic','task_E3','between','sparse_mass_jump']
            if population=='full':candidates+=['historical_M1_raw','historical_M3_raw','historical_M1_log','historical_M3_log']
            for name in candidates:
                baseline=('historical_M1_raw' if name=='historical_M3_raw' else 'historical_M1_log' if name=='historical_M3_log' else reference)
                a=all_scores[(population,target,name)];b=all_scores[(population,target,baseline)]
                for cohort,mask in [('internal',data['split'].eq('test').to_numpy()),('Weather_OOD',data['split'].eq('ood_test').to_numpy())]:
                    effect=ranking_metrics(a[mask],y[mask])['NEAURC']-ranking_metrics(b[mask],y[mask])['NEAURC']
                    comparisons.append({'population':population,'target':target,'cohort':cohort,'method':name,'baseline':baseline,'delta_NEAURC':effect,
                        **bootstrap_effect(a[mask],b[mask],y[mask],data.loc[mask,'dataset_id'],config['seed'],config['bootstrap_repeats'])})
    csv(out/'H1_risk_metrics.csv',metrics);csv(out/'H1_predictions.csv',predictions);save(out/'H1_fits.json',fits);csv(out/'H1_comparisons.csv',comparisons)
    return pd.DataFrame(metrics),pd.DataFrame(comparisons)


def h1_b2(frame,raw,out,config):
    """One fixed E3 event; Brier regression is distinct from loss prediction."""
    methods={'affine_natural':['event_E3_natural'],
             'affine_b0':['event_E3_probability_b0'],
             'natural_plus_passive':['event_E3_natural','late_natural_sd'],
             'natural_plus_FPA':['event_E3_natural','event_E3_between']}
    train=frame['split'].eq('train').to_numpy();val=frame['split'].eq('validation').to_numpy();y=frame['event_E3_truth'].to_numpy()
    rows=[];fits=[];pred=[]
    all_p={'raw_natural':frame['event_E3_natural'].to_numpy(),'raw_b0':frame['event_E3_probability_b0'].to_numpy(),
           'train_climatology':np.repeat(y[train].mean(),len(y))}
    for method,columns in methods.items():
        x=frame[columns].to_numpy(float)
        fit=fit_ridge(x[train],y[train],x[val],y[val],x,config['ridge_alphas'],clip_z=config['training_z_bound'])
        fits.append({'method':method,'features':columns,**fit});all_p[method]=np.clip(fit['prediction'],0,1)
    comparisons=[]
    for cohort,mask in [('internal',frame['split'].eq('test').to_numpy()),('Weather_OOD',frame['split'].eq('ood_test').to_numpy())]:
        for method,p in all_p.items():
            for dataset,keep in [('ALL',mask),*[(d,mask&frame['dataset_id'].eq(d).to_numpy()) for d in sorted(frame.loc[mask,'dataset_id'].unique())]]:
                rows.append({'cohort':cohort,'dataset_id':dataset,'method':method,'N':int(keep.sum()),'Brier_E3':float(np.mean((p[keep]-y[keep])**2)),
                             'mean_probability':float(p[keep].mean()),'event_rate':float(y[keep].mean())})
        for method,baseline in [('natural_plus_FPA','natural_plus_passive'),('affine_b0','affine_natural')]:
            a=(all_p[method]-y)**2;b=(all_p[baseline]-y)**2
            comparisons.append({'cohort':cohort,'method':method,'baseline':baseline,'delta_Brier':float((a[mask]-b[mask]).mean()),
                **bootstrap_effect(a[mask],b[mask],y[mask],frame.loc[mask,'dataset_id'],config['seed'],config['bootstrap_repeats'],'mean')})
    for method,p in all_p.items():
        for i,r in frame.iterrows():pred.append({'window_id':r['window_id'],'dataset_id':r['dataset_id'],'split':r['split'],'method':method,'probability':p[i],'truth':y[i]})
    csv(out/'H1_B2_calibration.csv',rows);csv(out/'H1_B2_comparisons.csv',comparisons);csv(out/'H1_B2_predictions.csv',pred);save(out/'H1_B2_fits.json',fits)


def h2_replay(run,windows,out,config,receipts):
    rows=[];allocations=[];decompositions=[];cost_pairs=[]
    for wi,w in enumerate(windows):
        wid=w['window_id'];directory=run/'H2'/wid
        marker,records=complete_snapshot(directory)
        receipts['snapshots'][wid]={'phase':'H2','marker_sha256':digest(directory/'complete.json'),'snapshot_id':marker['snapshot_id'],'objects':len(records)}
        plan=load(directory/'allocation_plan.json');old=load(directory/'event_estimates.json')
        strata=plan['partitions']['first_deviation'];weights=np.array([g['weight'] for g in strata]);index={g['name']:j for j,g in enumerate(strata)}
        events={m['task_id']:future_events(a['values'],a['context'],a['greedy_values']) for m,a in records}
        by_label={m['identity']['label']:(m,a) for m,a in records}
        references=[events[m['task_id']] for m,a in sorted(records,key=lambda item:item[0]['identity']['block']) if m['identity']['role']=='h2_reference']
        if [len(a) for a in references]!=[1000,1000]:raise ValueError('Two independent N1000 references required')
        ref=np.concatenate(references);p_ref=ref.mean(0);ref_variance=ref.var(0,ddof=1)/len(ref)
        np.testing.assert_allclose(p_ref,old['reference']['probability'],atol=1e-14)
        context=records[0][1]['context'];greedy=records[0][1]['greedy_values']
        with np.load(run/'sealed_targets.npz',allow_pickle=False) as targets:truth=future_events(targets[wid][None],context,greedy)[0].astype(float)
        pilot=[];pilot_seconds=0.
        for g in strata:
            m,a=by_label['allocation_pilot_'+g['name']];pilot.append(events[m['task_id']]);pilot_seconds+=m['metadata']['generation_seconds']
        pe=np.array([(a[:,2].sum()+.5)/(len(a)+1) for a in pilot])
        shrink=config['h2_pilot_variance_shrink_to_quarter'];pilot_variance=(1-shrink)*pe*(1-pe)+shrink*.25
        for rep in range(plan['repetitions']):
            mc=sorted([(int(m['identity']['label'].rsplit('throughN',1)[1]),m,events[m['task_id']]) for m,a in records if m['identity']['role']=='h2_natural' and m['identity']['block']==rep])
            counts=np.array([n for n,m,e in mc]);times=np.cumsum([m['metadata']['generation_seconds'] for n,m,e in mc]);pool=[e for n,m,e in mc]
            old_rows=[r for r in old['rows'] if r['rep']==rep and r['anchor']==config['h2_anchor'] and r['feasible'] and r['method']!='matched_MC']
            neyman=next(r for r in old_rows if r['method']=='first_deviation_neyman_cost')
            # Conditional production chunks from a fixed, outcome-independent
            # proportional acquisition; cap to recorded anchor480 production.
            chunks=[[] for g in strata];chunk_events=[[] for g in strata];chunk_ids=[[] for g in strata]
            pattern=re.compile(r'^first_deviation_proportional_rep'+str(rep)+r'_anchor(\d+)_(.+)$')
            production=[]
            for m,a in records:
                match=pattern.fullmatch(m['identity']['label'])
                if match and int(match.group(1))<=config['h2_anchor']:production.append((int(match.group(1)),match.group(2),m))
            for anchor,name,m in sorted(production,key=lambda a:(a[0],a[1])):
                j=index[name];e=events[m['task_id']];chunks[j].append({'count':len(e),'seconds':m['metadata']['generation_seconds']})
                chunk_events[j].append(e);chunk_ids[j].append(m['task_id'])
            replay=allocate_recorded_batches(weights,pilot_variance,chunks,neyman['variable_seconds'],pilot_seconds)
            candidates=[(r['method'],np.asarray(r['probability']),float(r['variable_seconds']),int(r['N'])) for r in old_rows]
            if replay is not None:
                chosen=[np.concatenate(e[:n]) for e,n in zip(chunk_events,replay['selected_batches'])]
                est=stratified_estimate(chosen,weights)
                candidates.append(('task_E3_batch_replay',est['probability'],replay['variable_seconds'],int(sum(map(len,chosen)))))
                allocations.append({'window_id':wid,'rep':rep,**replay,'weights':weights,'pilot_variance':pilot_variance,
                    'selected_object_ids':[ids[:n] for ids,n in zip(chunk_ids,replay['selected_batches'])],
                    'warning':'Retrospective whole-batch replay from fixed proportional pools; actual saved timings, shared pilot, no new draws'})
            else:allocations.append({'window_id':wid,'rep':rep,'feasible':False})
            # New task-specific theoretical decomposition, not F4 vector mean.
            all_events=[np.concatenate(e) for e in chunk_events]
            means=np.array([a.mean(0) for a in all_events]);v=np.array([a.var(0,ddof=1) for a in all_events]);mu=weights@means
            between_plugin=weights@means**2-mu**2;bias=np.sum((weights*(1-weights))[:,None]*v/np.array([len(a) for a in all_events])[:,None],axis=0)
            within=weights@v
            for event in range(4):decompositions.append({'window_id':wid,'dataset_id':w['dataset_id'],'rep':rep,'event':EVENT_NAMES[event],
                'between_group_corrected':between_plugin[event]-bias[event],'within':within[event],
                'oracle_equal_path_proportional_variance_ratio':within[event]/(within[event]+between_plugin[event]-bias[event]) if within[event]+between_plugin[event]-bias[event]>0 else np.nan,
                'warning':'Estimated classical potential, equal path costs, pilot excluded; not achieved variance reduction'})
            for name,p,seconds,n in candidates:
                endpoint=choose_cost_endpoint(counts,times,seconds)
                if endpoint is None:continue
                natural=np.concatenate(pool[:endpoint+1]).mean(0);mc_seconds=times[endpoint]
                # MC itself is a diagnostic anchor; conditional candidates each
                # receive their own same-source completed MC endpoint.
                if name=='MC':natural=np.asarray(p);mc_seconds=seconds
                for method,prob,cost,samples in [(name,p,seconds,n),(name+'__endpoint_MC',natural,mc_seconds,int(counts[endpoint]))]:
                    for event in range(4):rows.append({'window_id':wid,'dataset_id':w['dataset_id'],'series_id':w['series_id'],'rep':rep,
                        'method':method,'event':EVENT_NAMES[event],'probability':prob[event],'reference':p_ref[event],
                        'reference_block0':references[0][:,event].mean(),'reference_block1':references[1][:,event].mean(),
                        'reference_variance':ref_variance[event],'squared_error':(prob[event]-p_ref[event])**2,
                        'signed_reference_corrected_MSE':(prob[event]-p_ref[event])**2-ref_variance[event],
                        'Brier_observed_future':(np.clip(prob[event],0,1)-truth[event])**2,
                        'variable_seconds':cost,'shared_setup_seconds':marker['setup_seconds'],'N':samples})
                cost_pairs.append({'window_id':wid,'dataset_id':w['dataset_id'],'rep':rep,'method':name,
                    'method_seconds':seconds,'endpoint_MC_seconds':float(mc_seconds),'endpoint_MC_N':int(counts[endpoint]),
                    'cost_ratio_MC_method':float(mc_seconds/seconds),'within_25pct':.8<=mc_seconds/seconds<=1.25})
        print(f'H2 complete windows {wi+1}/{len(windows)}',flush=True)
    csv(out/'H2_estimates.csv',rows);save(out/'H2_replay_allocations.json',allocations);csv(out/'H2_task_variance_decomposition.csv',decompositions);csv(out/'H2_cost_pairs.csv',cost_pairs)
    df=pd.DataFrame(rows);pairs=pd.DataFrame(cost_pairs)
    source=df.groupby(['window_id','dataset_id','method','event'],as_index=False).agg(
        MSE=('squared_error','mean'),signed_corrected_MSE=('signed_reference_corrected_MSE','mean'),
        Brier=('Brier_observed_future','mean'),seconds=('variable_seconds','mean'),N=('N','mean'),repetitions=('rep','nunique'))
    csv(out/'H2_source_scores.csv',source)
    summary=[];effects=[]
    for event_names,event_frame in [('ALL4',source),('late_mean_downside',source[source['event'].eq('late_mean_downside')])]:
        bywindow=event_frame.groupby(['window_id','dataset_id','method'],as_index=False).agg(MSE=('MSE','mean'),Brier=('Brier','mean'),seconds=('seconds','mean'))
        for method,data in bywindow.groupby('method'):
            for dataset,part in [('ALL',data),*list(data.groupby('dataset_id'))]:
                summary.append({'event':event_names,'method':method,'dataset_id':dataset,'windows':len(part),
                                'RMSE':float(np.sqrt(part['MSE'].mean())),'Brier':float(part['Brier'].mean()),'seconds':float(part['seconds'].mean())})
            if method.endswith('__endpoint_MC') or method=='MC':continue
            baseline=bywindow[bywindow['method'].eq(method+'__endpoint_MC')]
            merged=data.merge(baseline,on=['window_id','dataset_id'],suffixes=('_method','_MC'))
            a,b=merged['MSE_method'].to_numpy(),merged['MSE_MC'].to_numpy()
            costs=pairs[pairs['method'].eq(method)].groupby('window_id')['within_25pct'].mean()
            effects.append({'event':event_names,'method':method,'windows':len(merged),'delta_MSE':float((a-b).mean()),
                'RMSE_ratio':float(np.sqrt(a.mean()/b.mean())),'mean_fraction_reps_cost_matched_per_window':float(costs.mean()),
                **bootstrap_effect(a,b,np.zeros(len(a)),merged['dataset_id'],config['seed'],config['bootstrap_repeats'],'mean')})
    csv(out/'H2_summary.csv',summary);csv(out/'H2_comparisons.csv',effects)


def worker(args):
    wall=time.perf_counter();cpu=time.process_time();run=Path(args.run).resolve();destination=Path(args.output).resolve()
    if destination.exists() or destination.is_relative_to(run) or not destination.is_relative_to(ROOT/'result'):
        raise ValueError('New isolated result output required; historical run is read-only')
    config=load(args.config)
    pending=Path(tempfile.mkdtemp(prefix='.pending-sprint-',dir=destination.parent))
    receipts={'started_utc':datetime.now(timezone.utc).isoformat(),'status':'running','inputs':{},'snapshots':{},
              'new_model_draws':0,'new_model_inference_seconds':0,'config':config}
    receipts['inputs'][str(run.relative_to(ROOT)/'cohort.json')]=digest(run/'cohort.json')
    source_paths=[Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_methodological.py',ROOT/'code/chronos_fpa/analysis/chronos_methodological_features.py',Path(args.config)]
    for p in source_paths:
        target=pending/'source'/p.resolve().relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
    save(pending/'analysis_plan_before_results.json',receipts)
    all_windows=load(run/'cohort.json')['windows'];h1=[w for w in all_windows if w['study']=='H1']
    h2=[w for w in all_windows if w['study']=='H2' and (run/'H2'/w['window_id']/'complete.json').exists()]
    if len(h1)!=320 or len(h2)!=29:raise ValueError('Unexpected cohort; require explicit new plan')
    stage=time.perf_counter();frame,extra,costs,b2=h1_representations(run,h1,pending,config,receipts)
    receipts['H1_representation_wall_seconds']=time.perf_counter()-stage
    stage=time.perf_counter();h1_evaluation(frame,extra,costs,pending,config);h1_b2(frame,b2,pending,config)
    receipts['H1_evaluation_wall_seconds']=time.perf_counter()-stage
    stage=time.perf_counter();h2_replay(run,h2,pending,config,receipts)
    receipts['H2_wall_seconds']=time.perf_counter()-stage
    receipts.update(status='complete',finished_utc=datetime.now(timezone.utc).isoformat(),wall_seconds=time.perf_counter()-wall,
                    cpu_seconds=time.process_time()-cpu,H1_windows=len(h1),H2_windows=len(h2),excluded_incomplete_H2=7)
    save(pending/'manifest.json',receipts)
    hashes={p.relative_to(pending).as_posix():digest(p) for p in pending.rglob('*') if p.is_file()}
    save(pending/'complete.json',{'status':'complete','files_sha256':hashes})
    publish_directory(pending,destination)
    print(json.dumps({k:v for k,v in receipts.items() if k not in ('inputs','snapshots','config')}),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',default='result/incremental_campaign_20261126T132759Z')
    parser.add_argument('--output',required=True)
    parser.add_argument('--config',default='configs/chronos_methodological/offline_v1.json')
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.worker:return worker(args)
    config=load(args.config);output=Path(args.output).resolve()
    historical=Path(args.run).resolve()
    if output.exists() or not output.is_relative_to(ROOT/'result') or output.is_relative_to(historical):
        raise ValueError('New isolated result output required')
    output.parent.mkdir(parents=True,exist_ok=True)
    receipt=output.parent/(output.name+'_controller.json')
    if receipt.exists():raise ValueError('Attempt already recorded; choose a fresh output name')
    environment={**os.environ,'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1',
                 'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','MPLBACKEND':'Agg'}
    command=[sys.executable,str(Path(__file__).resolve()),'--worker','--run',args.run,'--output',args.output,'--config',args.config]
    start=time.perf_counter();log=output.parent/(output.name+'.log');status='failed';code=None
    try:
        with log.open('x',encoding='utf-8') as stream:
            if os.name=='nt':
                # venv's Windows redirector can spawn a child interpreter.
                # Contain the whole process tree, as in the model probe.
                from windows_job import WindowsJobProcess
                job=WindowsJobProcess(command,ROOT,environment,stream)
                try:
                    while (code:=job.poll()) is None:
                        if time.perf_counter()-start>=config['offline_wall_seconds']:
                            status='hard_timeout';job.kill();code=job.wait();break
                        time.sleep(.05)
                finally:job.close()
            else:
                result=subprocess.run(command,env=environment,stdout=stream,stderr=subprocess.STDOUT,timeout=config['offline_wall_seconds'])
                code=result.returncode
        if status!='hard_timeout':status='complete' if code==0 else 'failed'
    except subprocess.TimeoutExpired:status='hard_timeout'
    finally:save(receipt,{'status':status,'exit_code':code,'wall_seconds':time.perf_counter()-start,'wall_limit_seconds':config['offline_wall_seconds'],
                         'command':command,'model_inference_seconds':0,'log':str(log),'environment_threads':1})
    if status!='complete':raise SystemExit('Offline attempt '+status+'; evidence preserved in '+str(log))
    print(receipt.read_text(encoding='utf-8'))


if __name__=='__main__':main()
