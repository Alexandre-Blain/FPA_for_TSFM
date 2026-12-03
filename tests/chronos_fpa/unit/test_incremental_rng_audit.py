"""Detect actual CPU stream reuse hidden by distinct 64-bit provenance seeds."""
import pytest
import torch

from audit_chronos_incremental import register_cpu_seed


def test_cpu_multinomial_alias_cannot_pass_seed_audit():
    seed = 12345678
    alias = seed + 2**32
    weights = torch.tensor([.1, .2, .3, .4])
    samples = [torch.multinomial(weights, 100, replacement=True,
               generator=torch.Generator(device='cpu').manual_seed(s))
               for s in (seed, alias)]
    # Actual campaign backend: different 64-bit seeds can replay the same draws.
    assert seed != alias
    assert torch.equal(*samples)
    effective_seeds = set()
    register_cpu_seed(seed, effective_seeds)
    with pytest.raises(ValueError, match='low 32-bit alias'):
        register_cpu_seed(alias, effective_seeds)


def test_cpu_seed_audit_accepts_distinct_effective_seeds():
    effective_seeds = set()
    register_cpu_seed(12345678, effective_seeds)
    register_cpu_seed(12345679 + 2**32, effective_seeds)
    assert len(effective_seeds) == 2
