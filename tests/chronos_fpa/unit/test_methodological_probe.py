import json
import pytest
from probe_chronos_methodological_whitebox import query_ids,freeze_plan


def test_query_contains_full_prefix_and_forced_token_but_no_future():
    assert query_ids(0,[5,6,7],9)==[0,5,6,7,9]
    assert query_ids(0,[],9)==[0,9]
    with pytest.raises(ValueError):query_ids(0,[1.5],9)


def test_probe_cohort_is_validation_only_and_outcome_invariant(tmp_path):
    run=tmp_path/'run';run.mkdir();offline=tmp_path/'offline';offline.mkdir()
    (offline/'complete.json').write_text(json.dumps({'status':'complete'}))
    (run/'model_cache.json').write_text('{}')
    windows=[]
    for dataset in ('a','b','c','d'):
        for i in (3,1,2):
            windows.append({'study':'H1','dataset_id':dataset,'window_id':dataset+str(i),
                'series_id':str(i),'split':'validation','context_sha256':'test','future':100*i})
        windows.append({'study':'H1','dataset_id':dataset,'window_id':dataset+'0',
            'series_id':'0','split':'test','context_sha256':'test','future':0})
    cohort=run/'cohort.json';cohort.write_text(json.dumps({'windows':windows}))
    a=freeze_plan(run,offline,tmp_path/'out')
    for w in windows:w['future']=-1e9
    cohort.write_text(json.dumps({'windows':windows}))
    b=freeze_plan(run,offline,tmp_path/'out')
    assert a['cohort']==b['cohort']
    assert [w['window_id'] for w in a['cohort']]==['a1','a2','b1','b2','c1','c2','d1','d2']
    assert a['wall_limit_seconds']==300


def test_probe_requires_finished_offline_phase(tmp_path):
    with pytest.raises(ValueError,match='Complete offline'):
        freeze_plan(tmp_path,tmp_path,tmp_path/'out')
