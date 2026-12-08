"""Compact reproducible tables; excludes model-generated raw trajectory pools."""
from pathlib import Path
import argparse,sys,tempfile
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from analyze_chronos_task_risk import load,sha,save,csv,checked,finalize
from chronos_task_risk import robust_design


def main(root):
    checked(root/'evaluation');checked(root/'locked_predictions');checked(root/'calibration')
    destination=root/'compact_exports'
    if destination.exists():raise FileExistsError('Compact export already finalized')
    out=Path(tempfile.mkdtemp(prefix='.compact_pending_',dir=root));policy=[];groups=[]
    cohort=load(root/'test_cohort.json');metadata=[];components=load(root/'locked_predictions/group_components.json')
    byid={x['window_id']:x for x in components};manifest=load(root/'manifest.json')
    targets=pd.read_csv(root/'evaluation/target_alignment_and_exclusions.csv').set_index('window_id')
    for w in cohort['windows']:
        wid=w['window_id'];d=root/'test_acquisition/test'/wid;result=load(d/'result.json');a=result['allocation']
        with np.load(d/'query.npz') as data:p=data['p_sel'][0].copy()
        for i,token in enumerate(a['token_ids']):
            g=a['group_labels'][i]
            policy.append(dict(window_id=wid,token_id=token,decoded_value=a['decoded_values'][i],q50=a['q50'][i],p_sel_untruncated=float(p[token]),
                group=g,group_mass=a['masses'][g],policy='numeric_dp_K5;q50 valid,T1,topk50 ties,topp1',token_dtype='int64'))
        for scope,pair in byid[wid]['components'].items():
            for arm,c in pair.items():
                means=c.get('r_g',c.get('r_g_HT'))
                for g,m in enumerate(means):
                    groups.append(dict(window_id=wid,dataset_id=w['dataset_id'],support=scope,arm=arm,group=g,q_mass=a['masses'][g],r_g=m,
                        r_g_A=c.get('r_g_A',[None]*len(means))[g],r_g_B=c.get('r_g_B',[None]*len(means))[g],
                        n_A=c['counts_A'][g],n_B=c['counts_B'][g],r_q=c['r_q'],r_q_SE=c['r_q_SE'],V_between=c['between'],V_total=c['total'],S_loss=c['S_loss'],
                        legacy_V_between=c['legacy_between'],control_variate_baseline=c.get('control_variate_baseline'),
                        missing_mass_A=c.get('missing_mass_A',0),missing_mass_B=c.get('missing_mass_B',0),
                        mean_scope='Exact forced group mean' if arm=='forced' else 'Fixed-forecast-control-variate HT group mean; absent groups not renormalized'))
        metadata.append(dict(**{k:w[k] for k in ['window_id','dataset_id','series_id','split','forecast_origin','source_file','source_sha256','context_sha256','seasonal_scale','context_iqr','lag']},
            checkpoint=manifest['checkpoint'],C=512,H=32,b=0,forecast_N=60,forecast_sha256=result['forecast_sha256'],forecast_dtype=result['forecast_dtype'],
            future_sha256=targets.loc[wid,'future_sha256'],test_model_source_freeze_id=result.get('scope',{}).get('source_freeze_id',load(d/'complete.json')['scope']['source_freeze_id']),
            first_logits_saved=True,full_sampled_logits_saved=False,authentic_natural_path_entropy_saved=True,activations_saved=False))
    csv(out/'token_group_sampling_policy.csv',policy);csv(out/'conditional_loss_group_estimates.csv',groups);csv(out/'benchmark_window_provenance.csv',metadata)
    development=pd.read_csv(root/'calibration/development_features_and_losses.csv',float_precision='round_trip');train=development.split.eq('train');models=load(root/'calibration/models.json');selection=load(root/'calibration/selection.json');rows=[]
    for name,item in models.items():
        model=item['model'];z,_=robust_design(development.loc[train,item['features']].to_numpy(),model['preprocessing']);z=z-z.mean(0);gram=z.T@z
        df=1+np.trace(np.linalg.solve(gram+model['alpha']*np.eye(len(gram)),gram))
        rows.append(dict(method=name,raw_features=len(item['features']),design_columns=model['design_columns'],train_design_rank=int(np.linalg.matrix_rank(z)),effective_ridge_df=float(df),
            alpha=model['alpha'],validation_raw_MSE=model['validation_raw_MSE'],fit_seconds=item['fit_seconds'],features=';'.join(item['features']),
            selected_primary=name==selection['primary_candidate'],selected_passive=name==selection['primary_baseline'],target='raw_MASE',train_N=80,validation_N=32,
            preprocessing='train median/IQR, fallbackstd-or1, zbound8, missing indicators, nonnegative final risk prediction; raw loss never clipped'))
    csv(out/'risk_calibration_model_selection.csv',rows)
    attempts=[]
    for p in sorted((root/'attempts').glob('*.json')):
        a=load(p);attempts.append({k:a.get(k) for k in ['kind','stage','start_utc','end_utc','status','wall_seconds','peak_job_memory_bytes','exit_code']})
    csv(out/'measured_process_attempts.csv',attempts)
    timing=[]
    costmap={x['window_id']:x for x in load(root/'locked_predictions/component_costs.json')}
    for p in sorted((root/'window_timing/test').glob('*.json')):
        t=load(p);c=costmap[t['window_id']]
        measured=sum(c[k] for k in ['setup_seconds','allocation_seconds','forecast_seconds','sga_original_seconds','sga_extra_replay_seconds','sga_extra_graph_seconds','feature_seconds'])+c['forced']['wall_seconds']+c['natural']['wall_seconds']
        timing.append(dict(window_id=t['window_id'],dataset_id=t['dataset_id'],total_joint_acquisition_seconds=t['wall_seconds'],sum_measured_acquisition_components=measured,
            residual_publication_parity_and_unseparated_overhead_seconds=t['wall_seconds']-measured if t['wall_seconds'] is not None else None,
            scope='Whole window through atomic finalization; physical combined acquisition includes both arms. Per-method tables are explicitly component reconstructions, not standalone reruns.'))
    csv(out/'joint_end_to_end_acquisition_costs.csv',timing)
    v=load(root/'evaluation/verdicts.json');csv(out/'task_risk_result_summary.csv',[v])
    save(out/'receipt.json',dict(status='complete',source_evaluation_sha256=sha(root/'evaluation/complete.json'),new_model_draws=0,
        token_rows=len(policy),group_rows=len(groups),source_windows=len(metadata),raw_generated_trajectory_pools_included=False))
    finalize(out,destination);print('COMPACT_EXPORT_COMPLETE',len(metadata),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);main(p.parse_args().root.resolve())
