"""Pure weighting ablation and complete extra-MC controls; saved paths only.

This supplements, never replaces, the first benchmark. The older selected-
token/uniform versus exhaustive/prefix/q features change more than weighting.
Here both weights act on exactly the same b0 groups and same numeric paths.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import tempfile
import time

from benchmark_chronos_methodological import (ROOT,load,save,digest,csv,bootstrap_effect)
import numpy as np
import pandas as pd
from ensemble_store import read_object,task_id
from results_io import publish_directory
from chronos_distances import empirical_w1_by_horizon
from chronos_methodological import fit_ridge,ranking_metrics,probability_weights


def same_partition_distances(groups,weights,reference,scale):
    w=probability_weights(weights,len(groups))
    if not 0<=reference<len(groups) or not np.isfinite(scale) or scale<=0:raise ValueError('Valid reference and scale required')
    arrays=[np.asarray(a,float) for a in groups]
    if any(a.ndim!=2 or len(a)<2 or a.shape[1]!=32 or not np.isfinite(a).all() for a in arrays):raise ValueError('Complete finite H32 groups required')
    distance=np.array([empirical_w1_by_horizon(arrays[reference][:,1:],a[:,1:]).mean()/scale for a in arrays])
    return {'b0_uniform_groups':float(distance.mean()),'b0_q_groups':float(w@distance)}


def main(offline,output):
    start=time.perf_counter();cpu=time.process_time()
    if output.exists() or not output.is_relative_to(ROOT/'result') or output.is_relative_to(offline):raise ValueError('New isolated result output required')
    manifest=load(offline/'manifest.json');cfg=manifest['config'];run=ROOT/cfg['historical_run']
    if output.is_relative_to(run):raise ValueError('Historical run is read-only')
    marker=load(offline/'complete.json')
    for name in ('H1_features_and_losses.csv','H1_predictions.csv'):
        if digest(offline/name)!=marker['files_sha256'][name]:raise ValueError('Offline input changed')
    pending=Path(tempfile.mkdtemp(prefix='.pending-weighting-',dir=output.parent))
    (pending/'source.py').write_bytes(Path(__file__).read_bytes())
    save(pending/'plan_before_results.json',{'version':'pure-b0-weights-v1','offline_complete_sha256':digest(offline/'complete.json'),
        'groups':'identical selected singletons + residual, reference included at zero distance',
        'weights':['uniform across these groups','actual q50 mass of these groups'],
        'support':'strict post-fork full suffix1..31, no prefix weighting because b0',
        'controls':'same core8 plus1, raw targets, same train/validation splits and fixed alpha grid',
        'extra_MC_correction':'complete task_numeric/full_suffix_generic/within controls omitted from the first subset table; no configuration selection',
        'exploratory':'coverage correction after first comparative scores; no new confirmatory claims or model queries'})
    frame=pd.read_csv(offline/'H1_features_and_losses.csv');rows=[];inputs=[]
    for i,r in frame.iterrows():
        wid=r['window_id'];directory=run/'H1'/wid;completion=load(directory/'complete.json')
        if digest(directory/'complete.json')!=manifest['snapshots'][wid]['marker_sha256']:raise ValueError('Historical complete marker changed')
        f=next(f for f in load(directory/'forks.json') if f['b']==0)
        tokens=list(f['selected_tokens'])+([None] if f['residual_mass']>0 else []);groups=[];weights=[]
        for token in tokens:
            pair=[]
            for block in (0,1):
                identity={**completion['scope'],'label':f'b0_residual_block{block}' if token is None else f'b0_token{token}_block{block}',
                    'prefix':[],'first_token_support':f['residual_support'] if token is None else [token],
                    'sample_count':20,'role':'residual' if token is None else 'conditional','position':0,'token':token,'block':block}
                oid=task_id(identity)
                if oid not in completion['object_ids']:raise ValueError('Required b0 group missing')
                p=directory/'ensembles'/oid
                if digest(p/'manifest.json')!=completion['manifest_sha256'][oid]:raise ValueError('Source manifest changed')
                m,a=read_object(p)
                if m['identity']!=identity:raise ValueError('Wrong raw group identity')
                pair.append(a['values']);inputs.append({'window_id':wid,'object_id':oid,'manifest_sha256':completion['manifest_sha256'][oid]})
            groups.append(np.concatenate(pair));weights.append(f['residual_mass'] if token is None else f['probabilities'][str(token)])
        rows.append({'window_id':wid,**same_partition_distances(groups,weights,tokens.index(f['greedy']),r['context_iqr'])})
        if (i+1)%80==0:print('WEIGHTING',i+1,flush=True)
    frame=frame.merge(pd.DataFrame(rows),on='window_id',validate='one_to_one');csv(pending/'features.csv',rows)
    core=cfg['core_features'];metrics=[];comparisons=[];predictions=[];fits=[]
    all_scores={};initial_predictions=pd.read_csv(offline/'H1_predictions.csv')
    for population,data in [('full',frame),('extra_MC_subset',frame[frame['matched_cost_member']].copy())]:
        methods={'b0_uniform_groups':core+['b0_uniform_groups'],'b0_q_groups':core+['b0_q_groups']}
        if population=='extra_MC_subset':methods.update({name:core+[feature] for name,feature in [('task_numeric','late_abs_deviation'),('full_suffix_generic','W1_weighted_full'),('within','late_mean_within')]})
        train=data['split'].eq('train').to_numpy();val=data['split'].eq('validation').to_numpy()
        for target in ('MASE','MAE_IQR'):
            y=data[target].to_numpy()
            for method,columns in methods.items():
                x=data[columns].to_numpy();fit=fit_ridge(x[train],y[train],x[val],y[val],x,cfg['ridge_alphas'],clip_z=cfg['training_z_bound'])
                scores=fit['prediction'];all_scores[method]=scores;fits.append({'population':population,'target':target,'method':method,'features':columns,**fit})
                for j,(_,r) in enumerate(data.iterrows()):predictions.append({'population':population,'target':target,'method':method,'window_id':r['window_id'],'score':scores[j]})
                for cohort,mask in [('internal',data['split'].eq('test').to_numpy()),('Weather_OOD',data['split'].eq('ood_test').to_numpy())]:
                    for dataset,keep in [('ALL',mask),*[(d,mask&data['dataset_id'].eq(d).to_numpy()) for d in sorted(data.loc[mask,'dataset_id'].unique())]]:
                        metrics.append({'population':population,'target':target,'method':method,'cohort':cohort,'dataset_id':dataset,'feature_count':len(columns),**ranking_metrics(scores[keep],y[keep])})
            pairs=[('b0_q_groups','b0_uniform_groups')]
            if population=='extra_MC_subset':
                base=initial_predictions[(initial_predictions['population']==population)&(initial_predictions['target']==target)&(initial_predictions['method']=='extra_natural')].set_index('window_id')
                all_scores['extra_natural']=base.loc[data['window_id'],'score'].to_numpy()
                pairs += [(m,'extra_natural') for m in methods]
            for method,baseline in pairs:
                a,b=all_scores[method],all_scores[baseline]
                for cohort,mask in [('internal',data['split'].eq('test').to_numpy()),('Weather_OOD',data['split'].eq('ood_test').to_numpy())]:
                    comparisons.append({'population':population,'target':target,'method':method,'baseline':baseline,'cohort':cohort,
                        'delta_NEAURC':ranking_metrics(a[mask],y[mask])['NEAURC']-ranking_metrics(b[mask],y[mask])['NEAURC'],
                        **bootstrap_effect(a[mask],b[mask],y[mask],data.loc[mask,'dataset_id'],cfg['seed'],cfg['bootstrap_repeats'])})
    prevalence=frame.groupby(['dataset_id','split'],as_index=False).agg(N=('window_id','size'),E3_successes=('event_E3_truth','sum'),
        E3_event_rate=('event_E3_truth','mean'),natural_model_probability=('event_E3_natural','mean'),b0_model_probability=('event_E3_probability_b0','mean'))
    csv(pending/'event_prevalence_by_split.csv',prevalence);csv(pending/'risk_metrics.csv',metrics);csv(pending/'comparisons.csv',comparisons);csv(pending/'predictions.csv',predictions)
    save(pending/'fits.json',fits);save(pending/'raw_inputs.json',inputs)
    save(pending/'manifest.json',{'status':'complete','wall_seconds':time.perf_counter()-start,'cpu_seconds':time.process_time()-cpu,
        'source_sha256':digest(__file__),'new_model_queries':0,'raw_b0_objects':len(inputs),'windows':len(frame)})
    save(pending/'complete.json',{'status':'complete','files_sha256':{p.name:digest(p) for p in pending.iterdir() if p.is_file()}})
    publish_directory(pending,output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--offline',required=True);parser.add_argument('--output',required=True);a=parser.parse_args()
    main(Path(a.offline).resolve(),Path(a.output).resolve())
