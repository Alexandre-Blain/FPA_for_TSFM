import numpy as np
import pytest
from chronos_graph_walk_audit import weighted_walk_audit,fixed_pool_walk_audit
from chronos_discovery import sga_author_code


def test_recombined_full_paths_need_not_dominate_weighted_score():
    # root->{a,c}->b->{x,y}; only root-a-b-x and root-c-b-y observed.
    parents=[set(),{0},{0},{1,2},{3},{3}]
    result=weighted_walk_audit(parents,np.ones(6),[[0,1,3,4],[0,2,3,5]])
    assert result['graph_score']==pytest.approx(6+6*.1+6*.1**2+4*.1**3)
    assert result['unobserved_walk_weight']==pytest.approx(2*.1**2+2*.1**3)
    assert result['unobserved_walk_weight_fraction']<.004


def test_reconstruction_matches_pinned_port_and_rejects_cycles():
    paths=np.array([[0,0,0,0,1,1,1,1],[.4,.4,.4,.4,2,2,2,2],[.8,.8,.8,.8,1,1,1,1]])
    entropy=np.ones_like(paths)
    result=fixed_pool_walk_audit(paths,entropy,1)
    assert result['graph_score']==pytest.approx(sga_author_code(paths,entropy,1)['sga_author_code'])
    with pytest.raises(ValueError,match='acyclic'):weighted_walk_audit([{1},{0}],[1,1],[])
