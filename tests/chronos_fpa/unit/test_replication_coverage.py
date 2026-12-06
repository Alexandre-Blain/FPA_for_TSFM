import pytest
from resume_chronos_replication import coverage_count,BudgetCoverageError


def test_coverage_admission_preserves_normal_rounding_and_exact_minimum():
    assert coverage_count(14.,.03,50,'adaptive')==(224,False)
    n,fallback=coverage_count(10.,.0513,50,'adaptive')
    assert n==100 and fallback
    assert 2*n*.0513<=10.+.25*16.


def test_coverage_never_drops_tokens_or_spends_beyond_existing_upper_band():
    with pytest.raises(BudgetCoverageError):coverage_count(5.,.1,50,'adaptive')
    n,fallback=coverage_count(9.9,.05,64,'uniform')
    assert n==128 and fallback
    assert coverage_count(100.,.01,50,'uniform',maximum=512)==(512,False)
