"""Frozen layer comparisons on saved N20 consequences; no model calls."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from benchmark_chronos_methodological import load,save,digest
from chronos_layer_geometry import source_ridge
from chronos_whitebox_topology import cloud_descriptors,layer_product_metric,rips_barcodes,mst_lengths,lifetime_summary
from analyze_chronos_whitebox_topology import rank_correlation,GRAY
from results_io import publish_directory

GEOMETRY=['relative_l2','norm_ratio','unit_chord','nn_min','nn_mean','nn_max','nn_sd','centered_radius','anisotropy','effective_rank']
H0=['h0_delete_total','h0_delete_max','h0_delete_entropy']
LAYERS=['block0','block1','block2','block3','final']
TARGETS=['D','R_persistent','R_ar1','importance']


def verify(directory):
    marker=load(directory/'complete.json');assert marker['status']=='complete'
    for name,value in marker['files_sha256'].items():assert digest(directory/name)==value,(directory,name)
    return marker


def local_features(states,gi):
    norms=np.linalg.norm(states,axis=1);assert np.all(norms>0)
    unit=states/norms[:,None];desc,meta=cloud_descriptors(unit,gi)
    rows=[]
    for i,d in enumerate(desc):
        nn=np.array([v for k,v in d.items() if k.startswith('neighbor_')])
        rows.append(dict(relative_l2=float(np.linalg.norm(states[i]-states[gi])/norms[gi]),
              norm_ratio=float(norms[i]/norms[gi]),unit_chord=float(np.linalg.norm(unit[i]-unit[gi])),
              nn_min=float(nn.min()),nn_mean=float(nn.mean()),nn_max=float(nn.max()),nn_sd=float(nn.std()),
              **{k:d[k] for k in ['centered_radius','anisotropy','effective_rank',*H0]}))
    return rows,unit,meta


def product_h0(d):
    scale=float(np.median(d[np.triu_indices(len(d),1)]));d=d/scale
    b=rips_barcodes(d);mst=mst_lengths(d)
    np.testing.assert_allclose(np.sort(b[0][:,1]),np.sort(mst),atol=1e-12)
    base=lifetime_summary(b[0]);rows=[]
    for i in range(len(d)):
        sub=np.delete(np.delete(d,i,axis=0),i,axis=1);bars=rips_barcodes(sub)
        np.testing.assert_allclose(np.sort(bars[0][:,1]),np.sort(mst_lengths(sub)),atol=1e-12)
        delta=base-lifetime_summary(bars[0]);rows.append(dict(zip(H0,map(float,delta))))
    return rows


def features(root,pool):
    labels=pd.read_csv(root/'preflight/labels.csv');queries=load(root/'preflight/queries.json');rows=[];clouds=[];costs=[]
    capture=verify(root/'capture')
    for wid,value in capture['window_markers'].items():assert digest(root/'capture'/wid/'complete.json')==value
    for wid in sorted(labels.window_id.unique()):
        folder=root/'capture'/wid;verify(folder);meta=load(folder/'manifest.json')
        start=time.perf_counter()
        with np.load(folder/'hidden_states.npz') as z:
            for f in [q for q in queries if q['window_id']==wid]:
                tokens=f['selected_tokens'].copy();b=f['b'];g=f['greedy']
                if pool=='without_influential' and f['dataset_id']=='monash_electricity_hourly' and f['series_id']=='T000273' and b==0:
                    tokens.remove(4095)
                if pool=='without_all_extremes':tokens.remove(f['selected_tokens'][-1])
                gi=tokens.index(g);assert len(tokens)>=4
                allstates={l:np.array([z[f'b{b}_t{t}_blocks'][i,-1] for t in tokens],float) for i,l in enumerate(LAYERS[:4])}
                allstates['final']=np.array([z[f'b{b}_t{t}_final'][-1] for t in tokens],float)
                descriptions={};units={}
                for l,x in allstates.items():
                    descriptions[l],units[l],detail=local_features(x,gi)
                    clouds.append(dict(pool=pool,window_id=wid,dataset_id=f['dataset_id'],b=b,layer=l,
                        points=len(tokens),labeled_alternatives=len(tokens)-1,median_unit_distance=detail['scale'],
                        h1_bars=len(detail['h1']),anisotropy=detail['anisotropy'],effective_rank=detail['effective_rank']))
                product,scales=layer_product_metric(np.stack([units[l] for l in LAYERS[:4]],axis=1))
                product_rows=product_h0(product)
                for i,t in enumerate(tokens):
                    if t==g:continue
                    source=labels[(labels.window_id==wid)&(labels.b==b)&(labels.token==t)]
                    assert len(source)==1
                    row=source.iloc[0].to_dict();row['pool']=pool
                    row['deliberate_extreme']=t==f['selected_tokens'][-1]
                    row['is_influential']=(f['dataset_id']=='monash_electricity_hourly' and f['series_id']=='T000273' and b==0 and t==4095)
                    row['final_l2']=float(np.linalg.norm(allstates['final'][i]-allstates['final'][gi]))
                    norms=np.linalg.norm(allstates['final'],axis=1)
                    row['final_cosine']=float(1-allstates['final'][i]@allstates['final'][gi]/norms[i]/norms[gi])
                    for l in LAYERS:
                        row.update({l+'_'+key:value for key,value in descriptions[l][i].items()})
                    for key in GEOMETRY:
                        row['multi_'+key]=float(np.mean([descriptions[l][i][key] for l in LAYERS[:4]]))
                    row['multi_product_distance']=float(product[i,gi])
                    row.update({'multi_'+key:value for key,value in product_rows[i].items()})
                    row['log_jump']=float(np.log1p(row['J_IQR']))
                    row['signed_log_jump']=float(np.sign(row['signed_J_IQR'])*row['log_jump'])
                    row['saturating_jump']=row['signed_J_IQR']/(1+row['J_IQR'])
                    row['position_log_jump']=b/9*row['log_jump'];row['phi_log_jump']=row['phi']*row['log_jump']
                    rows.append(row)
        costs.append(dict(window_id=wid,pool=pool,feature_seconds=time.perf_counter()-start,
            model_load_amortized=meta['loading_seconds']/8,encoder_tokenization_seconds=meta['encoder_and_tokenization_seconds'],
            prefix_seconds=sum(x['shared_prefix_seconds'] for x in meta['timings']),
            candidate_capture_seconds=sum(x['capture_seconds'] for x in meta['timings']),
            validation_parity_seconds=sum(x['parity_seconds'] for x in meta['timings']),
            limitation='same replay acquisition, no prospective equal-total-cost selection reference'))
    frame=pd.DataFrame(rows).sort_values(['window_id','b','token']).reset_index(drop=True)
    expected={'all':96,'without_influential':95,'without_all_extremes':72}[pool];assert len(frame)==expected
    assert frame.groupby(['window_id','b']).size().min()>=3
    return frame,pd.DataFrame(clouds),pd.DataFrame(costs)


def groups():
    g0=GRAY+['q50'];numeric=g0+['log_jump','signed_log_jump','saturating_jump','position_log_jump','phi_log_jump']
    simple=['final_l2','final_cosine'];result={'G0':g0,'Numeric':numeric,'G1':g0+simple,'Numeric_G1':numeric+simple}
    for layer in [*LAYERS,'multi']:
        result['G2_'+layer]=numeric+simple+[layer+'_'+k for k in GEOMETRY]
        if layer=='multi':result['G2_'+layer]+=['multi_product_distance']
        result['MST_'+layer]=result['G2_'+layer]+[layer+'_'+k for k in H0]
        result['T0_'+layer]=result['MST_'+layer].copy() # exact redundancy control
    return result


def evaluate(frame):
    predictions=[];fits=[]
    representations=groups()
    for scheme,column in [('source','window_id'),('dataset','dataset_id')]:
        for heldout in sorted(frame[column].unique()):
            train=frame[frame[column]!=heldout];test=frame[frame[column]==heldout]
            assert not set(train.window_id)&set(test.window_id)
            for target in TARGETS:
                fitted={}
                for method,columns in representations.items():
                    if method.startswith('T0_'):
                        result,fit=fitted['MST_'+method[3:]]
                    else:
                        result,fit=source_ridge(train[columns],train[target+'_block0'],train.window_id,test[columns])
                    fitted[method]=(result,fit)
                    fits.append(dict(pool=frame.iloc[0].pool,scheme=scheme,heldout=heldout,target=target,method=method,
                        train_source_ids=sorted(train.window_id.unique()),columns=columns,fit=fit))
                    data=test[['pool','window_id','dataset_id','series_id','b','token','q50','is_influential']].copy()
                    data['scheme']=scheme;data['target']=target;data['method']=method
                    data['prediction']=result;data['truth']=test[target+'_block1'].to_numpy()
                    predictions.append(data)
    p=pd.concat(predictions,ignore_index=True);prefixes=[]
    keys=['pool','scheme','target','method','window_id','dataset_id','series_id','b']
    for key,cell in p.groupby(keys,sort=False):
        r=dict(zip(keys,key));y=cell.truth.to_numpy();pred=cell.prediction.to_numpy()
        chosen=cell.iloc[int(np.argmax(pred))]
        prefixes.append(r|dict(candidates=len(cell),mse=float(np.mean((pred-y)**2)),mae=float(np.mean(abs(pred-y))),
            spearman=rank_correlation(pred,y),regret=float(y.max()-chosen.truth),retrieved=float(chosen.truth),
            oracle=float(y.max()),selected_token=int(chosen.token),selected_q50=float(chosen.q50)))
    cell=pd.DataFrame(prefixes);source=cell.groupby(keys[:-1],sort=False).agg(
        mse=('mse','mean'),mae=('mae','mean'),spearman=('spearman','mean'),regret=('regret','mean'),retrieved=('retrieved','mean')).reset_index()
    summary=source.groupby(['pool','scheme','target','method']).agg(mse=('mse','mean'),mae=('mae','mean'),
        spearman=('spearman','mean'),regret=('regret','mean'),retrieved=('retrieved','mean')).reset_index()
    summary['rmse']=np.sqrt(summary.mse)
    ds=source.groupby(['pool','scheme','target','method','dataset_id']).agg(mse=('mse','mean'),regret=('regret','mean'),
        spearman=('spearman','mean')).reset_index();ds['rmse']=np.sqrt(ds.mse)
    return p,fits,cell,source,summary,ds


def main(args):
    begin=time.perf_counter();root=Path(args.root).resolve();pending=root/'analysis_v1.pending';pending.mkdir()
    tables={k:[] for k in ('candidates','clouds','costs','predictions','prefix_metrics','source_metrics','summary','per_dataset')};fits=[]
    for pool in ('all','without_influential','without_all_extremes'):
        f,c,cost=features(root,pool);start=time.perf_counter()
        p,fit,cell,source,summary,ds=evaluate(f);fits+=fit
        cost['all_fit_evaluation_seconds']=time.perf_counter()-start
        for name,value in zip(tables,(f,c,cost,p,cell,source,summary,ds)):tables[name].append(value)
        print('ANALYZED',pool,len(f),'labeled alternatives',flush=True)
    for name,value in tables.items():pd.concat(value,ignore_index=True).to_csv(pending/(name+'.csv'),index=False)
    save(pending/'fits.json',fits)
    save(pending/'manifest.json',dict(status='complete',utc=datetime.now(timezone.utc).isoformat(),
        elapsed_seconds=time.perf_counter()-begin,representations=groups(),layers=LAYERS,pools=['all','without_influential','without_all_extremes'],
        capture_sha256=digest(root/'capture/complete.json'),source_sha256=digest(__file__),new_paths=0,
        units='eight original sources; prefixes/candidates/layers/MC blocks are dependent; no confirmatory significance'))
    save(pending/'complete.json',dict(status='complete',files_sha256={p.name:digest(p) for p in pending.iterdir() if p.is_file()}))
    publish_directory(pending,root/'analysis_v1')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
