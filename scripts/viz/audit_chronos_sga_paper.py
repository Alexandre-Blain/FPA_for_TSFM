"""Post-result saved-path SGA audit; no model load, no resampling as new draws."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,sys,tempfile,time
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from ensemble_store import read_snapshot
from results_io import publish_directory
from chronos_discovery import sga_author_code
from chronos_sga_audit import audit_metrics,random_ranking_audit,source_bootstrap_random_gap


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def table(p,x):pd.DataFrame(x).to_csv(p,index=False,lineterminator='\n')


def main(source,root):
    begin=time.perf_counter();end=datetime.fromisoformat(load(root/'mission.json')['new_analysis_stop_utc'])
    if datetime.now(timezone.utc)>=end:raise RuntimeError('Audit analysis budget closed')
    destination=root/'diagnostics'
    if destination.exists():raise FileExistsError('Finalized audit exists')
    out=Path(tempfile.mkdtemp(prefix='.diagnostic_pending_',dir=root));inputs={}
    def remember(p):inputs[p.relative_to(ROOT).as_posix()]=sha(p)
    for folder in ['evaluation','calibration','locked_predictions']:
        marker=load(source/folder/'complete.json');assert marker['status']=='complete'
        remember(source/folder/'complete.json')
        for n,h in marker['files'].items():
            p=source/folder/n;assert sha(p)==h;remember(p)
    frame=pd.read_csv(source/'evaluation/benchmark_per_window.csv',float_precision='round_trip')
    cohort=load(source/'test_cohort.json');remember(source/'test_cohort.json')
    with np.load(source/'evaluation/sealed_observed_targets.npz') as data:targets={w:data[w].copy() for w in frame.window_id}
    phases=[];dev=pd.read_csv(source/'calibration/development_features_and_losses.csv',float_precision='round_trip')
    for phase,data in [('train',dev[dev.split.eq('train')]),('validation',dev[dev.split.eq('validation')]),('new_test',frame)]:
        for ds,part in [('ALL',data),*list(data.groupby('dataset_id'))]:
            if len(part)<2:continue
            for name in ['sga','sga_strong','fpa_rq_full','mc_rq_full','sd_mase']:
                phases.append(dict(phase=phase,dataset_id=ds,method=name,**audit_metrics(part[name],part.MASE)))
    table(out/'cohort_phase_metrics.csv',phases)
    nulls=[];sens=[]
    for ds,part in [('ALL',frame),*list(frame.groupby('dataset_id'))]:
        for j,name in enumerate(['sga','sga_strong']):
            seed=2026120800+100*len(nulls)+j
            r=random_ranking_audit(part[name],part.MASE,seed,49999);b=source_bootstrap_random_gap(part[name],part.MASE,seed+1,4999)
            nulls.append(dict(dataset_id=ds,method=name,**r,**{('bootstrap_'+k):v for k,v in b.items()}))
            for i,row in part.iterrows():
                keep=part.index!=i;sens.append(dict(dataset_id=ds,method=name,removed_window=row.window_id,removed_MASE=row.MASE,
                    **audit_metrics(part.loc[keep,name],part.loc[keep,'MASE'])))
    save(out/'random_ranking_and_source_bootstrap.json',nulls)
    table(out/'random_ranking_and_source_bootstrap.csv',nulls);table(out/'leave_one_source_random_gap.csv',sens)
    variants=[];checks=[];per_window=[];graphs=[];identities=[]
    for k,w in enumerate(cohort['windows']):
        if datetime.now(timezone.utc)>=end:raise RuntimeError('Audit analysis ceiling reached; pending evidence retained')
        wid=w['window_id'];d=source/'test_acquisition/test'/wid;m=load(d/'complete.json');remember(d/'complete.json')
        for name,h in m['metadata_sha256'].items():assert sha(d/name)==h
        snap=read_snapshot(d/'ensembles',m['object_ids'],m['scope'])
        assert snap['snapshot_id']==m['snapshot_id'] and snap['manifest_sha256']==m['manifest_sha256']
        records={p['identity']['label']:a for p,a in snap['records']};a=records['common_forecast_N60']['values']
        with np.load(d/'forecast_sga.npz') as z:e=z['top20_entropy'].copy()
        remember(d/'forecast_sga.npz');old=load(d/'forecast_sga.json');remember(d/'forecast_sga.json');extra=load(d/'extra_sga.json');remember(d/'extra_sga.json')
        actual=[]
        for h in [32,24]:
            score=[sga_author_code(a[b:b+20,:h],e[b:b+20,:h],w['seasonal_scale'])['sga_author_code'] for b in [0,20,40]]
            if h==32:
                np.testing.assert_allclose(score,old['scores'],atol=1e-10,rtol=1e-12)
                actual=score
            point=a[:,:h].mean(0);variants.append(dict(window_id=wid,dataset_id=w['dataset_id'],H=h,variant='mean60_graph_mean3x20',
                score=float(np.mean(score)),loss=float(np.mean(abs(targets[wid][:h]-point))/w['seasonal_scale'])))
            for b in range(3):
                values=a[b*20:b*20+20,:h]
                for forecast,point in [('mean20',values.mean(0)),('median20',np.quantile(values,.5,axis=0))]:
                    variants.append(dict(window_id=wid,dataset_id=w['dataset_id'],H=h,variant=f'{forecast}_graph_same20_block{b}',score=score[b],
                        loss=float(np.mean(abs(targets[wid][:h]-point))/w['seasonal_scale'])))
        variants.append(dict(window_id=wid,dataset_id=w['dataset_id'],H=32,variant='median60_graph_mean3x20',score=float(np.mean(actual)),
            loss=float(np.mean(abs(targets[wid]-np.quantile(a,.5,axis=0)))/w['seasonal_scale'])))
        variants.append(dict(window_id=wid,dataset_id=w['dataset_id'],H=32,variant='mean60_single_graph60',
            score=sga_author_code(a,e,w['seasonal_scale'])['sga_author_code'],loss=float(np.mean(abs(targets[wid]-a.mean(0)))/w['seasonal_scale'])))
        all_scores=actual+extra['scores']
        for n in [7,19,35]:
            variants.append(dict(window_id=wid,dataset_id=w['dataset_id'],H=32,variant=f'mean60_graph_mean{n}x20',score=float(np.mean(all_scores[:n])),
                loss=float(np.mean(abs(targets[wid]-a.mean(0)))/w['seasonal_scale'])))
        np.testing.assert_allclose(np.mean(actual),float(frame.set_index('window_id').loc[wid,'sga']),atol=1e-10,rtol=1e-12)
        np.testing.assert_allclose(np.mean(all_scores),float(frame.set_index('window_id').loc[wid,'sga_strong']),atol=1e-10,rtol=1e-12)
        np.testing.assert_allclose(np.mean(abs(targets[wid]-a.mean(0)))/w['seasonal_scale'],float(frame.set_index('window_id').loc[wid,'MASE']),atol=1e-12,rtol=1e-12)
        checks.append(dict(window_id=wid,SGA_error=abs(np.mean(actual)-frame.set_index('window_id').loc[wid,'sga']),paths_verified=sum(len(x['tokens']) for x in records.values()),raw_snapshot=snap['snapshot_id']))
        for j,value in enumerate(all_scores):graphs.append(dict(window_id=wid,dataset_id=w['dataset_id'],graph=j,K=20,score=value,belongs_to_forecast=j<3))
        identities.append(dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],forecast_origin=w['forecast_origin'],
            forecast_origin_utc=pd.Timestamp(w['origin_timestamp_ns'],unit='ns',tz='UTC').isoformat(),seasonal_scale=w['seasonal_scale'],
            target_end_utc=pd.Timestamp(w['origin_timestamp_ns']+31*w['step_ns'],unit='ns',tz='UTC').isoformat(),
            paper_last24_origin_if_same_full_series_utc=pd.Timestamp(w['origin_timestamp_ns']+8*w['step_ns'],unit='ns',tz='UTC').isoformat()))
        if (k+1)%8==0:print('SAVED_PATH_WINDOWS',k+1,flush=True)
    variants=pd.DataFrame(variants);table(out/'forecast_horizon_graph_variants_per_window.csv',variants)
    stats=[]
    for (h,name),v in variants.groupby(['H','variant'],sort=False):
        for ds,part in [('ALL',v),*list(v.groupby('dataset_id'))]:
            for integration in ['trapezoid','discrete']:
                stats.append(dict(H=int(h),variant=name,dataset_id=ds,integration=integration,**audit_metrics(part.score,part.loss),
                    scope='Post-result diagnostic; all variants reported, no selection. H24 is truncated saved H32 paths at original origin, not paper-origin inference.'))
    table(out/'forecast_horizon_graph_variant_metrics.csv',stats);table(out/'real_path_checks.csv',checks)
    table(out/'independent_graph_scores.csv',graphs);table(out/'actual_origins_and_targets.csv',identities)
    traffic=frame[frame.dataset_id.eq('monash_traffic')].copy();traffic['score_rank']=traffic.sga.rank();traffic['loss_rank']=traffic.MASE.rank()
    table(out/'all_traffic_sources.csv',traffic.sort_values('sga'))
    save(out/'input_checksums.json',inputs)
    for n,h in inputs.items():assert sha(ROOT/n)==h
    save(out/'receipt.json',dict(status='complete',seconds=time.perf_counter()-begin,windows=len(checks),methods_selected_after_audit=False,
        new_model_draws=0,model_loaded=False,all_input_checksums_unchanged=True,variant_cells=len(stats),
        scope='Independent data audit using actual completed snapshots; population generalization and published-table reproduction not claimed.'))
    save(out/'complete.json',dict(status='complete',created_utc=datetime.now(timezone.utc).isoformat(),files={p.name:sha(p) for p in out.iterdir() if p.is_file()}))
    publish_directory(out,destination);print('SGA_SAVED_PATH_AUDIT_COMPLETE',len(stats),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--root',required=True,type=Path);a=p.parse_args();main(a.source.resolve(),a.root.resolve())
