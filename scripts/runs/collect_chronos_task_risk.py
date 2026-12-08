"""Bounded pinned-model acquisition; this process never reads observed futures."""
from __future__ import annotations
import argparse,hashlib,time
from datetime import datetime,timezone
from pathlib import Path
import sys
PROCESS_START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
import torch
import collect_chronos_replication as base
from chronos_io import load_chronos_t5_raw
from chronos_exploratory import policy_probabilities
from chronos_decoding import decode_token_samples_to_values
from chronos_discovery import sga_author_code
from chronos_grouped_sampling import group_tokens,group_distribution
from chronos_numerical_partitions import partition
from chronos_task_risk import functional_loss,conditional_loss_components,passive_loss_components
from results_io import save_json


def clean(x):
    if isinstance(x,np.ndarray):return clean(x.tolist())
    if isinstance(x,np.generic):return clean(x.item())
    if isinstance(x,float) and not np.isfinite(x):return None
    if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)):return [clean(v) for v in x]
    return x


def seed(rank,kind,block,pilot=False):
    return (3650000000 if pilot else 3660000000)+int(rank)*1000+kind*10+block


def entropy_and_graph(c,arrays,path):
    """Teacher-forced logits on the actual natural paths, graph batches K20."""
    if path.exists():
        z=base.load(path);npz=path.with_suffix('.npz')
        if base.sha(npz)!=z['entropy_sha256']:raise ValueError('Saved entropy changed')
        with np.load(npz) as a:e=a['top20_entropy'].copy()
        return z,e
    start=time.perf_counter();entropies=[];tokens=torch.from_numpy(arrays['tokens'])
    for begin in range(0,len(tokens),8):
        logits,_=c.engine.replay(tokens[begin:begin+8]);q=policy_probabilities(logits,c.mc).double()
        top=torch.topk(q,20,dim=-1).values.clamp(1e-12,1);top/=top.sum(-1,keepdim=True)
        entropies.append((-(top*top.log()).sum(-1)).numpy())
    e=np.concatenate(entropies);replay=time.perf_counter()-start;graphstart=time.perf_counter();scores=[]
    # Full K20 graphs only; no altered last small graph. Counts frozen to multiples20.
    for begin in range(0,len(tokens)-19,20):
        scores.append(sga_author_code(arrays['values'][begin:begin+20],e[begin:begin+20],c.window['seasonal_scale'])['sga_author_code'])
    if not scores:raise ValueError('No complete K20 natural graph')
    graph=time.perf_counter()-graphstart;npz=path.with_suffix('.npz')
    with npz.open('xb') as f:np.savez_compressed(f,top20_entropy=e)
    record=dict(status='complete',natural_paths=len(tokens),graphs_K20=len(scores),scores=scores,
        score=float(np.mean(scores)),replay_seconds=replay,graph_seconds=graph,entropy_sha256=base.sha(npz),
        scope='Actual natural trajectories, teacher-forced full history, q50 top20 renormalized entropy. H32/q50 adaptation of pinned author code; no greedy logits substituted.')
    save_json(path,record);return record,e


def features(c,point,natural,mc,forced,group_labels,masses,token_labels,sga,sga_strong):
    """Only context, fixed forecast and generated paths. No target parameter."""
    d=c.window['seasonal_scale'];iqr=c.iqr;result={};components={}
    for name,start in [('full',0),('post',1)]:
        z=[functional_loss(a['values'],point,d,start) for a in forced]
        labs=[group_labels[c.labels(a)] for a in forced]
        groups=[[z[b][labs[b]==g] for b in (0,1)] for g in range(len(masses))]
        fpa=conditional_loss_components(groups,masses)
        zm=[functional_loss(a['values'],point,d,start) for a in mc]
        natural_labels=[group_labels[c.labels(a)] for a in mc]
        passive=passive_loss_components(zm[0],natural_labels[0],zm[1],natural_labels[1],masses)
        components[name]=dict(forced=fpa,passive=passive)
        result.update({f'fpa_rq_{name}':fpa['r_q'],f'fpa_between_{name}':fpa['between'],f'fpa_total_{name}':fpa['total'],f'fpa_S_{name}':fpa['S_loss'],
            f'mc_rq_{name}':passive['r_q'],f'passive_between_{name}':passive['between'],f'mc_total_{name}':passive['total']})
    context=c.context.astype(float)
    result.update(sga=sga,sga_strong=sga_strong,plugin_risk=float(functional_loss(natural,point,d).mean()),
        sd_mase=float(natural.astype(float).std(0,ddof=1).mean()/d),interval80_mase=float(np.diff(np.quantile(natural,[.1,.9],axis=0),axis=0).mean()/d),
        local_entropy=float(-np.sum(c.probabilities*np.log(c.probabilities))),seasonal_over_iqr=float(d/iqr),
        trend_iqr=float(c.window['trend_iqr']),missing_mass_A=components['full']['passive']['missing_mass_A'],missing_mass_B=components['full']['passive']['missing_mass_B'])
    # One auxiliary strictly-post-fork dispersion; not a primary shape feature.
    means=[]
    for a in forced:
        labels=group_labels[c.labels(a)];means.append(np.array([a['values'][labels==g,1:].astype(float).mean(0)/d for g in range(len(masses))]))
    result['post_vector_between']=float(np.mean(np.sum(masses[:,None]*means[0]*means[1],axis=0)-(masses@means[0])*(masses@means[1])))
    return result,components


