"""Saved-output pipeline and complete-only gate checks, synthetic arrays only."""
import json
from datetime import datetime, timezone, timedelta
import numpy as np
import pandas as pd
import pytest
import analyze_chronos_translation_shape as analysis
from chronos_translation_shape import distance_matrix, normalize
from chronos_numerical_partitions import partition


def test_pipeline_independent_training_same_eval_paths_and_frozen_outputs(tmp_path,monkeypatch):
    monkeypatch.setattr(analysis,'ROOT',tmp_path)
    rng=np.random.default_rng(42);root=tmp_path/'new';root.mkdir()
    end=datetime.now(timezone.utc)+timedelta(hours=1)
    analysis.save(root/'sprint_plan.json',dict(hard_deadline_utc=end.isoformat(),new_science_stop_utc=end.isoformat()))
    analysis.save(root/'analysis_protocol.json',{'flexible':{'features':['fixed']}})
    cal=root/'calibration_P';cal.mkdir()
    tokens=np.arange(4)+2000;q=np.array([.4,.3,.2,.1]);values=np.arange(4,dtype=float)
    context=rng.normal(size=128);iqr=float(np.subtract(*np.quantile(context,[.75,.25])))
    paths=rng.normal(size=(2,4,4,32));paths[...,0]=values[None,:,None]
    w=dict(window_id='p',dataset_id='P',series_id='T0',context_iqr=iqr,lag=2,lag1=.3,
           trend_iqr=.02,diff_std_iqr=.6,context_sha256='p_context')
    labs={p:partition(p,tokens,q,values,9,greedy=2000) for p in analysis.POLICIES}
    for family in ('gaussian','pooled','greedy'):
        d=cal/('p_'+family);d.mkdir()
        rows=[dict(repetition=i,**analysis.simulation_statistics(rng.normal(size=(2,4,4,22)),q,0,labs)) for i in range(9)]
        pd.DataFrame(rows).to_csv(d/'null_draws.csv',index=False)
        analysis.save(d/'receipt.json',dict(window_id='p',family=family,N=4))
        analysis.finalize(d)
    analysis.finalize(cal)
    monkeypatch.setattr(analysis,'read',lambda *args:(tokens,q,values,paths,context,0,labs,{'object_ids':['a','b'],'reference_complete_sha256':'test'}))
    monkeypatch.setattr(analysis,'windows',lambda c:[(tmp_path,w)] if c=='P' else [])
    train=[]
    for i in range(3):
        f=rng.normal(size=(4,6));f[0]=0
        train.append(dict(w=dict(dataset_id='R',context_sha256='r'+str(i)),source='R/T'+str(i),
                          features=f,response=rng.normal(size=(4,22)),q=q))
    monkeypatch.setattr(analysis,'training_data',lambda:train)
    historical=tmp_path/'historical';monkeypatch.setattr(analysis,'P_ROOT',historical)
    hist=historical/'prospective_analysis_v1/contexts/P_p/matrices';hist.mkdir(parents=True)
    for name,coords in analysis.COORDS.items():
        z=normalize(paths,context,iqr,coords)
        np.savez_compressed(hist/(name+'_cross01.npz'),matrix=distance_matrix(z[0],z[1]))
    analysis.analyze(root,'P');out=root/'analysis_P/p';analysis.checked(out)
    methods=pd.read_csv(out/'methods.csv')
    assert set(methods.method)=={'unchanged','AR','flexible','centered','standardized'}
    assert methods.loc[methods.method=='centered','independent_block_mean_MSE'].isna().all()
    with np.load(out/'strict22_centered_U1.npz') as data:
        z=normalize(paths,context,iqr,np.arange(1,23))
        np.testing.assert_allclose(data['matrix'],distance_matrix(z[1]-z[0].mean(1)[:,None,:]),atol=1e-12)
        assert data['coordinates'][0]==1 and data['coordinates'][-1]==22
    before=(out/'methods.csv').read_bytes();analysis.analyze(root,'P')
    assert before==(out/'methods.csv').read_bytes()
    import review_chronos_translation_shape as review
    review.main(root)
    panel=pd.read_csv(root/'review/panel_methods.csv')
    assert len(panel)==10
    null=pd.read_csv(root/'review/null_quantiles_panel.csv')
    assert set(null.family)=={'gaussian','pooled','greedy'}
    assert (null.repetitions==9).all()
    analysis.checked(root/'review')
    (out/'methods.csv').write_text('corrupt')
    with pytest.raises(ValueError,match='changed'):analysis.checked(out)


