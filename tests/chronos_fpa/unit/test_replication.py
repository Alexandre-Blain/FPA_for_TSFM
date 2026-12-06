import itertools
from pathlib import Path
import numpy as np
import pytest
import torch

from chronos_consequence_information import energy_cross, rms
from chronos_replication import (distances, natural_estimators, forced_estimate,
    stratum_matrix, resolution_estimates, partition_labels, allocation_weights,
    integer_allocation, corrected_squared_error)


def test_distance_chunking_matches_literal_ground_distance_and_translation():
    rng=np.random.default_rng(42); a=rng.normal(size=(35,22)); b=rng.normal(size=(17,22))
    np.testing.assert_allclose(distances(a,b),rms(a,b),atol=2e-15)
    np.testing.assert_allclose(distances(a+100,b+100),distances(a,b),atol=2e-14)


@pytest.mark.parametrize('pilot',[None,np.array([[1.],[2.],[5.]])])
def test_full_support_natural_estimators_exact_expectation_with_missing_rare_strata(pilot):
    values=np.array([[0.],[1.],[4.]]); q=np.array([.79,.20,.01])
    truth=energy_cross([x[None] for x in values],[x[None] for x in values],q)['between_energy']
    expectations={key:0. for key in ['natural_ipw_distance','natural_ht_centered','natural_poststratified']}
    for labels in itertools.product(range(3),repeat=4):
        a=np.array(labels[:2]); b=np.array(labels[2:]); probability=float(np.prod(q[list(labels)]))
        result=natural_estimators(values[a],a,values[b],b,q,pilot)
        for key in expectations:
            expectations[key]+=probability*result[key]
    for value in expectations.values():
        assert value==pytest.approx(truth,abs=1e-12)


def test_ipw_pair_variance_matches_exact_enumeration():
    q=np.array([.7,.3]); values=np.array([[0.],[3.]])
    outcomes=[]; probabilities=[]
    for i,j in itertools.product(range(2),repeat=2):
        outcomes.append(natural_estimators(values[i:i+1],[i],values[j:j+1],[j],q)['natural_ipw_distance'])
        probabilities.append(q[i]*q[j])
    mu=np.dot(probabilities,outcomes)
    second=np.dot(probabilities,np.square(outcomes))
    assert mu==pytest.approx(2*.7*.3*3)
    assert second-mu**2==pytest.approx(2*.7*.3*9-mu**2)


def test_missing_tokens_are_not_renormalized_or_treated_as_known_zero_means():
    result=natural_estimators(np.array([[2.]]),[0],np.array([[2.]]),[0],[.9,.1])
    assert result['missing0']==1
    # HT/poststratified signed random-mass terms survive even with zero distance.
    assert result['natural_ht_centered']!=0
    assert result['natural_poststratified']!=0
    result=natural_estimators(np.zeros((1,1)),[0],np.ones((1,1)),[0],[1-1e-14,1e-14])
    assert np.isfinite(result['natural_poststratified'])


def test_forced_unequal_allocation_weights_and_signed_noise():
    left=np.array([[0.],[2.],[4.],[5.],[7.]]); l0=np.array([0,0,1,1,1])
    right=np.array([[1.],[3.],[6.]]); l1=np.array([0,1,1]); q=[.8,.2]
    literal=energy_cross([left[l0==i] for i in range(2)],
                        [right[l1==i] for i in range(2)],q)['between_energy']
    assert forced_estimate(left,l0,right,l1,q)==pytest.approx(literal)
    assert forced_estimate(np.array([[0.],[2.]]),[0,1],
                           np.array([[2.],[0.]]),[0,1],[.5,.5])<0
    with pytest.raises(ValueError):
        forced_estimate(left,l0,right,[0,0,0],q)


def test_independent_within_block_reference_is_unbiased_not_v_statistic():
    q=[.5,.5]; samples=np.array([[0.],[2.],[3.],[5.]]); labels=[0,0,1,1]
    matrix=stratum_matrix(samples,labels,samples,labels,q,within_u=True)
    assert matrix[0,0]==pytest.approx(2.)
    assert matrix[1,1]==pytest.approx(2.)
    assert matrix[0,1]==pytest.approx(3.)
    result=resolution_estimates(samples,labels,samples,labels,q,[0,1],within_u=True)
    assert result['full']==pytest.approx(.5)
    assert result['loss']==pytest.approx(0.)


