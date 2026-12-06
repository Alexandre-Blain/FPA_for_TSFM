"""Saved-output end-to-end check, with no pretrained model or network."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import numpy as np

from ensemble_store import EnsembleStore,read_snapshot
from results_io import save_json
from chronos_replication import natural_estimators,forced_estimate
from measure_chronos_replication import main as measure_main
from analyze_chronos_replication import main as analyze_main


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def test_saved_pipeline_retains_full_target_and_reproduces_exports(tmp_path):
    run=tmp_path/'run';run.mkdir();windows=[];q=np.array([.6,.3,.1]);tokens=np.array([2,3,4]);serial=100
    for rank in range(12):
        context=(np.sin(np.arange(512)/13)+rank*.01).astype(np.float32)
        iqr=float(np.subtract(*np.percentile(context,[75,25])))
        windows.append(dict(window_id=f'w{rank}',dataset_id=f'synthetic_{rank%4}',series_id=f's{rank}',
            balanced_rank=rank,context_iqr=iqr,lag=2,lag1=.7,
            context_sha256=hashlib.sha256(context.tobytes()).hexdigest(),context=context))
    clean=[{k:v for k,v in w.items() if k!='context'} for w in windows]
    protocol=dict(windows=clean,benchmark_windows=clean[:4],benchmark_repetitions=2,
        benchmark_design=dict(target_seconds=16.),secondary_partitions=dict(explicit_counts=[0,1,2,3],retained_masses=[.5,.9,1.]),
        uncertainty=dict(conditional_bootstrap=19,source_bootstrap=99,benchmark_bootstrap=99,
            seeds=dict(resolution=1,law_tests=2,aggregate=3,benchmark=4)))
    save_json(run/'protocol.json',protocol);save_json(run/'collection_complete.json',dict(status='complete_synthetic'))
    for w in windows:
        identity={k:v for k,v in w.items() if k!='context'};context=w['context']
        for phase in (['reference','benchmark'] if w['balanced_rank']<4 else ['reference']):
            d=run/phase/w['window_id'];d.mkdir(parents=True)
            scope=dict(dataset_id=w['dataset_id'],series_id=w['series_id'],window_id=w['window_id'],phase=phase)
            store=EnsembleStore(d/'ensembles',scope=scope)
            np.savez_compressed(d/'query.npz',p_sel=np.array([[0,0,.5,.3,.1,.1]]))
            save_json(d/'query.json',dict(q50={'2':.6,'3':.3,'4':.1},greedy=2,query_sha256=sha(d/'query.npz')))
            def draw(label,forced=None,count=8):
                nonlocal serial
                serial+=1;rng=np.random.default_rng(serial)
                first=rng.choice(tokens,size=count,p=q) if forced is None else np.asarray(forced)
                t=rng.choice(tokens,size=(len(first),32),p=q);t[:,0]=first
                values=rng.normal(size=(len(first),32))*.1+(first[:,None]-2)*.3+float(context[-1]);values[:,0]=first-2
                arrays=dict(tokens=t.astype(np.int64),values=values,context=context)
                key=dict(scope,label=label,sample_count=len(first),seed=serial)
                return store.put(key,arrays,dict(rng=dict(seed=serial),generation_seconds=1.))
            if phase=='reference':
                for block in (0,1):draw(f'reference_block{block}',np.repeat(tokens,4))
            else:
                for rep in range(2):
                    for method in ('natural','uniform','adaptive'):
                        pilot=draw(f'rep{rep}_{method}_pilot',None if method!='adaptive' else np.repeat(tokens,2))
                        records=[draw(f'rep{rep}_{method}_block{b}',None if method=='natural' else np.repeat(tokens,4)) for b in (0,1)]
                        a,b=[r[1] for r in records];norm=lambda v:(v['values'][:,1:23]-float(context[-1]))/w['context_iqr']
                        la,lb=np.searchsorted(tokens,a['tokens'][:,0]),np.searchsorted(tokens,b['tokens'][:,0])
                        estimates=natural_estimators(norm(a),la,norm(b),lb,q,norm(pilot[1])) if method=='natural' else {
                            method:forced_estimate(norm(a),la,norm(b),lb,q)}
                        save_json(d/f'rep{rep}_{method}.json',dict(total_seconds=16.,paths=sum(len(v[1]['tokens']) for v in [pilot]+records),
                            pilot_paths=len(pilot[1]['tokens']),production_counts0=np.bincount(la,minlength=3).tolist(),
                            production_counts1=np.bincount(lb,minlength=3).tolist(),setup_seconds=.1,generation_seconds=3.,
                            collection_seconds=15.8,allocation_seconds=.01,estimator_seconds=.09,estimates=estimates))
            snapshot=read_snapshot(store.directory)
            save_json(d/'complete.json',dict(scope=scope,snapshot_id=snapshot['snapshot_id'],
                manifest_sha256=snapshot['manifest_sha256'],N_per_block_token=4))
    measures=run/'measurements';measure_main(SimpleNamespace(root=str(run),output=str(measures)))
    first,second=run/'export1',run/'export2'
    for out in (first,second):analyze_main(SimpleNamespace(root=str(run),output=str(out),measurements=str(measures)))
    for path in first.glob('*.csv'):assert sha(path)==sha(second/path.name)
    for name in ('resolution.png','equal_time_error.png'):
        assert sha(first/name)==sha(second/name)
    decision=json.loads((first/'resolution_decision.json').read_text())
    # Three tokens => G/A/residual is already full resolution: no loss to promote.
    assert not decision['pass_gate']
    assert abs(decision['primary_mean_loss_ratio'])<1e-12
    efficiency=json.loads((first/'efficiency_decision.json').read_text())
    assert efficiency['decision']=='indeterminate'  # one source/dataset is insufficient
    assert not efficiency['sufficient_sources']
