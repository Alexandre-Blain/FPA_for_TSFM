"""Frozen-source, end-to-end Chronos/SGA validation; existing weights only."""
from __future__ import annotations
from pathlib import Path
from datetime import datetime,timezone
from typing import *
from dataclasses import dataclass
from enum import Enum
from abc import ABC,abstractmethod
import argparse,ast,hashlib,json,logging,random,sys,time,tempfile,types
sys.dont_write_bytecode=True
import numpy as np
import torch
import torch.nn as nn
import networkx as nx
from networkx.readwrite import json_graph
from tqdm import tqdm
from transformers import GenerationConfig,AutoConfig,AutoModelForSeq2SeqLM,AutoModelForCausalLM,PreTrainedModel
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap
from chronos_io import load_chronos_t5_raw,create_tokenizer_from_config,ChronosConfigLite
from chronos_discovery import dtw_distance
from results_io import publish_directory
from chronos_sga_audit import audit_metrics

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):Path(p).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
class Config(dict):
    def __getattr__(self,key):return self[key]

def seed_workspace(root,seed):
    """Resume only checked finalized seeds; stage inside destination parent."""
    dest=root/'collection'/str(seed);dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        marker=load(dest/'complete.json');assert marker['status']=='complete'
        for name,h in marker['files'].items():assert sha(dest/name)==h
        assert load(dest/'receipt.json')['mission_sha256']==sha(root/'mission.json')
        return dest,None
    return dest,Path(tempfile.mkdtemp(prefix='.seed_pending_',dir=dest.parent))

def definitions(path,namespace,names=None):
    tree=ast.parse(path.read_text(encoding='utf-8-sig'))
    nodes=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and (names is None or n.name in names)]
    if names is not None:assert {n.name for n in nodes}==names,(str(path),names)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),namespace)

def original_namespace(root):
    module=types.ModuleType('frozen_sga_chronos_validation');sys.modules[module.__name__]=module;n=module.__dict__
    n.update(globals());n['__name__']='frozen_sga_chronos_validation';n.update(logger=logging.getLogger('official_chronos'),
        dtw=types.SimpleNamespace(distance=lambda a,b,**kw:dtw_distance(a,b)),
        node_link_graph_compat=lambda d:nx.node_link_graph(d,edges='edges' if 'edges' in d else 'links'))
    ref=root/'references'
    definitions(ref/'chronos_utils_v2_2_2.py',n,{'left_pad_and_stack_1D'})
    definitions(ref/'chronos_base_v2_2_2.py',n,{'ForecastType','PipelineRegistry','BaseChronosPipeline'})
    definitions(ref/'chronos_v2_2_2.py',n,{'ChronosConfig','ChronosTokenizer','MeanScaleUniformBins','ChronosModel','ChronosPipeline'})
    n['chronos']=types.SimpleNamespace(MeanScaleUniformBins=n['MeanScaleUniformBins'])
    definitions(ref/'SGA/src/stat_calculators/generate_utils.py',n,{'as_numpy','ensure_sample_series_shape','to_median_forecast','to_quantile_batch','build_token_entropy','token_neg_entropy'})
    for relative in ['src/utils/randomness.py','src/stat_calculators/generate_chronos_t5.py',
        'src/utils/process_prob_info.py','src/estimators/estimator.py','src/estimators/sga.py','src/stat_calculators/graph_construct.py']:
        definitions(ref/'SGA'/relative,n)
    definitions(ref/'SGA/src/ue_metrics/ue_metric.py',n)
    n['auc']=lambda x,y:float(np.trapezoid(y,x))
    definitions(ref/'SGA/src/ue_metrics/aurc.py',n)
    definitions(ref/'SGA/manager.py',n,{'bootstrap_std'})
    return n