def collect_window(run,w,bundle,mode,design,startup_share):
    started=time.perf_counter();pilot=mode=='pilot';rank=w['balanced_rank'];phase='pilot' if pilot else ('test' if mode=='test' else 'development')
    collector_root=run if phase=='development' else run/(phase+'_acquisition')
    c=base.Collector(collector_root,w,bundle,phase,design['source_id']);setup=time.perf_counter()-started
    if (c.directory/'complete.json').exists():return base.load(c.directory/'result.json')
    if len(c.tokens)>design['maximum_support_size']:raise ValueError('Tied support exceeds frozen technical capacity, never truncate')
    allocation_start=time.perf_counter();q=c.probabilities
    values=decode_token_samples_to_values(c.tokenizer,torch.tensor(c.tokens[:,None]),c.scale).numpy()[:,0].astype(float)
    labels=partition('numeric_dp',c.tokens,q,values,5,greedy=c.greedy);mass=group_distribution(q,labels);ng=len(mass)
    n=int(design['paths_per_group_block']);counts=np.repeat(n,ng);block_count=int(counts.sum())
    # Natural controls match total conditional draw count; graph uses full K20 blocks.
    allocation=dict(policy='numeric_dp_K5',token_ids=c.tokens,decoded_values=values,q50=q,group_labels=labels,masses=mass,
        counts_per_group_block=counts,paths_per_block=block_count,tied_support_size=len(q),
        token_seeds=[seed(rank,3,b,pilot) for b in (0,1)],suffix_seeds=[seed(rank,4,b,pilot) for b in (0,1)],
        natural_seeds=[seed(rank,5,b,pilot) for b in (0,1)],forecast_seed=seed(rank,1,0,pilot),
        independent='Forecast fixed before independent forced and natural blocks; token and suffix streams distinct; no draws reused as fresh samples.')
    save_json(c.directory/'allocation.json',clean(allocation));allocation_seconds=time.perf_counter()-allocation_start
    if mode=='test':
        forecast_record=c.draw('common_forecast_N60',60,seed=seed(rank,1,0));natural=forecast_record[1]['values'];point=natural.mean(0)
        fc=base.load(c.directory/'draw_costs'/f'{forecast_record[0]["task_id"]}.json')['collection_seconds']
        sga_record,_=entropy_and_graph(c,forecast_record[1],c.directory/'forecast_sga.json')
        sga=sga_record['score'];sga_cost=sga_record['replay_seconds']+sga_record['graph_seconds'];sgas=sga_record['scores']
    else:
        wid=w['window_id']
        with np.load(run/'historical_forecasts'/f'{wid}.npz') as a:natural=a['values'].copy();point=a['forecast'].copy();entropy=a['top20_entropy'].copy()
        provenance=next(x for x in base.load(run/'historical_forecast_provenance.json')['windows'] if x['window_id']==wid)
        graph_start=time.perf_counter();sgas=[sga_author_code(natural[i:i+20],entropy[i:i+20],w['seasonal_scale'])['sga_author_code'] for i in (0,20,40)]
        sga=float(np.mean(sgas));assert abs(sga-provenance['sga_score'])<1e-9
        fc=provenance['generation_seconds'];sga_cost=provenance['sga_replay_seconds']+provenance['sga_graph_seconds']
    with (c.directory/'fixed_forecast.npz').open('wb') as f:np.savez_compressed(f,forecast=point)
    point_hash=hashlib.sha256(point.tobytes()).hexdigest()
    # Rotate acquisition order by source rank; no score/outcome controls stopping.
    raw={};arm_order=['forced','natural'] if rank%2==0 else ['natural','forced'];arm_cost={}
    for arm in arm_order:
        armstart=time.perf_counter();records=[]
        for b in (0,1):
            if arm=='forced':
                first,groups=group_tokens(c.tokens,q,labels,counts,np.random.default_rng(seed(rank,3,b,pilot)))
                records.append(c.draw(f'forced_block{b}',len(first),first,seed(rank,4,b,pilot)))
            else:records.append(c.draw(f'independent_natural_block{b}',block_count,seed=seed(rank,5,b,pilot)))
        raw[arm]=records;arm_cost[arm]=dict(wall_seconds=time.perf_counter()-armstart,
            collection_seconds=sum(base.load(c.directory/'draw_costs'/f'{m["task_id"]}.json')['collection_seconds'] for m,_ in records))
    # Strengthened SGA adds authentic disjoint K20 graphs, never centroid paths.
    mc_arrays={k:np.concatenate([a[k] for _,a in raw['natural']]) for k in ['tokens','values']}
    extra_sga,_=entropy_and_graph(c,mc_arrays,c.directory/'extra_sga.json')
    strong=float(np.mean(sgas+extra_sga['scores']))
    feature_start=time.perf_counter()
    row,components=features(c,point,natural,[a for _,a in raw['natural']],[a for _,a in raw['forced']],labels,mass,c.tokens,sga,strong)
    feature_seconds=time.perf_counter()-feature_start
    parity=c.parity(raw['forced'][0][1]) if pilot or mode=='test' and rank<116 else []
    result=dict(status='complete',window=w,phase=phase,forecast_sha256=point_hash,forecast_dtype=str(point.dtype),
        features=row,components=components,allocation=allocation,paths_new=sum(len(a['tokens']) for arm in raw.values() for _,a in arm)+(60 if mode=='test' else 0),
        paths_common_forecast=60,paths_forced=2*block_count,paths_extra_natural=2*block_count,
        costs=dict(setup_seconds=setup,allocation_seconds=allocation_seconds,forecast_seconds=fc,sga_original_seconds=sga_cost,
            sga_extra_replay_seconds=extra_sga['replay_seconds'],sga_extra_graph_seconds=extra_sga['graph_seconds'],
            forced=arm_cost['forced'],natural=arm_cost['natural'],feature_seconds=feature_seconds,
            startup_amortized_seconds=startup_share,window_process_seconds=time.perf_counter()-started,
            forecast_cost_scope='measured current end-to-end component' if mode=='test' else 'historical generation and SGA components only; current acquisition reuses saved forecast'),
        parity=parity,observed_future_read=False)
    save_json(c.directory/'result.json',clean(result));c.finish(dict(result_sha256=base.sha(c.directory/'result.json'),forecast_sha256=point_hash))
    print('WINDOW_COMPLETE',phase,w['dataset_id'],w['series_id'],result['paths_new'],round(result['costs']['window_process_seconds'],3),flush=True)
    return result


