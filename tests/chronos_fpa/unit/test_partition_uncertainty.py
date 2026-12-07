import numpy as np
import pytest
from chronos_partition_uncertainty import reference_covariance
from chronos_replication import stratum_matrix
from analyze_chronos_specialization import coefficient


def test_joint_coarse_reference_jackknife_matches_literal_singleton_deletions():
    rng=np.random.default_rng(42);groups=[rng.normal(size=(4,2)),rng.normal(size=(5,2)),rng.normal(size=(3,2))];q=np.array([.65,.3,.05]);cs=np.array([coefficient(q)-np.diag(q),coefficient(q,np.array([0,0,1])),coefficient(q,np.array([0,0,0]))]);result=reference_covariance(groups,cs)
    covariance=np.zeros((3,3))
    for i,a in enumerate(groups):
        values=[]
        for path in range(len(a)):
            g=[v.copy() for v in groups];g[i]=np.delete(g[i],path,axis=0);x=np.concatenate(g);labels=np.repeat(np.arange(3),list(map(len,g)))
            matrix=stratum_matrix(x,labels,x,labels,q,within_u=True);values.append(np.einsum('tij,ij->t',cs,matrix))
        values=np.array(values);centered=values-values.mean(0);covariance+=(len(a)-1)/len(a)*(centered.T@centered)
        np.testing.assert_allclose(values-result['values'],result['delete_one_changes'][i],atol=2e-15)
    np.testing.assert_allclose(result['covariance'],covariance,atol=2e-15)
    assert result['SE'][2]==0 and covariance[0,1]!=0
    assert np.min(np.linalg.eigvalsh(covariance))>=-1e-14
    with pytest.raises(ValueError):reference_covariance([np.zeros((2,1))],np.zeros((1,1)))


def test_benchmark_shared_reference_and_natural_indices_cancel_duplicate_estimators():
    from review_chronos_specialization import bootstrap_errors
    estimates=np.array([[[0.,1.,2.],[1.,2.,3.]],[[0.,1.,2.],[1.,2.,3.]]]);r0=np.array([.5,2.]);r1=np.array([1.,1.5]);se=np.array([.1,.2])
    corrected,naive=bootstrap_errors(estimates,r0,r1,se,se,['a','b'],39,42)
    np.testing.assert_array_equal(corrected[:,0],corrected[:,1]);np.testing.assert_array_equal(naive[:,0],naive[:,1])
    fixed,_=bootstrap_errors(estimates,r0,r1,se,se,['a','b'],39,42,source=False,repetitions=False,reference_scale=0.)
    expected=np.mean((estimates-r0[None,:,None])*(estimates-r1[None,:,None]),axis=(1,2))
    np.testing.assert_allclose(fixed,np.broadcast_to(expected,fixed.shape))


def test_timing_ties_use_natural_q_not_equal_forced_token_counts():
    from characterize_chronos_specialization import weighted_timing_diagnostics
    paths=np.zeros((2,2,3,32));paths[:,1,:,:]=np.arange(32)[None,None,:]
    result=weighted_timing_diagnostics(paths,np.zeros(512),1.,np.array([.9,.1]))
    assert result['argmax_ties']==pytest.approx(.9)
    assert result['argmin_ties']==pytest.approx(.9)
