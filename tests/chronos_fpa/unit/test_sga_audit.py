import itertools
import numpy as np
import pytest
from chronos_sga_audit import audit_metrics,risk_area_weights,random_ranking_audit,source_bootstrap_random_gap


def test_weights_match_literal_curves_and_random_all_permutations():
    y=np.array([.3,1.,2.,5.])
    for convention in ['trapezoid','discrete']:
        values=[]
        for perm in itertools.permutations(y):
            risks=np.cumsum(perm)/np.arange(1,5)
            literal=np.trapezoid(risks,np.arange(1,5)/4) if convention=='trapezoid' else risks.mean()
            assert risk_area_weights(4,convention)@perm==pytest.approx(literal)
            values.append(literal)
        expected=y.mean()*(.75 if convention=='trapezoid' else 1.)
        assert np.mean(values)==pytest.approx(expected)


def test_ties_oracle_random_and_degenerate_normalization():
    y=np.array([1.,2.,8.,9.]);r=audit_metrics(np.zeros(4),y)
    assert r['NEAURC']==pytest.approx(1.)
    assert audit_metrics(y,y)['NEAURC']==pytest.approx(0.)
    assert audit_metrics(-y,y)['NEAURC']>1
    assert np.isnan(audit_metrics(np.arange(4),np.ones(4))['NEAURC'])


def test_diagnostics_reproducible_without_mutating_sources():
    s=np.arange(6.);y=np.array([5.,4.,3.,2.,1.,0.]);copy=y.copy()
    a=random_ranking_audit(s,y,123,199);b=random_ranking_audit(s,y,123,199)
    assert a==b and a['p_worse_than_random']<=.05
    assert len(source_bootstrap_random_gap(s,y,123,99)['delta_from_random_CI95'])==2
    np.testing.assert_array_equal(y,copy)


def test_invalid_statistics_rejected():
    with pytest.raises(ValueError):risk_area_weights(1)
    with pytest.raises(ValueError):audit_metrics([0,1],[1,-1])
    with pytest.raises(ValueError):random_ranking_audit([0,1],[1,2],repeats=0)
    with pytest.raises(ValueError):source_bootstrap_random_gap([0,1],[1,2],repeats=0)


def test_random_null_preserves_constant_score_ties():
    r=random_ranking_audit(np.zeros(4),np.array([1.,2.,8.,9.]),123,99)
    np.testing.assert_allclose(r['random_AURC_interval95'],[r['random_AURC']]*2,atol=1e-14)