def test_coarse_zero_full_identity_and_deterministic_probability_ties():
    q=[.4,.2,.2,.2]; tokens=[10,20,30,40]
    labels,mass=partition_labels(tokens,q,10,explicit_count=2)
    np.testing.assert_array_equal(labels,[0,1,2,2]); assert mass==pytest.approx(.6)
    labels2,_=partition_labels(tokens,q,10,retained_mass=.6)
    np.testing.assert_array_equal(labels2,labels)
    full,_=partition_labels(tokens,q,10,explicit_count=4)
    np.testing.assert_array_equal(full,[0,1,2,3])


def test_two_stage_allocation_covers_every_stratum_and_uses_pilot_only():
    pilot=np.array([[0.],[1.],[2.],[4.],[7.],[8.]])
    proportions=allocation_weights(pilot,[0,0,1,1,2,2],[.6,.3,.1])
    assert proportions.sum()==pytest.approx(1.)
    assert np.min(proportions)>=.25/3
    n=integer_allocation(31,proportions)
    assert n.sum()==31 and np.min(n)>=2
    with pytest.raises(ValueError):integer_allocation(5,proportions)


def test_reference_product_mse_identity_and_signed_finite_realization():
    estimate=np.array([1.,3.]); r0=np.array([0.,4.]); r1=np.array([1.,3.])
    outcomes=[corrected_squared_error(a,b,c) for a,b,c in itertools.product(estimate,r0,r1)]
    # All three means=2, Var(estimate)=1, independent Cartesian product.
    assert np.mean(outcomes)==pytest.approx(1.)
    assert corrected_squared_error(1.,0.,2.)==-1.


def test_forced_mixed_token_batch_preserves_full_uncached_prefix_conditioning(monkeypatch):
    from transformers import T5Config,T5ForConditionalGeneration
    from types import SimpleNamespace
    from chronos_exploratory import CachedDecoder
    import collect_chronos_replication as collection
    from collect_chronos_replication import sample_forced_vector
    torch.manual_seed(7)
    model=T5ForConditionalGeneration(T5Config(vocab_size=64,d_model=16,d_ff=32,
        num_layers=1,num_decoder_layers=1,num_heads=2,d_kv=8,dropout_rate=0.,
        decoder_start_token_id=0,pad_token_id=0,eos_token_id=1)).eval()
    config=SimpleNamespace(n_tokens=64,n_special_tokens=2,pad_token_id=0,eos_token_id=1,
                           decoder_start_token_id=0)
    engine=CachedDecoder(model,config,torch.tensor([[2,3,4]]),torch.ones((1,3),dtype=torch.long))
    from chronos_exploratory import policy_probabilities
    q=policy_probabilities(engine.prefix_state(()).logits,config)[0]
    chosen=torch.nonzero(q>0,as_tuple=False).reshape(-1)[:3]
    actual_sampling_logits=[]
    def trace_policy(logits,conf):
        actual_sampling_logits.append(logits.detach().clone())
        return policy_probabilities(logits,conf)
    monkeypatch.setattr(collection,'policy_probabilities',trace_policy)
    paths=sample_forced_vector(engine,chosen,torch.Generator().manual_seed(19),batch_size=2)
    np.testing.assert_array_equal(paths[:,0],chosen)
    assert len(actual_sampling_logits)==1+31*2
    full,_=engine.replay(paths)
    # Check the logits ACTUALLY supplied to multinomial at every later position,
    # including the different-token batch and the partial final batch.
    for batch,(begin,end) in enumerate([(0,2),(2,3)]):
        for t in range(1,32):
            sampled=actual_sampling_logits[1+31*batch+t-1]
            expected=full[begin:end,t]
            torch.testing.assert_close(sampled,expected,atol=3e-6,rtol=3e-6)
            assert torch.equal(policy_probabilities(sampled,config)>0,
                               policy_probabilities(expected,config)>0)
    for row in range(3):
        for t in (0,1,9,31):
            np.testing.assert_allclose(engine.prefix_state(paths[row,:t].tolist()).logits.numpy(),
                                       full[row:row+1,t].numpy(),atol=3e-6,rtol=3e-6)
    # Sampling one branch must not mutate another cached branch.
    before=engine.prefix_state([int(chosen[0])]).logits.clone()
    sample_forced_vector(engine,chosen.flip(0),torch.Generator().manual_seed(20))
    torch.testing.assert_close(engine.prefix_state([int(chosen[0])]).logits,before)