def collect(root):
    start=time.perf_counter();m=load(root/'mission.json');cohort=load(root/'cohort.json')['windows']
    assert not (root/'collection_complete.json').exists()
    for s in load(root/'references_receipt.json')['sources']:assert sha(root/'references'/s['name'])==s['sha256']
    torch.set_num_threads(4);torch.set_num_interop_threads(1)
    n=original_namespace(root)
    raw,_,_=load_chronos_t5_raw(m['actual_model'],device='cpu',dtype=m['dtype'],revision=m['model_revision'],local_files_only=True,attn_implementation='eager')
    config=n['ChronosConfig'](**raw.config.chronos_config);tokenizer=config.create_tokenizer()
    pipeline=n['ChronosPipeline'](tokenizer,n['ChronosModel'](config,raw));lite=create_tokenizer_from_config(ChronosConfigLite(**raw.config.chronos_config))
    with np.load(root/'inputs.npz') as z:contexts=z['contexts'].copy()
    batch=torch.as_tensor(contexts,dtype=torch.float32)
    tok,mask,scale=tokenizer.context_input_transform(batch);lt,lm,ls=lite.context_input_transform(batch)
    assert torch.equal(tok,lt) and torch.equal(mask,lm) and torch.equal(scale,ls)
    save(root/'pre_generation_parity.json',dict(status='pass',all5_original_vs_local_tokens_mask_scale_exact=True,targets_read=False,
        original_functions_used=['ChronosPipeline.predict_quantiles','ChronosPipeline.predict','ChronosModel.forward','MeanScaleUniformBins',
            'SGA.inference_once_batch','SGA.inference_multiple_batch'],source_script_sha256=sha(Path(__file__))))
    original_generate=raw.generate;captures=[]
    def traced(*args,**kwargs):
        t=time.perf_counter();o=original_generate(*args,**kwargs)
        seq=o.sequences if hasattr(o,'sequences') else o
        record=dict(tokens=seq.detach().cpu().clone(),seconds=time.perf_counter()-t,
            kwargs={k:(v.to_dict() if hasattr(v,'to_dict') else v) for k,v in kwargs.items() if k not in {'input_ids','attention_mask'}})
        if hasattr(o,'scores') and o.scores is not None:
            record['scores']=torch.stack(o.scores,dim=1).detach().cpu()
        captures.append(record);return o
    raw.generate=traced
    count=0;new_count=0
    for seed in m['seed_grid']:
        if datetime.now(timezone.utc)>=datetime.fromisoformat(m['science_stop_utc']):raise TimeoutError('Science stop')
        dest,pending=seed_workspace(root,seed)
        if pending is None:
            count+=1;print('REUSE_FINALIZED_SEED',seed,'no_new_draws',flush=True);continue
        cfg=Config(prediction_length=48,_batch_start_index=0,
            once_cfg=Config(num_samples=20,temperature=1.,top_k=50,top_p=1.),
            multiple_cfg=Config(num_samples=20,temperature=1.,top_k=50,top_p=1.,top_token_count=20,seed=seed))
        captures.clear();t=time.perf_counter()
        with torch.inference_mode():point=n['inference_once_batch'](cfg,pipeline,[a for a in batch])
        assert len(captures)==1;once=captures[0];captures.clear()
        with torch.inference_mode():responses=n['inference_multiple_batch'](cfg,pipeline,[a for a in batch])
        assert len(captures)==1;multiple=captures[0];captures.clear()
        ot=once['tokens'][:,1:].numpy().reshape(5,20,48);mt=multiple['tokens'][:,1:].numpy().reshape(5,20,48)
        assert multiple['scores'].shape==(100,48,4096)
        values=tokenizer.output_transform(torch.from_numpy(mt),scale).numpy()
        lv=lite.output_transform(torch.from_numpy(mt),scale).numpy();assert np.array_equal(values,lv)
        entropy=np.array([[-np.array(a['prob_info']['neg entropy']) for a in group] for group in responses])
        author_values=np.array([[a['predicted series'] for a in group] for group in responses]);assert np.array_equal(author_values,values)
        probs=torch.softmax(multiple['scores'],dim=-1);top_probs,top_ids=torch.topk(probs,20,dim=-1)
        processed=multiple['scores'].float().numpy().reshape(5,20,48,4096)
        with (pending/'raw.npz').open('xb') as f:np.savez_compressed(f,once_tokens=ot,multiple_tokens=mt,values=values,
            entropy=entropy,processed_logits=processed,top20_probs=top_probs.float().numpy().reshape(5,20,48,20),
            top20_ids=top_ids.numpy().reshape(5,20,48,20),forecast_median20=np.array(point,dtype=np.float32),
            forecast_mean20=tokenizer.output_transform(torch.from_numpy(ot),scale).mean(1).numpy(),context=contexts,scale=scale.numpy())
        save(pending/'responses.json',dict(ids=[w['series_id'] for w in cohort],responses=responses,point=point))
        save(pending/'receipt.json',dict(status='complete',seed=seed,series=5,H=48,N=20,once_multiple_tokens_equal=bool(np.array_equal(ot,mt)),
            generation_compute_paths=200,once_generation_seconds=once['seconds'],multiple_generation_seconds=multiple['seconds'],
            seconds=time.perf_counter()-t,special_tokens=int(np.sum(mt<2)),eos_support_cells=int(np.sum(np.isfinite(processed[...,1]))),
            original_and_local_numeric_decode_exact=True,targets_read=False,mission_sha256=sha(root/'mission.json'),
            once_kwargs=once['kwargs'],multiple_kwargs=multiple['kwargs'],availability='Full processed top50 logits saved asfloat32 fromBF16; unprocessed logits/activations unavailable.'))
        save(pending/'complete.json',dict(status='complete',files={p.name:sha(p) for p in pending.iterdir() if p.is_file()}))
        publish_directory(pending,dest);count+=1;new_count+=1
        print('SEED_COMPLETE',seed,'seconds',time.perf_counter()-t,'native_strict_same',np.array_equal(ot,mt),flush=True)
        del processed,probs,top_probs,top_ids,multiple,once
    raw.generate=original_generate
    save(root/'collection_complete.json',dict(status='complete',seeds=count,series_per_seed=5,generation_compute_paths=count*200,new_generation_compute_paths_this_process=new_count*200,
        seconds=time.perf_counter()-start,mission_sha256=sha(root/'mission.json'),targets_read=False))

