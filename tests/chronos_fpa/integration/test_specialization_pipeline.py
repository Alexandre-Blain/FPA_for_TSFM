from pathlib import Path
import json
import numpy as np
import pytest
import analyze_chronos_specialization as analysis
from chronos_numerical_partitions import score


def test_token_chunked_geometry_u_and_paired_jackknife_match_bruteforce():
    from chronos_replication import stratum_matrix
    rng=np.random.default_rng(42);z=rng.normal(size=(2,3,4,2));q=np.array([.5,.3,.2]);labels=np.repeat(np.arange(3),4)
    m,r0,r1=analysis.geometry(z)
    for block in (0,1):
        expected=stratum_matrix(z[block].reshape(-1,2),labels,z[block].reshape(-1,2),labels,q,within_u=True)
        np.testing.assert_allclose(m['U'+str(block)],expected,atol=1e-14)
    labs=np.array([0,0,1]);coeff=analysis.coefficient(q,labs);se=analysis.conditional_se(m['cross01'],r0,r1,q,coeff)
    variance=0.
    for block in (0,1):
        for i in range(3):
            leaves=[]
            for path in range(4):
                groups=[[z[b,j] for j in range(3)] for b in (0,1)]
                groups[block][i]=np.delete(groups[block][i],path,axis=0)
                mat=np.array([[analysis.rms(a,b).mean() for b in groups[1]] for a in groups[0]])
                leaves.append(score(mat,q,labs)['B_group_over_T'])
            variance+=3/4*np.sum((leaves-np.mean(leaves))**2)
    assert se==pytest.approx(np.sqrt(variance),abs=1e-14)


def test_saved_context_exports_exact_labels_and_ignores_pending(tmp_path,monkeypatch):
    rng=np.random.default_rng(33);tokens=np.arange(4)+2;q=np.array([.4,.3,.2,.1]);values=np.array([2.,-1.,4.,0.])
    paths=rng.normal(size=(2,4,4,32));paths[:,:,:,0]=values[None,:,None];context=np.arange(512,dtype=np.float32)
    w=dict(window_id='w',dataset_id='test',series_id='T000001',context_iqr=2.,context_sha256='fake')
    reference=tmp_path/'raw/full_token_reference/w';reference.mkdir(parents=True)
    (reference/'design.json').write_text(json.dumps(dict(greedy=2,alternative=3)))
    monkeypatch.setattr(analysis,'read_reference',lambda *args:(tokens,q,values,q,paths,context,dict(reference_complete_sha256='test',object_ids=['a','b'],N_per_block_token=4,paths=32)))
    out=tmp_path/'output';d=out/'contexts/C_w';d.mkdir(parents=True)
    analysis.analyze_context('C',tmp_path/'raw',w,d);analysis.finalize(d)
    (out/'contexts/.pending-crash').mkdir();(out/'contexts/.pending-crash/partitions.csv').write_text('invalid unpublished data')
    assert analysis.finalized_contexts(out)==[d]
    with np.load(d/'matrices/strict22_cross01.npz') as data:
        assert data['coordinates'][0]==1 and data['coordinates'][-1]==22
        np.testing.assert_array_equal(data['tokens'],tokens)
        np.testing.assert_array_equal(data['decoded_values'],values)
    meta=analysis.load(d/'metadata.json');matrices={}
    for support in analysis.SUPPORTS:
        matrices[support]={}
        for block in ('cross01','U0','U1'):
            with np.load(d/'matrices'/f'{support}_{block}.npz') as f:matrices[support][block]=f['matrix']
    original=(d/'partitions.csv').read_bytes();analysis.analyze_matrices(meta,matrices,d)
    assert (d/'partitions.csv').read_bytes()==original
    (d/'partitions.csv').write_text('corrupted')
    with pytest.raises(ValueError,match='checksum'):analysis.finalized_contexts(out)


@pytest.mark.parametrize('name',['numeric_quantile','natural','uniform_full'])
@pytest.mark.parametrize('standalone_cost',[False,True])
def test_group_collector_method_uses_frozen_exact_minimum_and_resumes(tmp_path,monkeypatch,name,standalone_cost):
    import collect_chronos_specialization as collector
    from results_io import save_json
    import hashlib
    class Fake:
        directory=tmp_path;window={'balanced_rank':0,'window_id':'test'}
        tokens=np.array([2,3,4]);probabilities=np.array([.7,.2,.1]);greedy=2
        def __init__(self):self.calls=[]
        def reset_engine(self):pass
        def normalized(self,a):return a['values'][:,1:23]
        def labels(self,a):return np.searchsorted(self.tokens,a['tokens'][:,0])
        def draw(self,label,count,forced=None,seed=0):
            self.calls.append(label);rng=np.random.default_rng(seed)
            first=rng.choice(self.tokens,count,p=self.probabilities) if forced is None else forced
            tokens=np.tile(np.array(first)[:,None],(1,32));values=tokens.astype(float)+rng.normal(size=tokens.shape)
            task=hashlib.sha256(label.encode()).hexdigest();cost=tmp_path/'draw_costs'/f'{task}.json';cost.parent.mkdir(exist_ok=True)
            save_json(cost,dict(collection_seconds=count*.2,generation_seconds=count*.2))
            return dict(task_id=task,metadata=dict(generation_seconds=count*.2)),dict(tokens=tokens,values=values)
    c=Fake();monkeypatch.setattr(collector,'decoded_values',lambda c:np.array([-1.,0.,1.]))
    protocol=dict(benchmark_methods=['numeric_quantile','prob_top','numeric_dp','natural','uniform_full'],evaluated_partitions=['numeric_quantile','prob_top','numeric_dp'],target_seconds=16.,timing_factor={name:1.},estimator_reserve_seconds=.4)
    if standalone_cost:
        from collect_chronos_grouped_benchmark import method
    else:method=collector.method
    result=method(c,0,name,protocol,0.)
    assert result['status']=='complete' and result['allocation']['status']=='frozen_before_final_draws'
    assert min(result['allocation']['counts'])>=2 and result['allocation']['minimum_partial_batch']
    assert len(c.calls)==3
    same=method(c,0,name,protocol,0.)
    assert same==result and len(c.calls)==3
    if standalone_cost and name=='natural':
        assert result['total_seconds_by_target']['full']<result['research_total_seconds']
        assert set(result['total_seconds_by_target'])=={'full','numeric_quantile','prob_top','numeric_dp'}