def test_analysis_refuses_missing_primary_null_before_reading_data(tmp_path,monkeypatch):
    end=datetime.now(timezone.utc)+timedelta(hours=1)
    analysis.save(tmp_path/'sprint_plan.json',dict(hard_deadline_utc=end.isoformat(),new_science_stop_utc=end.isoformat()))
    monkeypatch.setattr(analysis,'training_data',lambda:pytest.fail('must not inspect new effects before calibration'))
    with pytest.raises(RuntimeError,match='calibration'):analysis.analyze(tmp_path,'P')


def test_known_translation_power_array_broadcast_and_disjoint_half_controls():
    rng=np.random.default_rng(23);z=rng.normal(size=(2,4,8,22));q=np.array([.4,.3,.2,.1])
    shift=np.arange(4)[:,None]*np.exp(-np.arange(1,23)/8)[None,:]
    translated=z+shift[None,:,None,:]
    labels={'all':np.arange(4)}
    a=analysis.simulation_statistics(z,q,0,labels)
    b=analysis.simulation_statistics(translated,q,0,labels)
    for key in a:assert a[key]==pytest.approx(b[key],abs=1e-10)
    control,real=analysis.matched_pair_control(z,q,0,labels)
    assert len(control)==8 and all(c['N']==4 for c in control)
    assert len(real)==2 and all(r['N']==4 for r in real)
    assert all(c['scope'].startswith('same-token pair only') for c in control)


def test_query_policy_comparison_uses_float64_normalization(tmp_path,monkeypatch):
    t=np.arange(4)+2;raw=np.zeros(8,np.float32);raw[t]=[.1,.2,.3,.4]
    q=raw[t].astype(float);q/=q.sum();values=np.arange(4,dtype=float)
    paths=np.ones((2,4,4,32));paths[...,0]=values[None,:,None];context=np.arange(512,dtype=float)
    receipt=dict(object_ids=['a','b'],reference_complete_sha256='test')
    monkeypatch.setattr(analysis,'read_reference',lambda *args:(t,q,values,q,paths,context,receipt))
    d=tmp_path/'reference/w';d.mkdir(parents=True)
    policy='q50_valid_mask_T1_topk50_ties_topp1'
    analysis.save(d/'query.json',dict(greedy=2,scope=dict(model_revision='bd6a4fde8403b8469acd0abd52852b29dbe61c7b',policy=policy)))
    np.savez_compressed(d/'query.npz',q50_raw=raw)
    for b,oid in enumerate(['a','b']):
        p=d/'ensembles'/oid;p.mkdir(parents=True)
        analysis.save(p/'manifest.json',dict(identity=dict(sample_count=16,forced_tokens=np.repeat(t,4).tolist(),
            seed=b,label='reference_block'+str(b)),metadata=dict(complete_prefix_conditioning=True,policy=policy)))
    actual=analysis.read('P',tmp_path,dict(window_id='w'))
    np.testing.assert_array_equal(actual[1],q)
    np.savez_compressed(d/'query.npz',q50_raw=np.ones(8,np.float32)/8)
    with pytest.raises(ValueError,match='support/weights'):analysis.read('P',tmp_path,dict(window_id='w'))


def test_panel_retention_requires_group_to_clear_its_own_noise():
    import review_chronos_translation_shape as review
    rows=[]
    for family in ('pooled','greedy'):
        rows.extend([dict(cohort='P',support='strict22',calibration='common_law',family=family,
                          metric='center_B',observed=.1,q975=.05),
                     dict(cohort='P',support='strict22',calibration='common_law',family=family,
                          metric='center_B_numeric_quantile',observed=.01,q975=.02)])
    frame=pd.DataFrame(rows)
    assert review.retention_reportable(frame,'P','strict22','centered','numeric_quantile')==(True,False,False)
    frame.loc[frame.metric=='center_B_numeric_quantile','observed']=.03
    assert review.retention_reportable(frame,'P','strict22','centered','numeric_quantile')==(True,True,True)
    frame=frame[frame.family=='pooled']
    assert review.retention_reportable(frame,'P','strict22','centered','numeric_quantile')==(False,False,False)
