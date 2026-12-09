"""Offline contract tests for the pinned-author reproduction, using fake generation."""
import copy
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from chronos_sga_reproduction import (PANEL, SEEDS, validate_panel, audit_gate, finalized,
    pending_directory, seal, sha, write_json, historical_cost, frozen_source_path)
from run_chronos_sga_reproduction import GenerationCapture, require_budget

ROOT=Path(__file__).resolve().parents[3]


def test_approved_panel_and_refuse_changed_grid():
    panel=json.loads((ROOT/'configs/sga_reproduction/panel_v1.json').read_text())
    assert tuple(x['name'] for x in validate_panel(panel)['datasets'])==PANEL
    assert panel['datasets'][1]['published']==.380
    changed=copy.deepcopy(panel);changed['datasets'].reverse()
    with pytest.raises(ValueError):validate_panel(changed)
    changed=copy.deepcopy(panel);changed['seeds']=[1,2,3]
    with pytest.raises(ValueError):validate_panel(changed)


@pytest.mark.parametrize('values,suspend', [([.2,.38,.56],False),([.49,.49,.49],True),
    ([.27,.27,.27],True),([.48,.48,.48],False),([.6,.38,.38],False)])
def test_mean_seed_gate_not_primary_seed_or_mean_absolute_error(values,suspend):
    assert audit_gate('fred_md',values,.38)['suspend'] is suspend
    assert audit_gate('traffic',values,.706)['suspend'] is False


def test_incomplete_or_nonfinite_gate_is_not_pass():
    for values in ([.4,.4],[.4,.4,float('nan')]):
        with pytest.raises(ValueError):audit_gate('fred_md',values,.38)


def test_atomic_checkpoint_resume_preserves_bytes_and_checks_identity(tmp_path):
    destination=tmp_path/'once';identity={'seed':455555,'offset':64}
    pending=pending_directory(destination)
    (pending/'tokens.bin').write_bytes(b'actual returned tokens')
    assert not finalized(destination,identity)
    seal(pending,destination,identity)
    before=sha(destination/'tokens.bin')
    assert finalized(destination,identity)
    assert sha(destination/'tokens.bin')==before
    with pytest.raises(ValueError):finalized(destination,{'seed':1})
    with pytest.raises(ValueError):seal(pending_directory(destination),destination,identity)
    (destination/'tokens.bin').write_bytes(b'corrupted')
    with pytest.raises(ValueError):finalized(destination,identity)


def test_checkpoint_refuses_path_escape(tmp_path):
    directory=tmp_path/'checkpoint';directory.mkdir()
    external=tmp_path/'external';external.write_text('outside')
    write_json(directory/'complete.json',dict(status='complete',identity={},files={'../external':sha(external)}))
    with pytest.raises(ValueError):finalized(directory)


def test_owned_raw_survives_cache_eviction_without_hiding_corruption(tmp_path):
    cache=tmp_path/'cache.parquet';cache.write_bytes(b'original raw bytes')
    source={'path':str(cache),'sha256':sha(cache)}
    archive=tmp_path/'raw_archive/copy.parquet';archive.parent.mkdir();archive.write_bytes(cache.read_bytes())
    write_json(tmp_path/'raw_archive/index.json',{'files':{source['sha256']:{'relative_path':'raw_archive/copy.parquet'}}})
    assert frozen_source_path(tmp_path,source)==cache
    cache.unlink()
    assert frozen_source_path(tmp_path,source)==archive
    cache.write_bytes(b'corrupted cache')
    with pytest.raises(ValueError):frozen_source_path(tmp_path,source)


def test_budget_must_approve_exact_preparation(tmp_path):
    write_json(tmp_path/'ready_for_budget.json',{'status':'ready_for_budget_review'})
    with pytest.raises(ValueError):require_budget(None,tmp_path)
    budget=tmp_path/'budget.json'
    value=dict(researcher_approved=False,preparation_sha256=sha(tmp_path/'ready_for_budget.json'),
               max_wall_seconds=100,max_model_process_seconds=50,max_artifact_bytes=1000)
    write_json(budget,value)
    with pytest.raises(ValueError):require_budget(budget,tmp_path)
    value['researcher_approved']=True;write_json(budget,value)
    assert require_budget(budget,tmp_path)==value
    value['max_wall_seconds']=-1;write_json(budget,value)
    with pytest.raises(ValueError):require_budget(budget,tmp_path)