def test_reference_and_benchmark_never_share_objects_or_low32_seed_aliases():
    from chronos_replication import validate_independent_streams
    ref=[(dict(task_id='a',metadata=dict(rng=dict(seed=7))),{})]
    bench=[(dict(task_id='b',metadata=dict(rng=dict(seed=8))),{})]
    assert validate_independent_streams(ref,bench)['shared_objects']==0
    with pytest.raises(ValueError):validate_independent_streams(ref,ref)
    bench[0][0]['metadata']['rng']['seed']=7+2**32
    with pytest.raises(ValueError):validate_independent_streams(ref,bench)


def test_atomic_draw_resume_reuses_raw_object_and_original_cost(monkeypatch,tmp_path):
    import collect_chronos_replication as module
    from ensemble_store import EnsembleStore
    from types import SimpleNamespace
    calls=[]
    def fake_forced(engine,forced,generator,batch_size):
        calls.append(1)
        return torch.as_tensor(np.tile(np.asarray(forced)[:,None],(1,32)),dtype=torch.long)
    monkeypatch.setattr(module,'sample_forced_vector',fake_forced)
    monkeypatch.setattr(module,'decode_token_samples_to_values',lambda tokenizer,tokens,scale:tokens.float())
    c=module.Collector.__new__(module.Collector)
    c.scope=dict(dataset_id='toy',series_id='1',window_id='w',phase='benchmark',policy='q50')
    c.directory=tmp_path;c.store=EnsembleStore(tmp_path/'ensembles',scope=c.scope)
    c.engine=SimpleNamespace(device='cpu');c.tokenizer=None;c.scale=torch.tensor([1.]);c.context=np.zeros(512)
    first=c.draw('rep0',2,[2,3],seed=91)
    cost=(tmp_path/'draw_costs'/f'{first[0]["task_id"]}.json').read_bytes()
    second=c.draw('rep0',2,[2,3],seed=91)
    assert len(calls)==1
    assert first[0]==second[0]
    assert (tmp_path/'draw_costs'/f'{first[0]["task_id"]}.json').read_bytes()==cost
    (tmp_path/'draw_costs'/f'{first[0]["task_id"]}.json').unlink()
    with pytest.raises(RuntimeError,match='preserve'):
        c.draw('rep0',2,[2,3],seed=91)
    assert len(calls)==1


def test_stratified_reference_jackknife_matches_literal_delete_one():
    from chronos_replication_uncertainty import reference_jackknife
    from chronos_full_token_information import between
    x=np.array([[0.],[1.],[2.],[3.],[5.],[6.],[8.]])
    labels=np.array([0,0,0,1,1,1,1]);q=[.8,.2]
    result=reference_jackknife(x,labels,q)
    deleted=[]
    for i in range(len(x)):
        keep=np.arange(len(x))!=i
        matrix=stratum_matrix(x[keep],labels[keep],x[keep],labels[keep],q,within_u=True)
        deleted.append(between(matrix,q))
    np.testing.assert_allclose(result['delete_one_values'],deleted,atol=2e-15)
    expected=0
    for label in (0,1):
        values=np.asarray(deleted)[labels==label];n=len(values)
        expected+=(n-1)/n*np.sum((values-values.mean())**2)
    assert result['variance']==pytest.approx(expected)


def test_reference_u_statistic_exact_bernoulli_expectation():
    from chronos_full_token_information import between
    q=[.8,.2];p=[.1,.9];expectation=0
    for values in itertools.product((0.,2.),repeat=4):
        x=np.array(values)[:,None];labels=[0,0,1,1]
        probability=np.prod([p[label] if value else 1-p[label] for value,label in zip(values,labels)])
        expectation+=probability*between(stratum_matrix(x,labels,x,labels,q,within_u=True),q)
    assert expectation==pytest.approx(4*(.8*.2)*(.9-.1)**2)


def test_coarsening_preserves_marginal_dispersion_but_loses_token_dependence():
    from chronos_full_token_information import coarsen_matrix,between
    groups=[np.array([[v]]) for v in (0.,1.,4.,8.)];q=np.array([.2,.3,.3,.2])
    matrix=energy_cross(groups,groups,q)['matrix']
    coarse,mass=coarsen_matrix(matrix,q,[0,1,2,2])
    assert q@matrix@q==pytest.approx(mass@coarse@mass)
    residual_q=q[2:]/q[2:].sum()
    loss=between(matrix,q)-between(coarse,mass)
    assert loss==pytest.approx(q[2:].sum()*between(matrix[2:,2:],residual_q))
    assert loss>0
