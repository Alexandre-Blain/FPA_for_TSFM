"""Fixed-pool SGA order/threshold diagnostics. No generation or author edits."""
from __future__ import annotations
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from scientific_batch_store import ScientificBatchStore,atomic_json,sha256,seed_for
from chronos_discovery import dtw_distance,sga_author_code
from chronos_sga_audit import audit_metrics,risk_area_weights


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def graph_summary(paths,entropy,scale,order,threshold,distances):
    nodes=[dict(layer=-1,representative=-1,parent=set(),entropy=[])]
    observed=[]
    for path in order:
        previous=0;trace=[]
        for layer in range(paths.shape[1]//4):
            found=next((i for i,n in enumerate(nodes) if n['layer']==layer and
                        distances[layer,path,n['representative']]<=threshold),None)
            if found is None:
                found=len(nodes);nodes.append(dict(layer=layer,representative=path,parent=set(),entropy=[]))
            nodes[found]['parent'].add(previous)
            nodes[found]['entropy'].append(float(entropy[path,4*layer:4*layer+4].mean()))
            previous=found;trace.append(found)
        observed.append(tuple(trace))
    centrality={};base={};pathcount={}
    for i in sorted(range(len(nodes)),key=lambda i:nodes[i]['layer']):
        n=nodes[i];base[i]=1+.1*sum(base[j] for j in n['parent'])
        w=1+float(np.mean(n['entropy'])) if n['entropy'] else 1.
        centrality[i]=w+.1*sum(centrality[j] for j in n['parent'])
        pathcount[i]=sum(pathcount[j] for j in n['parent']) if i else 1
    last=paths.shape[1]//4-1
    possible=sum(pathcount[i] for i,n in enumerate(nodes) if n['layer']==last)
    observed_count=len(set(observed))
    return dict(score=sum(centrality.values()),base_score=sum(base.values()),
                entropy_score=sum(centrality.values())-sum(base.values()),
                nodes=len(nodes),edges=sum(len(n['parent']) for n in nodes),
                possible_graph_paths=possible,observed_graph_paths=observed_count,
                unobserved_graph_path_fraction=1-observed_count/possible)


def main(args):
    root=args.root.resolve();config=load(root/'protocol.json')['config'];store=ScientificBatchStore(root)
    if (root/'D_complete.json').exists():raise FileExistsError('D already finalized')
    jobs=load(args.pair/'state.json')['jobs'];cohort=[];scores=[];exclusions=[];details=[]
    for job in jobs:
        directory=args.pair/job['name'];marker=load(directory/'complete.json')
        if marker['status']!='complete':raise ValueError('Native job incomplete')
        for f,h in marker['files'].items():
            if sha256(directory/f)!=h:raise ValueError('Native capture changed: '+f)
        native=directory/'work/output/main'/job['dataset']/'amazon/chronos-t5-mini'
        read=lambda name:{r['id']:r for r in (json.loads(line) for line in (native/name).open(encoding='utf-8'))}
        metadata=read('series_metadata.jsonl');multiple=read('responses_data.jsonl');once=read('response_data.jsonl')
        uncertainty=load(native/'u_dict_sga_SGA.json')
        if set(metadata)!=set(multiple) or set(metadata)!=set(once) or set(metadata)!=set(uncertainty):
            raise ValueError('Misaligned native cohort')
        panel=sorted(metadata)[:config['sga_panel']]
        freeze=dict(dataset=job['dataset'],seed=job['seed'],panel=panel,
                    native_marker_sha256=sha256(directory/'complete.json'),
                    permutations=config['sga_permutations'],thresholds=config['sga_threshold_multipliers'],
                    panel_rule='first sorted IDs, chosen without scores/losses',
                    code_sha256=sha256(Path(__file__)))
        pname=root/f"D_protocol_{job['dataset']}.json"
        if pname.exists():
            if load(pname)!=freeze:raise ValueError('D freeze changed')
        else:atomic_json(pname,freeze)
        losses=[];u=[];ids=[]
        for sid in sorted(metadata):
            scale=float(metadata[sid]['seasonal_error'])
            y=np.asarray(once[sid]['y_true'],float);f=np.asarray(once[sid]['y_pred'],float)
            if f.shape!=y.shape:raise ValueError('Unexpected native point forecast shape')
            if not np.allclose(y,np.asarray(multiple[sid]['y_true']),rtol=0,atol=0):
                raise ValueError('Native target mismatch')
            if scale<=0 or not np.isfinite(y).all():
                exclusions.append(dict(dataset=job['dataset'],id=sid,reason='nonpositive seasonal denominator or nonfinite target'));continue
            loss=float(np.mean(abs(y-f))/scale)
            losses.append(loss);u.append(uncertainty[sid]);ids.append(sid)
        losses=np.asarray(losses);u=np.asarray(u);order=np.argsort(u);weights=risk_area_weights(len(u))
        literal_area=float(weights@losses[order]);oracle=float(weights@np.sort(losses));random=float(losses.mean()*weights.sum())
        literal_ne=(literal_area-oracle)/(random-oracle)
        if abs(literal_ne-float(job['native_scores']['NEAURC']))>1e-5:
            raise ValueError('Native full-cohort metric parity failed')
        scores.append(dict(dataset=job['dataset'],seed=job['seed'],native_literal_NE=literal_ne,
                           published_reference=job['reference'],native_reported_NE=float(job['native_scores']['NEAURC']),
                           **audit_metrics(u,losses)))
        for rank,i in enumerate(order):
            cohort.append(dict(dataset=job['dataset'],id=ids[i],rank=rank+1,N=len(ids),loss=losses[i],score=u[i],
                               aurc_weight=weights[rank],aurc_contribution=weights[rank]*losses[i]))
        for sid in panel:
            key=f"D_{job['dataset']}_{sid}"
            ready=store.read(key)
            if ready is None:
                responses=multiple[sid]['responses']
                paths=np.array([r['predicted series'] for r in responses],float)
                entropy=-np.array([r['prob_info']['neg entropy'] for r in responses],float)
                if paths.shape!=entropy.shape or paths.shape!=(20,job['horizon']):raise ValueError('Invalid aligned K20 pool')
                if np.any(entropy<0) or np.any(entropy>np.log(20)+1e-6):raise ValueError('Unexpected entropy convention')
                scale=float(metadata[sid]['seasonal_error']);effective=max(abs(scale),1e-4)
                distances=np.empty((paths.shape[1]//4,20,20))
                for layer in range(len(distances)):
                    segment=paths[:,layer*4:layer*4+4]/effective
                    for i in range(20):
                        for j in range(20):distances[layer,i,j]=dtw_distance(segment[i],segment[j])/4
                base=graph_summary(paths,entropy,effective,np.arange(20),.25,distances)
                independent=sga_author_code(paths,entropy,scale)['sga_author_code']
                if abs(base['score']-uncertainty[sid])>1e-9 or abs(base['score']-independent)>1e-9:
                    raise ValueError('Graph reconstruction parity failed')
                point=np.asarray(once[sid]['y_pred'],float)
                passive_sd=float(np.mean(paths.std(0,ddof=1))/effective)
                passive_risk=float(np.mean(abs(paths-point))/effective)
                rng=np.random.default_rng(seed_for(config['master_seed'],'D',job['dataset'],sid));rows=[]
                started=time.perf_counter()
                for permutation in range(config['sga_permutations']+1):
                    ix=np.arange(20) if permutation==0 else rng.permutation(20)
                    if not np.isclose(np.mean(paths[ix].std(0,ddof=1))/effective,passive_sd,atol=1e-12):raise ValueError('SD order control failed')
                    if not np.isclose(np.mean(abs(paths[ix]-point))/effective,passive_risk,atol=1e-12):raise ValueError('Risk order control failed')
                    for multiplier in config['sga_threshold_multipliers']:
                        rows.append(dict(dataset=job['dataset'],id=sid,permutation=permutation,multiplier=multiplier,
                                         **graph_summary(paths,entropy,effective,ix,.25*multiplier,distances)))
                ready=dict(rows=rows,seconds=time.perf_counter()-started,passive_sd=passive_sd,
                           passive_risk=passive_risk,baseline_parity_error=abs(base['score']-uncertainty[sid]))
                store.publish(key,ready)
            details.extend(ready['rows'])
            print('D_SOURCE',job['dataset'],sid,flush=True)
    pd.DataFrame(cohort).to_csv(root/'D_aurc_contributions.csv',index=False,lineterminator='\n')
    pd.DataFrame(scores).to_csv(root/'D_full_cohort_metrics.csv',index=False,lineterminator='\n')
    pd.DataFrame(exclusions).to_csv(root/'D_exclusions.csv',index=False,lineterminator='\n')
    frame=pd.DataFrame(details);frame.to_csv(root/'D_order_threshold_graphs.csv',index=False,lineterminator='\n')
    summaries=[]
    for (dataset,sid,mult),part in frame.groupby(['dataset','id','multiplier']):
        changed=part[part.permutation>0].score.to_numpy();base=float(part[part.permutation==0].score.iloc[0])
        summaries.append(dict(dataset=dataset,id=sid,multiplier=mult,baseline=base,permutation_mean=float(changed.mean()),
                              permutation_sd=float(changed.std(ddof=1)),minimum=float(changed.min()),maximum=float(changed.max()),
                              changed_fraction=float(np.mean(abs(changed-base)>1e-10)),
                              max_unobserved_path_fraction=float(part.unobserved_graph_path_fraction.max())))
    pd.DataFrame(summaries).to_csv(root/'D_order_summary.csv',index=False,lineterminator='\n')
    atomic_json(root/'D_complete.json',dict(status='complete',datasets=len(jobs),panel_sources=int(frame[['dataset','id']].drop_duplicates().shape[0]),
                  graph_evaluations=len(frame),new_sampling=False,scope='fixed pools, deterministic ID-selected development panels only',
                  files={n:sha256(root/n) for n in ['D_full_cohort_metrics.csv','D_aurc_contributions.csv','D_exclusions.csv',
                          'D_order_threshold_graphs.csv','D_order_summary.csv']}))
    print('D_COMPLETE',len(frame),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--pair',type=Path,default=ROOT/'result/sga_native_pair_20261209T111028Z')
    main(p.parse_args())