def test_versioned_readiness_budget_and_path_boundary(tmp_path):
    ready=tmp_path/'ready_traffic_fred.json'
    write_json(ready,{'status':'ready_for_budget_review','version':'bounded-stage'})
    budget=tmp_path/'budget.json'
    value=dict(researcher_approved=True,readiness_file=ready.name,preparation_sha256=sha(ready),
               stage='traffic_fred',wall_start_epoch=1000.,max_wall_seconds=86400,
               max_model_process_seconds=72000,max_artifact_bytes=2**31)
    write_json(budget,value)
    assert require_budget(budget,tmp_path)==value
    value['readiness_file']='../outside.json';write_json(budget,value)
    with pytest.raises(ValueError,match='escapes'):require_budget(budget,tmp_path)
    value['readiness_file']=ready.name;value['wall_start_epoch']=float('nan')
    # write_json intentionally refuses NaN before it can become a budget.
    with pytest.raises(ValueError):write_json(budget,value)


@pytest.mark.parametrize('with_scores',[False,True])
def test_capture_preserves_return_object_kwargs_and_rng(with_scores):
    calls=[]
    tokens=torch.tensor([[0,2,4]])
    result=SimpleNamespace(sequences=tokens,scores=(torch.tensor([[0.,1.,2.,3.]],dtype=torch.bfloat16),)*2) if with_scores else tokens
    class Fake:
        def generate(self,*args,**kwargs):
            calls.append((args,kwargs));return result
    model=Fake();original=model.generate
    state=torch.random.get_rng_state().clone()
    options={'top_k':50,'temperature':1.,'output_scores':with_scores}
    with GenerationCapture(model) as capture:
        assert model.generate('original input',**options) is result
    assert model.generate==original and calls==[(('original input',),options)]
    assert torch.equal(state,torch.random.get_rng_state())
    assert np.array_equal(capture.records[0]['tokens'],tokens.numpy())
    assert ('top20_probs' in capture.records[0]) is with_scores


def test_capture_restored_on_original_generate_error():
    class Fake:
        def generate(self):raise RuntimeError('interrupted')
    model=Fake();original=model.generate
    with pytest.raises(RuntimeError),GenerationCapture(model):model.generate()
    assert model.generate==original


def test_capture_persists_raw_before_caller_postprocessing_failure(tmp_path):
    class Fake:
        def generate(self):return torch.tensor([[0,2,4]])
    path=tmp_path/'raw.npz'
    model=Fake()
    with pytest.raises(RuntimeError),GenerationCapture(model,path):
        model.generate()
        raise RuntimeError('postprocessing failed')
    with np.load(path) as z:assert z['tokens'].tolist()==[[0,2,4]]
    assert (tmp_path/'generation_returned.json').exists()


def test_cost_counts_compute_passes_without_claiming_independence():
    cost=historical_cost(5,48,[512]*5)
    assert cost['generation_compute_paths']==600
    assert cost['generated_positions']==28800
    assert cost['estimate_only'] and cost['batch64_new_environment_unbenchmarked']


def author_imports():
    pytest.importorskip('chronos')
    author=ROOT/'result/sga_sources_20261208/SGA'
    if not author.exists():pytest.skip('Pinned author source is an ignored external artifact')
    sys.path.insert(0,str(author))
    from omegaconf import OmegaConf
    return author,OmegaConf


def test_original_window_and_seasonality_without_model():
    author_imports()
    from src.utils.load_data import _window_series
    from src.utils.seasonal_error import compute_seasonal_error
    context,target=_window_series(list(range(20)),4,7)
    assert context==list(range(9,16)) and target==list(range(16,20))
    assert _window_series([1,2],2,512)==(None,None)
    assert compute_seasonal_error([0.]*48,freq='h')==0
    assert compute_seasonal_error(list(range(48)),freq='h')==24


def test_original_graph_entropy_metric_against_independent_local_port(tmp_path):
    author,OmegaConf=author_imports()
    from src.stat_calculators.generate_utils import build_token_entropy
    from src.stat_calculators.graph_construct import GraphConstructor
    from src.estimators.sga import SGA
    from src.ue_metrics.aurc import NEAURC
    from chronos_discovery import sga_author_code
    paths=np.asarray([[0,1,1,2,3],[0,1,1,2,4],[4,3,2,1,0]],float)
    probs=np.tile([.25,.75],(3,5,1))
    responses=[{'predicted series':a.tolist(),'prob_info':build_token_entropy(p.tolist())} for a,p in zip(paths,probs)]
    entropy=-np.asarray([x['prob_info']['neg entropy'] for x in responses])
    expected=-(.25*np.log(.25)+.75*np.log(.75))
    np.testing.assert_allclose(entropy,expected)
    (tmp_path/'same-time_dtw').mkdir()
    graphs=GraphConstructor()([dict(id='x',responses=responses,seasonal_error=1.)],str(tmp_path),
                             OmegaConf.load(author/'config/graph_cfg/default.yaml'))
    native=SGA()(graphs)['x']
    local=sga_author_code(paths,entropy,1.)['sga_author_code']
    assert native==pytest.approx(local,abs=1e-12)
    metric=NEAURC()
    assert metric([1,2,3],[1,2,4])==pytest.approx(0.)
    assert metric([3,2,1],[1,2,4])>1