def evaluate(root):
    import pandas as pd
    assert load(root/'collection_complete.json')['seeds']==3
    for p in (root/'attempts').glob('model_*.json'):assert load(p)['status']!='running'
    dest=root/'evaluation';assert not dest.exists();out=Path(tempfile.mkdtemp(prefix='.evaluation_pending_',dir=root))
    m=load(root/'mission.json');cohort=load(root/'cohort.json')['windows'];n=original_namespace(root)
    # Execute original GluonTS finite-data statistics, retaining masked-array
    # accumulation rather than rounding the seasonal denominator to float32.
    stats=dict(np=np,Dict=Dict)
    definitions(root/'references/gluonts/ts_stats.py',stats,{'seasonal_error'})
    definitions(root/'references/gluonts/stats.py',stats,{'error','absolute_error','absolute_scaled_error'})
    markers={str(seed):sha(root/'collection'/str(seed)/'complete.json') for seed in m['seed_grid']}
    save(out/'prediction_lock.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),markers=markers,targets_read=False))
    with np.load(root/'sealed_targets.npz') as z:targets=z['targets'].copy()
    per=[];metrics=[];bootstrap=[]
    graph_cfg=Config(merge_policy='same-time',sim_tool='dtw',slice_length=4,threshold_coefficient=.25,dtw_window=None,dtw_max_step=None,scale_normalization='seasonal_error',scale_eps=1e-4)
    for seed in m['seed_grid']:
        folder=root/'collection'/str(seed)
        for name,h in load(folder/'complete.json')['files'].items():assert sha(folder/name)==h
        r=load(folder/'responses.json');responses=[]
        with np.load(folder/'raw.npz') as z:median=z['forecast_median20'].copy();mean=z['forecast_mean20'].copy();contexts=z['context'].copy()
        for i,w in enumerate(cohort):
            # GluonTS seasonal error is accumulated on float32 author contexts.
            scale=float(np.asarray(stats['seasonal_error'](np.ma.masked_invalid(contexts[i]),seasonality=48,time_axis=-1)).reshape(-1)[0])
            responses.append(dict(id=w['series_id'],responses=r['responses'][i],seasonal_error=scale))
        graph_dir=out/str(seed);(graph_dir/'same-time_dtw').mkdir(parents=True)
        graphs=n['GraphConstructor']()(responses,str(graph_dir),graph_cfg)
        scores=n['SGA']()(graphs)
        ss=np.array([scores[w['series_id']] for w in cohort]);losses={}
        for label,pred in [('median20',median),('mean20',mean)]:
            data={'label':np.ma.masked_invalid(targets),'0.5':np.ma.masked_invalid(pred),
                  'seasonal_error':np.array([a['seasonal_error'] for a in responses])[:,None]}
            loss=np.asarray(stats['absolute_scaled_error'](data,'0.5').mean(axis=1));losses[label]=loss
            for integration in ['trapezoid','discrete']:
                metrics.append(dict(seed=seed,forecast=label,integration=integration,**audit_metrics(ss,loss,integration)))
        for i,w in enumerate(cohort):per.append(dict(seed=seed,series_id=w['series_id'],score=float(ss[i]),MASE_median20=float(losses['median20'][i]),MASE_mean20=float(losses['mean20'][i]),seasonal_scale=responses[i]['seasonal_error']))
        author_ne=n['NEAURC']()(ss,losses['median20'])
        assert abs(author_ne-audit_metrics(ss,losses['median20'])['NEAURC'])<1e-10
        std=n['bootstrap_std'](ss,losses['median20'],n['NEAURC'](),cfg=Config(std_num_runs=1000,std_seed=0))
        bootstrap.append(dict(seed=seed,author_NE=author_ne,author_style_trimmed_bootstrap_std=std,runs=1000,std_seed=0,
            scope='Actual author bootstrap function including degenerate-resample NE=0, not seed variability; only5sources; dependence unresolved.'))
    pd.DataFrame(per).to_csv(out/'per_source.csv',index=False);pd.DataFrame(metrics).to_csv(out/'risk_metrics.csv',index=False);pd.DataFrame(bootstrap).to_csv(out/'bootstrap.csv',index=False)
    primary=next(x for x in metrics if x['seed']==455555 and x['forecast']=='median20' and x['integration']=='trapezoid')
    save(out/'receipt.json',dict(status='complete',primary=primary,published_NE=1.180,absolute_primary_difference=abs(primary['NEAURC']-1.180),
        predefined_descriptive_proximity=bool(abs(primary['NEAURC']-1.180)<=.10),published_std=.591,
        all3fixedseeds_reported=True,no_candidate_selection=True,forecast_absolute_paper_MASE_not_available=True,
        exact_original_environment_reproduction_claimed=False,scope='Complete local5series, exact author generation functions and officialChronos2.2.2classes. CPU/currenttransformers and declared DTW/MASE/config/serialization adapters remain.'))
    save(out/'complete.json',dict(status='complete',files={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file()}))
    publish_directory(out,dest);print('EVALUATION_COMPLETE',json.dumps(primary),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--mode',choices=['collect','evaluate','preflight'],required=True);a=p.parse_args();root=a.root.resolve()
    if a.mode=='collect':collect(root)
    elif a.mode=='evaluate':evaluate(root)
    else:
        n=original_namespace(root);print('PREFLIGHT_OK',n['ChronosPipeline'],n['inference_multiple_batch'],flush=True)
