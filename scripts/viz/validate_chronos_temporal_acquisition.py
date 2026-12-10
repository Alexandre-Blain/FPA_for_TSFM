"""Known-Gaussian temporal reconstruction; fresh evaluation after selection.

Reconstruction at unobserved positions is explicitly a coarse approximation,
not an unbiased estimator of each D_t. Total mass uses fresh block estimates.
"""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from scientific_batch_store import ScientificBatchStore,atomic_json,seed_for,sha256


def estimate_block(d,s,t,outer,rng,n=4):
    # Z=sum sqrt(D_j)*epsilon_j, epsilon iid normal. Prefix terms cancel.
    b=float(np.sum(d[s:t]));v=2*float(np.sum(d[t:]))/n
    delta=rng.normal(0,np.sqrt(2*b),outer)
    a=delta+rng.normal(0,np.sqrt(v),outer);c=delta+rng.normal(0,np.sqrt(v),outer)
    values=a*c/2
    return float(values.mean()),float(values.std(ddof=1)/np.sqrt(outer)),outer*(s+2*(t-s)+4*n*(len(d)-t))


def reconstruct(d,method,pilot_rng,evaluation_rng):
    h=len(d);estimate=np.zeros(h);cost=0;selected=-1
    if method=='dense':
        for t in range(h):
            value,_,c=estimate_block(d,t,t+1,8,evaluation_rng);estimate[t]=value;cost+=c
    else:
        candidates=[]
        for s in range(0,h,8):
            value,se,c=estimate_block(d,s,s+8,8,pilot_rng);cost+=c
            candidates.append(value if method=='hierarchy_mean' else value+1.96*se)
        selected=int(np.argmax(candidates))
        for block,s in enumerate(range(0,h,8)):
            if block==selected:
                for t in range(s,s+8):
                    value,_,c=estimate_block(d,t,t+1,16,evaluation_rng);estimate[t]=value;cost+=c
            else:
                value,_,c=estimate_block(d,s,s+8,32,evaluation_rng);estimate[s:s+8]=value/8;cost+=c
    return estimate,cost,selected


def main(root):
    root=root.resolve();config=json.loads((root/'protocol.json').read_text())['config'];store=ScientificBatchStore(root)
    if (root/'temporal_complete.json').exists():raise FileExistsError('Temporal controls already finalized; use a new root')
    profiles={}
    for name,position in [('localized',12),('late',26)]:
        d=np.zeros(32);d[position]=1;profiles[name]=d
    profiles['spread']=np.ones(32)/32
    profiles['weak_early_then_terminal']=np.zeros(32);profiles['weak_early_then_terminal'][[12,31]]=[.01,.99]
    profiles['null']=np.zeros(32)
    methods=['dense','hierarchy_mean','hierarchy_ucb']
    protocol=dict(source_sha256=sha256(Path(__file__)),profiles={k:v.tolist() for k,v in profiles.items()},
                  methods=methods,repeats=config['repeats'],outer_units_per_replicate=256,inner_per_arm_block=4,
                  stage='optional B temporal reconstruction, synthetic only',
                  scope='known Gaussian linear Z; fresh evaluation; coarsened positions are biased profile approximations; no Chronos efficiency claim')
    if (root/'temporal_protocol.json').exists():
        if json.loads((root/'temporal_protocol.json').read_text())!=protocol:raise ValueError('Temporal protocol changed')
    else:atomic_json(root/'temporal_protocol.json',protocol)
    summary=[]
    for name,d in profiles.items():
        for method in methods:
            key='B_temporal_'+name+'_'+method;result=store.read(key)
            if result is None:
                rows=[]
                for rep in range(config['repeats']):
                    pilot=np.random.default_rng(seed_for(config['master_seed'],'temporal_pilot',name,method,rep))
                    evaluation=np.random.default_rng(seed_for(config['master_seed'],'temporal_evaluation',name,method,rep))
                    estimate,cost,selected=reconstruct(d,method,pilot,evaluation)
                    peaks=np.flatnonzero(d>0) if np.count_nonzero(d)<=2 else np.array([],int)
                    rows.append(dict(rep=rep,profile_rmse=float(np.sqrt(np.mean((estimate-d)**2))),
                                     profile_L1=float(np.sum(abs(estimate-d))),mass=float(estimate.sum()),
                                     peak_recall=float(len(set(np.argsort(estimate)[-len(peaks):])&set(peaks))/len(peaks)) if len(peaks) else None,
                                     selected_block=selected,decoded_positions_theoretical=int(cost)))
                result=dict(rows=rows);store.publish(key,result)
            frame=pd.DataFrame(result['rows']);error=frame.mass-d.sum()
            summary.append(dict(law=name,method=method,repeats=len(frame),profile_RMSE=float(frame.profile_rmse.mean()),
                                profile_L1=float(frame.profile_L1.mean()),total_mass_bias=float(error.mean()),
                                total_mass_bias_SE=float(error.std(ddof=1)/np.sqrt(len(error))),
                                peak_recall=float(frame.peak_recall.mean()) if frame.peak_recall.notna().any() else None,
                                mean_decoded_positions=float(frame.decoded_positions_theoretical.mean()),
                                scope='reconstruction, not pointwise unbiasedness; Gaussian proxy costs only'))
    pd.DataFrame(summary).to_csv(root/'B_temporal_acquisition.csv',index=False,lineterminator='\n')
    atomic_json(root/'temporal_complete.json',dict(status='complete',cells=len(summary),source_sha256=sha256(Path(__file__))))
    print('TEMPORAL_COMPLETE',len(summary))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);main(p.parse_args().root)