def test_original_seed_offsets_and_numeric_decode():
    author_imports()
    from omegaconf import OmegaConf
    from src.utils.randomness import seed_from_cfg
    from chronos import ChronosConfig,MeanScaleUniformBins
    cfg=OmegaConf.create({'multiple_cfg':{'seed':455555}})
    assert seed_from_cfg(cfg,64)==455619
    a=torch.rand(3);seed_from_cfg(cfg,64);assert torch.equal(a,torch.rand(3))
    config=ChronosConfig(tokenizer_class='MeanScaleUniformBins',tokenizer_kwargs={'low_limit':-15.,'high_limit':15.},
        n_tokens=4096,n_special_tokens=2,pad_token_id=0,eos_token_id=1,use_eos_token=True,model_type='seq2seq',
        context_length=512,prediction_length=64,num_samples=20,temperature=1.,top_k=50,top_p=1.)
    tokenizer=MeanScaleUniformBins(low_limit=-15.,high_limit=15.,config=config)
    tokens,mask,scale=tokenizer.context_input_transform(torch.tensor([[float('nan'),0.,1.,2.]]))
    assert tokens.shape==mask.shape and scale.shape==(1,)
    numeric=tokenizer.output_transform(torch.tensor([[[2,2048,4095]]]),torch.ones(1))
    assert numeric.shape==(1,1,3) and torch.isfinite(numeric).all()