def main(a):
    run=Path(a.root).resolve();plan=base.load(run/'sprint_plan.json')
    if (run/'complete.json').exists() or datetime.now(timezone.utc)>=datetime.fromisoformat(plan['new_science_stop_utc']):raise RuntimeError('Campaign science closed')
    design=base.load(run/('pilot_design.json' if a.mode=='pilot' else 'manifest.json'))
    for name,digest in design['sources'].items():
        if base.sha(ROOT/name)!=digest:raise ValueError('Frozen collection source changed: '+name)
    cache=base.load(ROOT/'result/incremental_campaign_20261126T132759Z/model_cache.json')
    for name,item in cache['files'].items():
        if base.sha(Path(cache['snapshot'])/name)!=item['sha256']:raise ValueError('Pinned checkpoint changed')
    windows=base.load(run/('test_cohort.json' if a.mode=='test' else 'development_cohort.json'))['pilot_windows' if a.mode=='pilot' else 'windows']
    torch.set_num_threads(4);torch.set_num_interop_threads(1);loadstart=time.perf_counter()
    bundle=load_chronos_t5_raw('amazon/chronos-t5-mini',device='cpu',dtype='float32',revision='bd6a4fde8403b8469acd0abd52852b29dbe61c7b',local_files_only=True,attn_implementation='eager');bundle[0].eval()
    startup=time.perf_counter()-PROCESS_START;save_json(run/f'{a.mode}_startup.json',dict(model_load_seconds=time.perf_counter()-loadstart,process_startup_seconds=startup,created_utc=datetime.now(timezone.utc).isoformat()))
    rows=[]
    with torch.inference_mode():
        for w in windows:
            if datetime.now(timezone.utc)>=datetime.fromisoformat(plan['new_science_stop_utc']):break
            rows.append(collect_window(run,w,bundle,a.mode,design,startup/len(windows)))
    save_json(run/f'{a.mode}_collection_complete.json',dict(status='complete' if len(rows)==len(windows) else 'partial',windows=len(rows),planned_windows=len(windows),paths_new=sum(x['paths_new'] for x in rows),process_seconds=time.perf_counter()-PROCESS_START))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--mode',choices=['pilot','development','test'],required=True);main(p.parse_args())
