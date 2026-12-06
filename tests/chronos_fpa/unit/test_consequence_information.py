import itertools
import numpy as np
import pytest
from chronos_consequence_information import (energy_cross,rms,witness_scores,label_statistics,conditional_label_test,
    context_impulse,transform,natural_ht_energy,anchored_kernel,fitted_response_kernel)


def test_energy_matches_pairwise_ed_identity_and_score_gain():
    g=[np.array([[0.],[1.]]),np.array([[3.],[5.]])];w=np.array([.8,.2])
    d=energy_cross(g,g,w);ed=2*rms(g[0],g[1]).mean()-rms(g[0],g[0]).mean()-rms(g[1],g[1]).mean()
    assert d['between_energy']==pytest.approx(.8*.2*ed)
    assert d['between_energy']==pytest.approx(d['total_energy']-d['within_energy'])


def test_cross_block_retains_negative_sampling_estimate():
    a=[np.array([[0.]]),np.array([[2.]])];b=list(reversed(a))
    assert energy_cross(a,b,[.5,.5])['between_energy']==pytest.approx(-1)


def test_cached_witness_statistics_equal_literal_relabeling_unequal_counts():
    a=[np.array([[0.],[1.]]),np.array([[3.],[4.]]),np.array([[5.]])]
    b=[np.array([[0.]]),np.array([[2.],[3.]]),np.array([[8.]])];w=[.1,.3,.6]
    scores,labels=witness_scores(a,b,w);pool=np.concatenate(b)
    orders=np.asarray(list(itertools.permutations(range(4))));fast=label_statistics(scores,labels,orders)
    literal=[energy_cross(a,[pool[o[labels==i]] for i in range(3)],w)['between_energy'] for o in orders]
    np.testing.assert_allclose(fast,literal,atol=1e-15)


def test_conditional_test_equal_laws_is_one():
    a=[np.zeros((2,3)),np.zeros((3,3))]
    assert conditional_label_test(a,a,[.2,.8],99,np.random.default_rng(1))['p']==1


def test_residual_uses_each_paths_actual_forced_jump_and_excludes_coordinate():
    a=np.array([[2.,3.,5.],[4.,5.,7.]])
    z=transform(a,0,[1,2],1.,1.,.5,np.ones(3),'persistent')
    np.testing.assert_allclose(z,[[2.,4.],[2.,4.]])
    with pytest.raises(ValueError):transform(a,0,[0,1],1.,1.,.5,np.ones(3),'unchanged')


def test_context_ar_impulse_recursion_and_p_specification():
    x=np.sin(np.arange(512)/6)+.1*np.cos(np.arange(512)/2)
    fit=context_impulse(x,24);assert fit['p']==24 and fit['impulse'][0]==1
    for h in range(1,32):assert fit['impulse'][h]==pytest.approx(sum(fit['beta'][l-1]*fit['impulse'][h-l] for l in range(1,min(24,h)+1)))
    assert context_impulse(x,1)['p']==2


def test_ht_is_exactly_unbiased_including_missing_strata():
    x=np.array([[0.],[3.]]);w=np.array([.8,.2]);truth=energy_cross([x[:1],x[1:]],[x[:1],x[1:]],w)['between_energy']
    expectation=0
    # One observation/block: most repetitions miss a stratum; all retained.
    for i,j in itertools.product(range(2),repeat=2):expectation+=w[i]*w[j]*natural_ht_energy(x[i:i+1],[i],x[j:j+1],[j],w)
    assert expectation==pytest.approx(truth)
    shifted=x+9;expectation_shifted=sum(w[i]*w[j]*natural_ht_energy(shifted[i:i+1],[i],shifted[j:j+1],[j],w) for i,j in itertools.product(range(2),repeat=2))
    assert expectation_shifted==pytest.approx(truth)
    # Finite HT estimates depend on fixed anchor; do not cancel anchor terms.
    assert natural_ht_energy(shifted[:1],[0],shifted[:1],[0],w)!=natural_ht_energy(x[:1],[0],x[:1],[0],w)


def test_kernel_energy_equivalence_for_unit_mass_stratified_groups():
    g=[np.array([[0.],[1.]]),np.array([[3.],[5.]])];w=np.array([.7,.3]);pool=np.concatenate(g);labels=np.array([0,0,1,1]);k=anchored_kernel(pool,pool)
    u=[(labels==i)/2 for i in range(2)];mix=w@np.asarray(u)
    assert 2*(sum(w[i]*(u[i]@k@u[i]) for i in range(2))-mix@k@mix)==pytest.approx(energy_cross(g,g,w)['between_energy'])


def test_fitted_kernel_only_training_cases_enter():
    j=np.array([1.,2.,-3.]);kernel=np.array([.5,-1.,2.]);r=j[:,None]*kernel
    np.testing.assert_allclose(fitted_response_kernel(j,r),kernel)


def test_coarse_residual_partition_is_population_information_lower_bound():
    full=[np.array([[v]]) for v in (0.,1.,4.,8.)]
    coarse=[full[0],full[1],np.concatenate(full[2:])]
    a=energy_cross(full,full,[.25]*4)['between_energy']
    b=energy_cross(coarse,coarse,[.25,.25,.5])['between_energy']
    assert 0<=b<a


def test_known_arp_law_with_mixed_residual_jumps_has_zero_remaining_information():
    impulse=np.cos(np.arange(32)*.3)*.95**np.arange(32);b=9;coords=np.arange(10,32)
    groups=[]
    for jumps in ([0.,0.],[1.,1.],[-2.,3.]):
        paths=np.zeros((2,32));paths[:,b]=jumps;paths[:,coords]=np.asarray(jumps)[:,None]*impulse[coords-b]
        groups.append(transform(paths,b,coords,0.,1.,.5,impulse,'arp'))
    assert energy_cross(groups,groups,[.2,.3,.5])['between_energy']==pytest.approx(0,abs=1e-14)