@pytest.mark.parametrize('bounded,passing_gate',[(False,False),(True,False),(True,True)])
def test_worker_fake_generation_atomic_resume_and_second_dataset_gate(tmp_path,monkeypatch,bounded,passing_gate):
    author,OmegaConf=author_imports()
    import run_chronos_sga_reproduction as runner
    import chronos
    from chronos import ChronosConfig,MeanScaleUniformBins
    panel=json.loads((ROOT/'configs/sga_reproduction/panel_v1.json').read_text())
    write_json(tmp_path/'panel.json',panel)
    write_json(tmp_path/'model_snapshot.json',{'path':'FAKE_MODEL_NO_WEIGHTS'})
    for entry in panel['datasets'][:2]:
        directory=tmp_path/'datasets'/entry['name'];directory.mkdir(parents=True)
        contexts=np.tile(np.arange(512,dtype=np.float32),(2,1))
        np.savez(directory/'inputs.npz',contexts=contexts,lengths=np.array([512,512]),seasonal_errors=np.ones(2))
        np.savez(directory/'sealed_targets.npz',targets=np.stack([np.ones(entry['horizon']),np.ones(entry['horizon'])*1000]))
        write_json(directory/'windows.json',[dict(id='first'),dict(id='second')])
        write_json(directory/'author_config.json',OmegaConf.to_container(OmegaConf.load(author/'config/inference'/f"{entry['name']}.yaml")))
        write_json(directory/'inventory.json',{'frequency':'h'})
        write_json(directory/'complete.json',{'status':'complete','identity':{},'files':{}})
    cfg=ChronosConfig(tokenizer_class='MeanScaleUniformBins',tokenizer_kwargs={'low_limit':-15.,'high_limit':15.},
        n_tokens=4096,n_special_tokens=2,pad_token_id=0,eos_token_id=1,use_eos_token=True,model_type='seq2seq',
        context_length=512,prediction_length=64,num_samples=20,temperature=1.,top_k=50,top_p=1.)
    tokenizer=MeanScaleUniformBins(low_limit=-15.,high_limit=15.,config=cfg)
    calls=[]
    class FakeModel:
        def eval(self):return self
        def parameters(self):return iter([torch.nn.Parameter(torch.zeros(1))])
        def generate(self,input_ids,attention_mask,max_new_tokens,num_return_sequences,**kwargs):
            calls.append((len(input_ids),max_new_tokens,kwargs))
            n=len(input_ids)*num_return_sequences
            tokens=torch.cat([torch.zeros((n,1),dtype=torch.long),torch.randint(2,4096,(n,max_new_tokens))],dim=1)
            if kwargs.get('return_dict_in_generate'):
                # Transformers 4.57.6 _sample casts next_token_logits to float32,
                # including when the model weights are BF16.
                scores=tuple(torch.zeros((n,4096),dtype=torch.float32) for _ in range(max_new_tokens))
                return SimpleNamespace(sequences=tokens,scores=scores)
            return tokens
    class FakePipeline:
        def __init__(self):self.model=SimpleNamespace(model=FakeModel());self.tokenizer=tokenizer
        def predict_quantiles(self,context,prediction_length,quantile_levels,num_samples,**kwargs):
            tokens,mask,scale=tokenizer.context_input_transform(context)
            output=self.model.model.generate(input_ids=tokens,attention_mask=mask,max_new_tokens=prediction_length,
                num_return_sequences=num_samples,**kwargs)
            paths=tokenizer.output_transform(output[:,1:].reshape(len(context),num_samples,prediction_length),scale).numpy()
            return np.median(paths,axis=1)[:,:,None],paths
    monkeypatch.setattr(chronos.ChronosPipeline,'from_pretrained',lambda *a,**kw:FakePipeline())
    monkeypatch.setattr(runner,'check',lambda *a,**kw:(panel,author))
    monkeypatch.setattr(runner,'verify_implementation',lambda *a:None)
    monkeypatch.setattr(runner,'verify_runtime_versions',lambda *a:None)
    monkeypatch.setattr(torch,'set_num_interop_threads',lambda n:None)
    monkeypatch.setenv('SGA_SUPERVISED_WORKER',str(tmp_path))
    original_finalized=runner.finalized
    def interrupt_before_multiple(directory,identity=None):
        if Path(directory).name=='multiple':
            raise RuntimeError('simulated crash after atomic once publication')
        return original_finalized(directory,identity)
    monkeypatch.setattr(runner,'finalized',interrupt_before_multiple)
    with pytest.raises(RuntimeError,match='simulated crash'):
        runner.worker(tmp_path)
    assert len(calls)==1
    once_raw=tmp_path/'execution/traffic/455555/batch_000000/once/raw.npz'
    before_once=sha(once_raw)
    monkeypatch.setattr(runner,'finalized',original_finalized)
    monkeypatch.setenv('SGA_STAGE','pilot_first_batch')
    original_load=np.load
    def forbid_pilot_target_read(path,*args,**kwargs):
        if Path(path).name=='sealed_targets.npz':raise AssertionError('Pilot opened targets')
        return original_load(path,*args,**kwargs)
    monkeypatch.setattr(np,'load',forbid_pilot_target_read)
    assert runner.worker(tmp_path)==0
    assert len(calls)==2 and sha(once_raw)==before_once
    assert not (tmp_path/'execution/fred_md').exists()
    assert read_json_for_test(tmp_path/'execution/pilot_complete.json')['targets_read'] is False
    monkeypatch.setattr(np,'load',original_load)
    monkeypatch.setenv('SGA_STAGE','traffic_fred' if bounded else 'campaign')
    if passing_gate:
        from src.ue_metrics.aurc import NEAURC
        monkeypatch.setattr(NEAURC,'__call__',lambda *args,**kwargs:.380)
    expected_exit=0 if passing_gate else 42
    assert runner.worker(tmp_path)==expected_exit
    assert len(calls)==12  # two original passes x three seeds x two datasets, fake only
    assert sha(once_raw)==before_once
    summary=read_json_for_test(tmp_path/'execution/fred_md/summary/summary.json')
    assert summary['gate']['suspend'] is (not passing_gate)
    assert all(c['identical_tokens'] for seed in summary['seeds'] for c in seed['pass_coupling'])
    assert not (tmp_path/'execution/australian_electricity').exists()
    if passing_gate:
        stage_summary=read_json_for_test(tmp_path/'execution/traffic_fred_complete.json')
        assert [x['dataset'] for x in stage_summary['datasets']]==['traffic','fred_md']
        assert stage_summary['full_panel_complete'] is False
    markers={str(p):sha(p) for p in (tmp_path/'execution').rglob('complete.json')}
    assert runner.worker(tmp_path)==expected_exit
    assert len(calls)==12 and markers=={str(p):sha(p) for p in (tmp_path/'execution').rglob('complete.json')}
    raw=next((tmp_path/'execution/traffic').rglob('raw.npz'))
    raw.write_bytes(b'changed checkpoint')
    with pytest.raises(ValueError):runner.worker(tmp_path)


def read_json_for_test(path):
    return json.loads(path.read_text(encoding='utf-8'))
