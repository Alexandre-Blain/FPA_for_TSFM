import numpy as np
import pytest
from chronos_methodological_features import represent_fork


def example():
    context=np.tile(np.array([0.,1.]),256);greedy=np.zeros(32);point=np.zeros(32)
    f={'b':0,'greedy':0,'selected_tokens':[0,1],'residual_mass':0.,
       'probabilities':{'0':.8,'1':.2},'greedy_prefix_mass':1.}
    records=[]
    for token in (0,1):
        for block in (0,1):
            values=np.zeros((20,32));values[:,0]=100*token;values[:,31]=token
            identity={'role':'conditional','position':0,'token':token,'block':block}
            records.append(({'identity':identity,'metadata':{'generation_seconds':1.}}, {'values':values,'tokens':np.full((20,32),token,dtype=np.int64)}))
    records.append(({'identity':{'role':'null','position':0,'token':0},'metadata':{'generation_seconds':1.}},
                    {'values':np.zeros((20,32)),'tokens':np.zeros((20,32),dtype=np.int64)}))
    return records,f,context,greedy,point


def test_full_suffix_includes_terminal_but_never_forced_coordinate():
    records,f,c,g,p=example();r=represent_fork(records,f,c,g,p)
    assert r['W1_weighted_fixed22']==0
    assert r['W1_weighted_full']==pytest.approx(.2/31)
    assert r['W1_unweighted_full']==pytest.approx(1/31)
    assert r['W1_matched20_full']==pytest.approx(1/31)
    assert r['null20_full']==0
    assert r['late_mean_between']==pytest.approx(.8*.2*(1/8)**2)


def test_task_event_does_not_read_input_forced_coordinate():
    records,f,c,g,p=example();a=represent_fork(records,f,c,g,p)
    for m,arrays in records:arrays['values'][:,0]=-1e8
    b=represent_fork(records,f,c,g,p)
    for key in ('W1_weighted_full','late_mean_between','event_E3_gap','late_abs_deviation'):
        assert b[key]==a[key]


def test_missing_raw_branch_is_error_not_zero_imputation():
    records,f,c,g,p=example()
    with pytest.raises(ValueError,match='Missing independent'):
        represent_fork(records[1:],f,c,g,p)


def test_pure_weighting_ablation_keeps_identical_groups_and_suffix():
    from ablate_chronos_methodological_weights import same_partition_distances
    arrays=[np.full((2,32),value) for value in (0.,2.,10.)]
    for a in arrays:a[:,0]=9999  # Forced coordinate contributes nothing.
    r=same_partition_distances(arrays,[.5,.4,.1],0,1.)
    assert r['b0_uniform_groups']==pytest.approx(4.)
    assert r['b0_q_groups']==pytest.approx(1.8)
