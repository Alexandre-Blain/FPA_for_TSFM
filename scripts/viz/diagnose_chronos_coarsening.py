"""Full-token identification/estimator limits beyond the coarse residual label."""
import argparse
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from ensemble_store import read_snapshot
from chronos_consequence_information import natural_ht_energy,rms
from chronos_contribution_precision import pilot_centered_ht
from benchmark_chronos_methodological import load,save,digest,csv
from analyze_chronos_contribution import finalize,validate_reduction
from results_io import publish_directory


def main(args):
    root=Path(args.root);out=root/'coarsening_boundary'
    if out.exists():raise FileExistsError(out)
    validate_reduction(root/'historical');temp=out.with_suffix('.pending');temp.mkdir();shutil.copyfile(Path(__file__),temp/'executed_script.py')
    old=ROOT/'result/incremental_campaign_20261126T132759Z';prior=ROOT/'result/temporal_propagation_20261203/h1_v1'
    index=pd.read_csv(prior/'sample_manifest_index.csv');base=pd.read_csv(root/'historical/measurements.csv');base=base[(base.b==0)&base.support.eq('fixed22')&base.law.eq('unchanged')].set_index('window_id');rows=[]
    for w in [w for w in load(old/'cohort.json')['windows'] if w['study']=='H1']:
        wid=w['window_id'];directory=old/'H1'/wid;marker=load(directory/'complete.json');forks=load(directory/'forks.json')
        if digest(directory/'forks.json')!=marker['files']['forks.json']:raise ValueError('Finalized fork probabilities changed')
        f=forks[0];support=f['residual_support']
        if not support:
            coarse=float(base.loc[wid,'between_energy'])
            rows.append(dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],coarse_B=coarse,population_upper_endpoint_estimate=coarse,total_energy=float(base.loc[wid,'total_energy']),residual_mass=0.,
                residual_B_HT_zero=0.,residual_B_HT_pilot=0.,full_B_HT_zero=coarse,full_B_HT_pilot=coarse,residual_token_count=0,distinct_tokens_block0=0,distinct_tokens_block1=0,shared_token_count=0,residual_seen_mass=0.,minimum_overlapping_token_q=None,note='No residual: coarse partition already equals full token partition'))
            continue
        qr=np.array([f['probabilities'][str(t)] for t in support])/f['residual_mass'];lookup={t:i for i,t in enumerate(support)}
        part=index[index.window_id.eq(wid)];selected=part[((part.role=='residual')&(part.b==0))|((part.role=='natural')&(part.block==0))]
        ids=selected.object_id.tolist()
        if len(ids)!=3 or not set(ids)<=set(marker['object_ids']):raise ValueError('Two residual blocks and one independent natural pilot required')
        snapshot=read_snapshot(directory/'ensembles',ids,marker['scope'])
        for key,value in snapshot['manifest_sha256'].items():
            if value!=marker['manifest_sha256'][key]:raise ValueError('Selected finalized object changed')
        records=snapshot['records'];rr=sorted([(m,a) for m,a in records if m['identity']['role']=='residual'],key=lambda x:x[0]['identity']['block']);pilot=[a for m,a in records if m['identity']['role']=='natural'][0]
        context=rr[0][1]['context'];iqr=w['context_iqr'];coords=np.arange(1,23);paths=[(a['values'][:,coords]-context[-1])/iqr for m,a in rr];labels=[np.array([lookup[int(t)] for t in a['tokens'][:,0]]) for m,a in rr]
        pp=(pilot['values'][:,coords]-context[-1])/iqr;zero=natural_ht_energy(paths[0],labels[0],paths[1],labels[1],qr);centered=pilot_centered_ht(paths[0],labels[0],paths[1],labels[1],qr,pp)
        coarse=float(base.loc[wid,'between_energy']);upper=coarse+f['residual_mass']*rms(paths[0],paths[1]).mean();common=set(labels[0])&set(labels[1]);seen=set(labels[0])|set(labels[1])
        rows.append(dict(window_id=wid,dataset_id=w['dataset_id'],series_id=w['series_id'],coarse_B=coarse,population_upper_endpoint_estimate=upper,total_energy=float(base.loc[wid,'total_energy']),residual_mass=f['residual_mass'],
            residual_B_HT_zero=zero,residual_B_HT_pilot=centered,full_B_HT_zero=coarse+f['residual_mass']*zero,full_B_HT_pilot=coarse+f['residual_mass']*centered,
            residual_token_count=len(support),distinct_tokens_block0=len(set(labels[0])),distinct_tokens_block1=len(set(labels[1])),shared_token_count=len(common),residual_seen_mass=sum(qr[list(seen)]),minimum_overlapping_token_q=min(qr[list(common)]) if common else None,
            note='Population identification bounds only; sampled endpoints are not CI. Signed HT estimates retained; natural N20 pilot is independent, not a new draw from resampling.'))
    df=pd.DataFrame(rows);csv(temp/'full_token_boundary.csv',df)
    summary=[]
    for ds,block in [('ALL',df),*list(df.groupby('dataset_id'))]:
        summary.append(dict(dataset_id=ds,sources=len(block),coarse_mean=block.coarse_B.mean(),coarse_total_ratio=block.coarse_B.sum()/block.total_energy.sum(),upper_endpoint_ratio=block.population_upper_endpoint_estimate.sum()/block.total_energy.sum(),
            full_HT_zero_mean=block.full_B_HT_zero.mean(),full_HT_pilot_mean=block.full_B_HT_pilot.mean(),full_HT_zero_negative=int((block.full_B_HT_zero<0).sum()),full_HT_pilot_negative=int((block.full_B_HT_pilot<0).sum()),
            median_residual_mass=block.residual_mass.median(),median_shared_tokens=block.shared_token_count.median()))
    csv(temp/'summary_by_dataset.csv',summary);save(temp/'manifest.json',dict(status='complete',windows=len(df),source_sha256=digest(Path(__file__)),addendum_sha256=digest(root/'coarsening_boundary_addendum.json'),
        estimand='b0 strict22 full first-token energy information; coarse groups are a lower bound, no claim of small TOTAL first-token information from that lower bound',new_model_calls=0))
    # V1's optional last-selected-token flag treated short-support probability
    # choices as deliberate extremes. Primary statistics never use that flag.
    pairs=pd.read_csv(root/'historical/pair_contributions.csv');roles=pd.read_csv(ROOT/'result/temporal_propagation_20261203/candidate_design/candidate_roles.csv')
    extreme=set((r.window_id,int(r.b),int(r.token)) for r in roles.itertuples() if r.historical_role=='deliberate_numeric_extreme')
    corrected=np.array([(r.window_id,int(r.b),int(r.token_i)) in extreme if pd.notna(r.token_i) else False for r in pairs.itertuples()])
    corrected|=np.array([(r.window_id,int(r.b),int(r.token_j)) in extreme if pd.notna(r.token_j) else False for r in pairs.itertuples()])
    # Check actual historical role spelling rather than silently accepting it.
    if not extreme:raise ValueError('Historical extreme role label mismatch')
    pairs['includes_extreme_v1']=pairs['includes_extreme'];pairs['includes_extreme_corrected']=corrected
    mismatch=pairs.includes_extreme_v1.to_numpy()!=corrected
    csv(temp/'pair_role_correction.csv',pairs.loc[mismatch,['window_id','dataset_id','series_id','b','law','token_i','token_j','includes_extreme_v1','includes_extreme_corrected','includes_residual','contribution']])
    csv(temp/'pair_contribution_categories.csv',pairs.groupby(['dataset_id','b','law','includes_extreme_corrected','includes_residual'],as_index=False).agg(contribution=('contribution','sum'),pairs=('contribution','size')))
    save(temp/'pair_role_erratum.json',dict(optional_v1_flag_rows_corrected=int(np.sum(pairs.includes_extreme_v1.to_numpy()!=corrected)),primary_statistics_affected=False,
        explanation='Audit the optional last-selected-token flag against historical policy roles; zero corrected rows means actual outputs agree. A defensive future-source fix excludes supports shorter than5, where the last choice need not be a deliberate extreme. Original finalized reduction preserved.'))
    finalize(temp);publish_directory(temp,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
