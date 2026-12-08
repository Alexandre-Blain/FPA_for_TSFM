"""Offline native-generation bridge boundaries; no pretrained model."""
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch

import replicate_chronos_sga_traffic as bridge


class FakeTokenizer:
    def context_input_transform(self,context):
        assert context.shape==(1,512)
        return torch.tensor([[2,3]]),torch.ones((1,2),dtype=torch.bool),torch.tensor([2.])

    def output_transform(self,tokens,scale):
        return tokens.float()*scale[:,None,None]


class FakeGenerator:
    def __init__(self,eos_admitted=False,short_length=None,random_tokens=False):
        self.eos_admitted=eos_admitted
        self.short_length=short_length
        self.random_tokens=random_tokens
        self.calls=[]

    def generate(self,**kwargs):
        self.calls.append(kwargs)
        n=kwargs['num_return_sequences'];h=self.short_length or kwargs['max_new_tokens']
        logits=torch.full((n,64),-torch.inf)
        logits[:,2:52]=0.
        scores=[logits.clone() for _ in range(h)]
        if self.eos_admitted and 'min_new_tokens' not in kwargs:
            scores[min(11,h-1)][:,1]=0.
        tokens=torch.randint(2,52,(n,h)) if self.random_tokens else torch.arange(3,3+h).repeat(n,1)
        sequence=torch.cat([torch.zeros((n,1),dtype=torch.long),tokens],dim=1)
        return SimpleNamespace(sequences=sequence,scores=tuple(scores))


def test_native_scores_and_paths_skip_decoder_start_and_keep_horizon():
    model=FakeGenerator()
    arrays,record=bridge.native_generate(model,FakeTokenizer(),np.zeros(512,dtype=np.float32),455555,False)
    assert arrays['tokens'].shape==(20,24)
    assert arrays['tokens'][0].tolist()==list(range(3,27))
    np.testing.assert_array_equal(arrays['values'][0],np.arange(3,27)*2)
    np.testing.assert_allclose(arrays['top20_entropy'],np.log(20),atol=1e-12)
    np.testing.assert_allclose(arrays['selected_token_probability'],1/50,atol=1e-8)
    np.testing.assert_array_equal(arrays['forecast_median20'],np.arange(3,27)*2)
    assert record['strict_reuse_eligible'] and record['steps']==24
    assert model.calls[0]['top_k']==50 and model.calls[0]['top_p']==1.
    assert 'min_new_tokens' not in model.calls[0]


def test_eos_reuse_rejected_even_when_realized_tokens_happen_to_match():
    model=FakeGenerator(eos_admitted=True)
    natural,record=bridge.native_generate(model,FakeTokenizer(),np.zeros(512,dtype=np.float32),455555,False)
    strict,once=bridge.native_generate(model,FakeTokenizer(),np.zeros(512,dtype=np.float32),455555,True)
    np.testing.assert_array_equal(natural['tokens'],strict['tokens'])
    assert record['eos_admissible_cells']==20 and not record['strict_reuse_eligible']
    assert model.calls[1]['min_new_tokens']==24
    assert once['strict_reuse_eligible']


def test_short_generation_preserves_actual_suffix_and_never_uses_start_as_value():
    arrays,record=bridge.native_generate(FakeGenerator(short_length=7),FakeTokenizer(),
                                           np.zeros(512,dtype=np.float32),455555,False)
    assert arrays['tokens'].shape==(20,7)
    assert arrays['tokens'][0].tolist()==list(range(3,10))
    assert record['steps']==7 and not record['strict_reuse_eligible']


def test_once_and_multiple_reset_same_author_seed_without_extra_random_draws():
    model=FakeGenerator(random_tokens=True)
    a,_=bridge.native_generate(model,FakeTokenizer(),np.zeros(512,dtype=np.float32),455555,False)
    torch.rand(123)
    b,_=bridge.native_generate(model,FakeTokenizer(),np.zeros(512,dtype=np.float32),455555,True)
    np.testing.assert_array_equal(a['tokens'],b['tokens'])


