import hashlib
import json
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace

import numpy as np
import pytest
import torch

import collect_chronos_sequential_pilot as worker
from run_chronos_sequential_pilot import seed_grid,stream_seed
from scientific_batch_store import sha256


def config():
    return dict(master_seed=54321,seed_namespace='offline-pilot-test',outer_units=2,inner_per_arm_block=4,
                torch_threads=1,model_id='fake',model_revision='fake',dtype='float32',attention_implementation='eager',
                policy='q50_valid_mask_T1_topk50_ties_topp1',parity_atol=1e-6,parity_rtol=1e-4)


def test_stream_grid_has_no_aliases_and_independent_stage_names():
    cfg={**config(),'outer_units':64}
    seeds=seed_grid(cfg)
    assert len(seeds)==1152
    assert len({r['seed'] for r in seeds})==1152
    assert stream_seed(cfg,0,'prefix',0)!=stream_seed(cfg,0,'suffix',0,0,0)
    assert seed_grid(cfg)==seeds


def test_fixed_loss_keeps_prefix_suffix_and_rejects_changed_prefix():
    values=np.zeros((16,32))
    for row,(_,arm,path) in enumerate(worker.layout(4)):
        values[row,:8]=arm+1
        values[row,8:]=path+2
    loss=worker.losses({'values':values},np.zeros(32),2.)
    z=np.asarray(loss['z']);j=np.asarray(loss['prefix']);s=np.asarray(loss['suffix'])
    np.testing.assert_allclose(z,j+s)
    assert j[0,0,0]==.125
    assert j[0,1,0]==.25
    values[0,0]+=1
    with pytest.raises(ValueError,match='Prefix loss changed'):
        worker.losses({'values':values},np.zeros(32),2.)


class FakeSampler:
    def __init__(self,*args,**kwargs):
        self.validated_batch_sizes=set();self.encoder_calls=self.decoder_calls=0
        self.model_seconds=self.encoder_seconds=0.
    def validate_encoder_cache(self,prefixes,**kwargs):
        self.validated_batch_sizes.add(len(prefixes));return dict(status='pass',fake=True)
    def sample(self,prefixes,steps,*,seeds):
        tokens=np.stack([np.r_[p,np.random.default_rng(s).integers(2,12,size=steps)] for p,s in zip(prefixes,seeds)]).astype(np.int64)
        values=tokens.astype(np.float32)/10
        arrays=dict(tokens=tokens,values=values)
        for key in ['p_sel','q_sel','top50_threshold','q50_support_count','top50_p_mass','q50_raw_mass','entropy_q50']:
            arrays[key]=np.ones((len(prefixes),steps))*(.1 if key.endswith('sel') else 1.)
        self.decoder_calls+=steps
        return SimpleNamespace(arrays=lambda:arrays,metadata=dict(fake=True,seeds=seeds,elapsed_seconds=0.))


def fixture_root(path):
    path.mkdir()
    cfg=config()
    (path/'mission.json').write_text(json.dumps(dict(config=cfg,inference_work_deadline_utc=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat())))
    context=np.arange(512,dtype=np.float32)
    selected=dict(source={'window_id':'test'},context_sha256=hashlib.sha256(context.tobytes()).hexdigest(),
                  forecast_sha256=hashlib.sha256(np.zeros(32,dtype=np.float32).tobytes()).hexdigest(),seasonal_scale=2.)
    (path/'selection.json').write_text(json.dumps(dict(selected=selected)))
    (path/'frozen.json').write_text('{"fake":true}')
    np.savez(path/'inputs.npz',context=context,forecast=np.zeros(32,dtype=np.float32))


def test_interrupted_worker_resumes_without_replacing_completed_pairs(tmp_path,monkeypatch):
    monkeypatch.setattr(worker,'verify',lambda root:None)
    monkeypatch.setattr(worker,'SequentialSampler',FakeSampler)
    monkeypatch.setattr(worker,'replay_check',lambda *args,**kwargs:dict(status='pass',fake=True))
    model=torch.nn.Linear(1,1).eval();model.config=SimpleNamespace(_commit_hash='fake')
    tokenizer=SimpleNamespace(context_input_transform=lambda context:(torch.tensor([[2]]),torch.tensor([[True]]),torch.tensor([1.])))
    monkeypatch.setattr(worker,'load_chronos_t5_raw',lambda *args,**kwargs:(model,tokenizer,SimpleNamespace()))
    continuous=tmp_path/'continuous';resumed=tmp_path/'resumed'
    fixture_root(continuous);fixture_root(resumed)
    worker.collect(continuous,3600)
    original=worker.publish_pair
    def interrupt(root,unit,result):
        value=original(root,unit,result)
        if unit==0:raise InterruptedError('Injected after atomic publication')
        return value
    monkeypatch.setattr(worker,'publish_pair',interrupt)
    with pytest.raises(InterruptedError):worker.collect(resumed,3600)
    marker=resumed/'units/unit0000/complete.json';before=sha256(marker)
    monkeypatch.setattr(worker,'publish_pair',original)
    worker.collect(resumed,3600)
    assert sha256(marker)==before
    for unit in range(2):
        a=worker.read_pair(continuous,unit);b=worker.read_pair(resumed,unit)
        assert a['losses']==b['losses']
        assert a['ensembles']==b['ensembles']
    assert json.loads((resumed/'collection_complete.json').read_text())['generated_positions']==800
    with pytest.raises(RuntimeError,match='immutable'):worker.collect(resumed,3600)
