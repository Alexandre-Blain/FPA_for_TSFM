import numpy as np
import pytest
from chronos_consequence_information import energy_cross
from chronos_full_token_information import coarsen_matrix,between,bootstrap_full_coarse


def test_coarsening_matches_literal_unequal_probability_mixtures():
    g=[np.array([[v]]) for v in (0.,1.,4.,8.)];q=np.array([.2,.3,.3,.2]);labels=[0,1,2,2]
    m=energy_cross(g,g,q)['matrix'];c,w=coarsen_matrix(m,q,labels)
    residual=np.repeat(np.array([[4.],[8.]]),(3,2),axis=0);coarse=[g[0],g[1],residual]
    literal=energy_cross(coarse,coarse,[.2,.3,.5])
    assert between(c,w)==pytest.approx(literal['between_energy'])
    assert between(m,q)>=between(c,w)


def test_degenerate_per_token_ensembles_bootstrap_exact_full_coarse_and_gap():
    g=[np.repeat(np.array([[v,2*v]]),4,axis=0) for v in (0.,1.,4.,8.)];q=[.2,.3,.3,.2];labels=[0,1,2,2]
    m=energy_cross(g,g,q)['matrix'];c,w=coarsen_matrix(m,q,labels);full=between(m,q);coarse=between(c,w)
    draws=bootstrap_full_coarse(g,g,q,labels,19,np.random.default_rng(1))
    np.testing.assert_allclose(draws,np.tile([full,coarse,full-coarse],(19,1)))