def make_inputs(run,include_target=False):
    run.mkdir()
    contexts=np.arange(512,dtype=np.float32)[None]
    arrays=dict(contexts=contexts,series_ids=np.array(['T000001']),seasonal_scale=np.array([1.]))
    if include_target: arrays['targets']=np.zeros((1,24))
    np.savez_compressed(run/'inputs.npz',**arrays)
    (run/'cohort.json').write_text(json.dumps({'windows':[{'series_id':'T000001',
        'context_sha256':bridge.array_sha(contexts[0])}]}),encoding='utf-8')
    manifest=dict(schema='sga_traffic_native_bridge_v1',horizon=24,num_samples=20,
        context_length=512,dtype='bfloat16',inputs_sha256=bridge.sha(run/'inputs.npz'),
        cohort_sha256=bridge.sha(run/'cohort.json'),model_cache=dict(snapshot=str(run),files={}))
    (run/'manifest.json').write_text(json.dumps(manifest),encoding='utf-8')


def test_validate_never_reads_sealed_targets_and_rejects_target_in_inputs(tmp_path,monkeypatch):
    run=tmp_path/'valid';make_inputs(run)
    # Deliberately unreadable as an NPZ: validation still succeeds because this
    # target artifact has no role in the acquisition process.
    (run/'sealed_targets.npz').write_bytes(b'not an NPZ; must never be opened')
    original=np.load;opened=[]
    def traced(path,*args,**kwargs):
        opened.append(Path(path).name)
        return original(path,*args,**kwargs)
    monkeypatch.setattr(bridge.np,'load',traced)
    bridge.validate(run)
    assert opened==['inputs.npz']
    bad=tmp_path/'bad';make_inputs(bad,include_target=True)
    with pytest.raises(ValueError,match='no targets'): bridge.validate(bad)


def test_pilot_reuse_preserves_hashes_cost_provenance_and_creates_no_new_draws(tmp_path):
    source=tmp_path/'pilot'/'T000001';source.mkdir(parents=True)
    np.savez_compressed(source/'multiple.npz',tokens=np.ones((20,24),dtype=np.int64)*3)
    np.savez_compressed(source/'once.npz',tokens=np.ones((20,24),dtype=np.int64)*3)
    record=dict(status='complete',series_id='T000001',new_paths=40,once_reused=False,
                multiple=dict(generation_seconds=1.5),once=dict(generation_seconds=1.7))
    (source/'result.json').write_text(json.dumps(record),encoding='utf-8')
    manifest_sha='frozen-test-manifest'
    marker=dict(manifest_sha256=manifest_sha,files={p.name:bridge.sha(p) for p in source.iterdir()})
    (source/'complete.json').write_text(json.dumps(marker),encoding='utf-8')
    before={p.name:bridge.sha(p) for p in source.iterdir()}
    reused=bridge.reuse_pilot(tmp_path,{'series_id':'T000001'},manifest_sha)
    assert reused['current_process_new_paths']==0 and reused['current_process_generation_seconds']==0
    assert reused['new_paths']==40 and reused['multiple']['generation_seconds']==1.5
    assert reused['once']['generation_seconds']==1.7 and reused['reused_from_pilot']
    assert {p.name:bridge.sha(p) for p in source.iterdir()}==before
    destination=tmp_path/'full'/'T000001'
    bridge.read_final(destination,manifest_sha)
    assert bridge.sha(destination/'multiple.npz')==before['multiple.npz']
    # A replay of this finalized checkpoint does not create another directory
    # or classify the old generation as fresh model draws.
    again=bridge.reuse_pilot(tmp_path,{'series_id':'T000001'},manifest_sha)
    assert again['current_process_new_paths']==0
    (source/'multiple.npz').write_bytes(b'changed source')
    with pytest.raises(ValueError,match='changed'):bridge.reuse_pilot(tmp_path,{'series_id':'T000001'},manifest_sha)
