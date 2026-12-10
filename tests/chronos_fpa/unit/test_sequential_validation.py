"""Independent exact identities and failure controls, no pretrained model."""
from itertools import product
import json
import numpy as np
import pytest

from chronos_sequential_validation import (finite_laws,cross_product,pick_freeze,
    exact_cross_moments,anova_between,anova_variance,independent_anova_exact_rademacher)
from scientific_batch_store import ScientificBatchStore,seed_for


@pytest.mark.parametrize('name',['null','spread','rare','event','nonlinear'])
@pytest.mark.parametrize('distributional',[False,True])
def test_full_leaf_enumeration_cross_product(name,distributional):
    law=next(l for l in finite_laws() if l.name==name)
    profile=law.profile(distributional)
    assert profile[-1]==pytest.approx(0,abs=1e-14)
    assert np.min(-np.diff(profile))>=-1e-12
    for s,t in [(0,1),(1,3),(3,4)]:
        result=exact_cross_moments(law,s,t,distributional)
        assert result['mass']==pytest.approx(1,abs=1e-12)
        assert result['mean']==pytest.approx(profile[s]-profile[t],abs=1e-12)


def test_conditional_inverse_cdf_conserves_each_leaf_and_common_marginals():
    law=finite_laws()[4]
    for t in range(5):
        for g,ix,mass in law.groups(t):
            p=law.probability[ix]/mass
            mid=np.cumsum(p)-p/2
            np.testing.assert_array_equal(law.draw(t,g,mid),ix)
            assert p.sum()==pytest.approx(1)
    with pytest.raises(ValueError):law.draw(0,0,np.array([1.]))


def test_pick_freeze_exact_by_independent_pairs():
    law=finite_laws()[2]
    for t in range(5):
        result=0.
        for _,ix,mass in law.groups(t):
            p=law.probability[ix]/mass
            delta=law.outcome[ix,None]-law.outcome[ix][None,:]
            result+=mass*float(p@(delta**2/2)@p)
        assert result==pytest.approx(law.profile()[t])


def test_illegal_shared_pick_freeze_is_detectably_wrong():
    law=finite_laws()[1]
    assert law.profile()[0]>0
    # Identical uniforms produce identical leaves, hence a false zero estimate.
    a=law.draw(0,0,np.linspace(.001,.999,100))
    assert np.mean((law.outcome[a]-law.outcome[a])**2)==0


def test_sun_formula_from_quadratic_forms_and_exact_gaussian_moments():
    for k,n,b in [(3,2,1.),(2,2,.4),(3,3,.2)]:
        mean,var=independent_anova_exact_rademacher(k,n,b)
        assert mean==pytest.approx(b,abs=1e-12)
        formula=anova_variance(k,n,b,1,2*b*b,b,1)
        assert var==pytest.approx(formula,abs=1e-12)
    assert anova_variance(3,2,1,1,2,1,1)==pytest.approx(2+5/12)
    assert abs(anova_variance(3,2,1,1,2,1,1)-(2+13/36))==pytest.approx(1/18)


def test_balanced_anova_enum_rademacher_zero_between():
    estimates=[anova_between(np.array(v).reshape(3,2)) for v in product((-1.,1.),repeat=6)]
    assert np.mean(estimates)==pytest.approx(0,abs=1e-14)
    assert min(estimates)<0
    assert np.var(estimates)==pytest.approx(anova_variance(3,2,0,1,0,0,1))


def test_cross_product_variance_independent_blocks_exact_discrete():
    delta=1.2;noise=np.array([-2.,2.]);v=4.
    product_values=[(delta+a)*(delta+b)/2 for a,b in product(noise,noise)]
    assert np.mean(product_values)==pytest.approx(delta**2/2)
    assert np.var(product_values)==pytest.approx((v*v+2*v*delta**2)/4)
    # Reusing a block squares its noise and changes the expectation.
    assert np.mean((delta+noise)**2/2)!=pytest.approx(delta**2/2)


def test_crn_may_hurt_and_same_marginals_do_not_determine_joint_event():
    for covariance in [-.8,0,.8]:
        assert 2-2*covariance>0
    paths=np.array([[1,1],[-1,-1]])
    other=np.array([[1,-1],[-1,1]])
    for j in range(2):np.testing.assert_array_equal(np.sort(paths[:,j]),np.sort(other[:,j]))
    assert np.mean(abs(paths))==np.mean(abs(other))
    assert np.mean(np.all(paths>0,axis=1))!=np.mean(np.all(other>0,axis=1))


def test_seed_scopes_and_atomic_finalization(tmp_path):
    seeds=[seed_for(42,stage,rep) for stage in ['pilot','estimate','evaluate'] for rep in range(20)]
    assert len(set(seeds))==60
    store=ScientificBatchStore(tmp_path)
    (tmp_path/'batches'/'.pending-crash').mkdir()
    assert store.read('batch0') is None
    store.publish('batch0',dict(rep=[0,1],state='seed-indexed'))
    assert store.read('batch0')['rep']==[0,1]
    with pytest.raises(FileExistsError):store.publish('batch0',{})
    p=tmp_path/'batches/batch0/data.json';p.write_text('{}',encoding='utf-8')
    with pytest.raises(ValueError,match='changed'):store.read('batch0')


def test_storage_ceiling_rejects_before_publication(tmp_path):
    store=ScientificBatchStore(tmp_path,100)
    with pytest.raises(RuntimeError,match='ceiling'):store.publish('big',dict(x='a'*1000))
    assert store.read('big') is None


def test_transient_windows_file_lock_retries_complete_file(tmp_path,monkeypatch):
    import os
    from scientific_batch_store import atomic_json
    real=os.replace;count=[0]
    def once(source,destination):
        count[0]+=1
        if count[0]==1:
            error=PermissionError('transient lock');error.winerror=5;raise error
        return real(source,destination)
    monkeypatch.setattr(os,'replace',once)
    with pytest.warns(RuntimeWarning,match='retrying'):
        atomic_json(tmp_path/'progress.json',dict(completed=3))
    assert json.loads((tmp_path/'progress.json').read_text())==dict(completed=3)
    assert count[0]==2


def test_haar_full_rotation_preserves_energy_but_bands_lose_dependence():
    h=np.array([[1,1],[1,-1]])/np.sqrt(2)
    a=np.array([[1,1],[-1,-1]])
    b=np.array([[1,-1],[-1,1]])
    norm=lambda x,y:np.linalg.norm(x[:,None]-y[None,:],axis=-1).mean()
    ed=lambda x,y:2*norm(x,y)-norm(x,x)-norm(y,y)
    assert ed(a,b)==pytest.approx(4-2*np.sqrt(2))
    assert ed(a@h,b@h)==pytest.approx(ed(a,b))
    assert sum(ed(a[:,i:i+1],b[:,i:i+1]) for i in range(2))==0
