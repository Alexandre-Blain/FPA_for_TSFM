"""Fresh-path replication and precision review; finalized inputs only."""
from __future__ import annotations
import argparse
from pathlib import Path
import shutil
import sys
import time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from chronos_consequence_information import (LAWS,conditional_label_test,energy_cross,context_impulse,transform,natural_ht_energy,fitted_response_kernel)
from chronos_temporal_propagation import context_phi,temporal_supports,seed_for
from chronos_offline_precision import holm,distances
from chronos_contribution_precision import pilot_centered_ht,natural_poststratified_energy
from benchmark_chronos_methodological import complete_snapshot,load,save,digest,csv
from analyze_chronos_contribution import archive,finalize,pair_data,validate_reduction
from results_io import publish_directory


def archive_review(out):
    hashes=archive(out)
    for path in [Path(__file__),ROOT/'code/chronos_fpa/analysis/chronos_contribution_precision.py']:
        name=path.relative_to(ROOT).as_posix();dest=out/'source_used'/name;dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,dest);hashes[name]=digest(path)
    return hashes


def targeted(root,perms):
    out=root/'replication_review'
    if out.exists():raise FileExistsError(out)
    temp=out.with_suffix('.v2.pending');temp.mkdir();sources=archive_review(temp);rows=[];profiles=[];kernels=[];receipts=[]
    for spec in load(root/'targeted/cohort.json')['windows']:
        w=spec['window'];directory=root/'targeted/replication'/w['window_id']
        if not (directory/'complete.json').exists():continue
        marker,records=complete_snapshot(directory);design=load(directory/'design.json');b=design['b'];g=design['greedy'];tokens=[t for t in design['tokens'] if t!=g]
        arrays={t:pair_data(records,'conditional',b,t) for t in design['tokens']};ref=arrays[g];null=pair_data(records,'null',b,g)
        context=records[0][1]['context'];greedy=records[0][1]['greedy_values'];iqr=float(w['context_iqr']);phi=context_phi(context);fit=context_impulse(context,w['lag']);coords=temporal_supports(b)['fixed22']
        for token in tokens:
            a=arrays[token];jump=float(a[0][0,b]-ref[0][0,b]);row=dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],b=b,token=token,
                named=token==design['named_token'],q50=design['q50'][str(token)],p_sel=design['p_sel'][str(token)],J_iqr=jump/iqr,arp_radius=fit['spectral_radius'])
            for law in LAWS:
                left=[transform(a[0],b,coords,greedy[b],iqr,phi,fit['impulse'],law,context[-1]),transform(ref[0],b,coords,greedy[b],iqr,phi,fit['impulse'],law,context[-1])]
                right=[transform(a[1],b,coords,greedy[b],iqr,phi,fit['impulse'],law,context[-1]),transform(ref[1],b,coords,greedy[b],iqr,phi,fit['impulse'],law,context[-1])]
                test=conditional_label_test(left,right,[.5,.5],perms,np.random.default_rng(seed_for(f'replication:{w["window_id"]}:{token}:{law}',2026120401)))
                row[f'{law}_p']=test['p'];row[f'{law}_energy_cross']=4*energy_cross(left,right,[.5,.5])['between_energy']
                for block in (0,1):row[f'{law}_EDV_block{block}']=distances((left if block==0 else right)[0],(left if block==0 else right)[1])['ed']
            row['p_iut4']=max(row[f'{law}_p'] for law in LAWS);row['p_iut3']=max(row[f'{law}_p'] for law in LAWS[:3])
            train=[t for t in tokens if t!=token];j=np.array([arrays[t][0][0,b]-ref[0][0,b] for t in train])/iqr
            responses=np.array([(arrays[t][0][:,coords].mean(0)-ref[0][:,coords].mean(0))/iqr for t in train])
            if not len(train) or j@j<=1e-14:
                row.update(kernel_available=False,kernel_unavailable_reason='No other nonzero-jump q50-supported alternative in the frozen token grid')
            else:
                row['kernel_available']=True
                kernel=fitted_response_kernel(j,responses);validation=(a[1][:,coords].mean(0)-ref[1][:,coords].mean(0))/iqr
                residual=validation-(jump/iqr)*kernel
                rng=np.random.default_rng(seed_for(f'kernel_bootstrap:{w["window_id"]}:{token}',2026120401));boot=[]
                # Whole-path resampling reflects finite ensemble uncertainty only.
                # One G0/G1 draw is shared across every training/validation token.
                for _ in range(999):
                    rg0=ref[0][rng.integers(len(ref[0]),size=len(ref[0]))][:,coords].mean(0)/iqr
                    rg1=ref[1][rng.integers(len(ref[1]),size=len(ref[1]))][:,coords].mean(0)/iqr
                    tr=np.array([arrays[t][0][rng.integers(len(arrays[t][0]),size=len(arrays[t][0]))][:,coords].mean(0)/iqr-rg0 for t in train])
                    va=a[1][rng.integers(len(a[1]),size=len(a[1]))][:,coords].mean(0)/iqr-rg1
                    boot.append(va-(jump/iqr)*fitted_response_kernel(j,tr))
                lo,hi=np.quantile(boot,[.025,.975],axis=0)
                row.update(kernel_validation_RMS=float(np.sqrt(np.mean(residual**2))),kernel_train_max_abs_J=float(np.max(abs(j))),kernel_extrapolation=abs(jump/iqr)>np.max(abs(j)),
                    kernel_pointwise95_residual_nonzero=int(np.sum((lo>0)|(hi<0))),kernel_CI_scope='descriptive finite-ensemble bootstrap, shared G preserved, not independent model draws or nonlinear mechanism test')
                for h,k,v,l,u in zip(coords-b,kernel,residual,lo,hi):kernels.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],b=b,token=token,lag=int(h),kappa=k,residual=v,CI95_low=l,CI95_high=u))
            for block in (0,1):
                delta=(a[block][:,b+1:].mean(0)-ref[block][:,b+1:].mean(0))/iqr
                row[f'early8_mean_block{block}']=float(delta[:8].mean());row[f'late8_mean_block{block}']=float(delta[14:22].mean())
                for h,v in enumerate(delta,1):profiles.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],b=b,token=token,named=row['named'],q50=row['q50'],J_iqr=jump/iqr,block=block,lag=h,delta_mean=v,
                    G_sd=float(ref[block][:,b+h].std(ddof=1)/iqr),A_sd=float(a[block][:,b+h].std(ddof=1)/iqr),null_delta=float((null[block][:,b+h].mean()-ref[block][:,b+h].mean())/iqr)))
            rows.append(row)
        nulltest=conditional_label_test([ref[0][:,coords]/iqr,null[0][:,coords]/iqr],[ref[1][:,coords]/iqr,null[1][:,coords]/iqr],[.5,.5],perms,np.random.default_rng(seed_for(f'replication_null:{w["window_id"]}',2026120401)))
        receipts.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],snapshot_id=marker['snapshot_id'],paths=marker['paths'],null_p=nulltest['p'],context_sha256=w['context_sha256']))
        print('REPLICATED REVIEW',w['dataset_id'],w['series_id'],flush=True)
    df=pd.DataFrame(rows);df['holm_all_neighbors4']=holm(df.p_iut4.to_numpy())
    named=df[df.named].copy();named['holm_named4']=holm(np.r_[named.p_iut4.to_numpy(),np.ones(4-len(named))])[:len(named)]
    named['holm_named3']=holm(np.r_[named.p_iut3.to_numpy(),np.ones(4-len(named))])[:len(named)]
    csv(temp/'alternatives.csv',df);csv(temp/'named_cases.csv',named);csv(temp/'profiles.csv',profiles);csv(temp/'fitted_kernels.csv',kernels);csv(temp/'null_controls.csv',receipts)
    save(temp/'summary.json',dict(status='complete',cases=len(receipts),alternatives=len(df),named_four_law_rejections=int((named.holm_named4<=.05).sum()),named_three_law_rejections=int((named.holm_named3<=.05).sum()),
        paths=sum(r['paths'] for r in receipts),test='block0 fixed energy witness; whole block1 path relabelings; named Holm4; all-neighbor separate exploratory family',permutations=perms,
        scope='Fresh independent model draws at four fixed old contexts, not a prospective new-source cohort. Fitted response kernel uncertainty and extrapolation are not causal nonlinearity evidence.',source_hashes=sources))
    finalize(temp);publish_directory(temp,out)


def precision_gate(root):
    validate_reduction(root/'historical');historical=load(root/'historical/summary.json');eligible=load(root/'eligibility.json')['initial'];contexts=[]
    datasets=load(root/'sprint_plan.json')['prospective_common']['datasets']
    for ds in datasets:
        choices=[r for r in eligible if r['window']['dataset_id']==ds and (root/'prospective'/r['window']['window_id']/'complete.json').exists()]
        if choices:contexts.append(choices[0])
    run=historical['primary_b0_rejections']>=10 and len(historical['primary_positive_datasets'])>=2 and len(contexts)==5
    path=root/'precision_gate.json'
    if path.exists():raise FileExistsError(path)
    save(path,dict(run=run,contexts=contexts,historical_primary_b0_rejections=historical['primary_b0_rejections'],historical_positive_datasets=historical['primary_positive_datasets'],
        complete_context_datasets=[r['window']['dataset_id'] for r in contexts],frozen_rule='>=10/320 b0 weighted IUT4/Holm320 rejections across>=2 datasets AND one complete eligible prospective context from each of five datasets',historical_seal_sha256=digest(root/'historical/complete.json')))
    print('PRECISION GATE',run,flush=True)


def precision_review(root):
    out=root/'precision_review'
    if out.exists():raise FileExistsError(out)
    temp=out.with_suffix('.pending');temp.mkdir();sources=archive_review(temp);rows=[];summaries=[]
    for row in load(root/'precision_gate.json')['contexts']:
        w=row['window'];directory=root/'precision'/w['window_id']
        if not (directory/'complete.json').exists():continue
        marker,records=complete_snapshot(directory);design=load(directory/'design.json');g=design['greedy'];a=design['alternative'];weights=np.array([design['q50'][str(g)],design['q50'][str(a)],design['q50']['residual']])
        context=records[0][1]['context'];iqr=float(np.subtract(*np.percentile(context,[75,25])));coords=np.arange(1,23)
        pilot_marker,pilot_records=complete_snapshot(root/'prospective'/w['window_id'])
        pilot_group=[(m,v) for m,v in pilot_records if m['identity']['role']=='natural' and m['identity']['block']==0]
        if len(pilot_group)!=1 or len(pilot_group[0][1]['values'])!=200:raise ValueError('Fixed independent N200 pilot required')
        pilot_m,pilot_v=pilot_group[0];pilot=(pilot_v['values'][:,coords]-context[-1])/iqr
        pilot_cost=pilot_m['metadata']['generation_seconds']
        for rep in range(8):
            for method in ('FPA','MC'):
                subset=[(m,v) for m,v in records if m['identity']['label'].startswith(f'rep{rep}_{method}_')];gen=sum(m['metadata']['generation_seconds'] for m,v in subset)
                started=time.perf_counter();counts=[]
                if method=='FPA':
                    blocks=[]
                    for block in (0,1):
                        groups=[]
                        for label in ('G','A','R'):
                            pair=[v['values'] for m,v in subset if m['identity']['label']==f'rep{rep}_FPA_{label}_block{block}']
                            if len(pair)!=1:raise ValueError('Missing FPA block')
                            groups.append((pair[0][:,coords]-context[-1])/iqr)
                        blocks.append(groups)
                    estimate=energy_cross(*blocks,weights)['between_energy'];counts=[32,32,32,32,32,32]
                else:
                    blocks=[];labels=[]
                    for block in (0,1):
                        pair=[v for m,v in subset if m['identity']['block']==block]
                        if len(pair)!=1:raise ValueError('Missing natural block')
                        values=pair[0];blocks.append((values['values'][:,coords]-context[-1])/iqr);labels.append(np.where(values['tokens'][:,0]==g,0,np.where(values['tokens'][:,0]==a,1,2)))
                        counts.extend(np.bincount(labels[-1],minlength=3).tolist())
                    estimate=natural_ht_energy(blocks[0],labels[0],blocks[1],labels[1],weights)
                estimator=time.perf_counter()-started
                rows.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],rep=rep,method=method,estimate=estimate,generation_seconds=gen,estimator_seconds=estimator,
                    setup_charge=marker['setup_seconds']/8,total_seconds=gen+estimator+marker['setup_seconds']/8,counts=';'.join(map(str,counts)),zero_count_strata=sum(n==0 for n in counts),paths=192))
                if method=='MC':
                    started=time.perf_counter();estimate2=pilot_centered_ht(blocks[0],labels[0],blocks[1],labels[1],weights,pilot);estimator2=time.perf_counter()-started
                    rows.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],rep=rep,method='MC_pilot_centered',estimate=estimate2,generation_seconds=gen,estimator_seconds=estimator2,
                        setup_charge=(marker['setup_seconds']+pilot_cost+pilot_marker['setup_seconds'])/8,total_seconds=gen+estimator2+(marker['setup_seconds']+pilot_cost+pilot_marker['setup_seconds'])/8,
                        counts=';'.join(map(str,counts)),zero_count_strata=sum(n==0 for n in counts),paths=192,pilot_paths_charged_per_rep=25,pilot_object_id=pilot_m['task_id']))
                    for label,anchor in [('MC_poststratified',None),('MC_poststratified_pilot',pilot)]:
                        started=time.perf_counter();estimate3=natural_poststratified_energy(blocks[0],labels[0],blocks[1],labels[1],weights,anchor);estimator3=time.perf_counter()-started
                        setup=(marker['setup_seconds']+(pilot_cost+pilot_marker['setup_seconds'] if anchor is not None else 0))/8
                        rows.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],rep=rep,method=label,estimate=estimate3,generation_seconds=gen,estimator_seconds=estimator3,
                            setup_charge=setup,total_seconds=gen+estimator3+setup,counts=';'.join(map(str,counts)),zero_count_strata=sum(n==0 for n in counts),paths=192,pilot_paths_charged_per_rep=25 if anchor is not None else 0))
        frame=pd.DataFrame(rows);one=frame[frame.window_id.eq(w['window_id'])];fp=one[one.method.eq('FPA')].sort_values('rep');mc=one[one.method.eq('MC')].sort_values('rep')
        va=float(fp.estimate.var(ddof=1));vb=float(mc.estimate.var(ddof=1));ratio=va/vb if vb>0 else None
        rng=np.random.default_rng(seed_for(f'precision_bootstrap:{w["window_id"]}',2026120401));boot=[]
        for _ in range(4999):
            indices=rng.integers(8,size=8);aa=fp.estimate.to_numpy()[indices];bb=mc.estimate.to_numpy()[indices]
            if bb.var(ddof=1)>0:boot.append(aa.var(ddof=1)/bb.var(ddof=1))
        strong=one[one.method.eq('MC_pilot_centered')].sort_values('rep');vs=float(strong.estimate.var(ddof=1));strong_ratio=va/vs if vs>0 else None
        ps=one[one.method.eq('MC_poststratified')].sort_values('rep');pp=one[one.method.eq('MC_poststratified_pilot')].sort_values('rep')
        summaries.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],repetitions=8,FPA_mean=fp.estimate.mean(),MC_mean=mc.estimate.mean(),FPA_variance=va,MC_variance=vb,variance_ratio=ratio,
            cost_ratio=fp.total_seconds.mean()/mc.total_seconds.mean(),FPA_mean_seconds=fp.total_seconds.mean(),MC_mean_seconds=mc.total_seconds.mean(),variance_ratio_CI95_low=np.quantile(boot,.025),variance_ratio_CI95_high=np.quantile(boot,.975),
            MC_centered_mean=strong.estimate.mean(),MC_centered_variance=vs,variance_ratio_stronger=strong_ratio,cost_ratio_stronger=fp.total_seconds.mean()/strong.total_seconds.mean(),MC_centered_mean_seconds=strong.total_seconds.mean(),
            MC_poststratified_mean=ps.estimate.mean(),MC_poststratified_variance=ps.estimate.var(ddof=1),variance_ratio_poststratified=va/ps.estimate.var(ddof=1),cost_ratio_poststratified=fp.total_seconds.mean()/ps.total_seconds.mean(),
            MC_poststratified_pilot_mean=pp.estimate.mean(),MC_poststratified_pilot_variance=pp.estimate.var(ddof=1),variance_ratio_poststratified_pilot=va/pp.estimate.var(ddof=1),cost_ratio_poststratified_pilot=fp.total_seconds.mean()/pp.total_seconds.mean(),
            interval_scope='descriptive paired bootstrap across eight fresh repetitions, small fixed cohort; no population inference',FPA_negative=int((fp.estimate<0).sum()),MC_negative=int((mc.estimate<0).sum()),MC_zero_strata=int(mc.zero_count_strata.sum())))
        print('PRECISION REVIEW',w['dataset_id'],w['series_id'],'variance ratio',ratio,flush=True)
    df=pd.DataFrame(summaries);match=int(df.cost_ratio.between(.8,1.25).sum()) if len(df) else 0;gain=int((df.variance_ratio<=.8).sum()) if len(df) else 0
    csv(temp/'independent_repetitions.csv',rows);csv(temp/'by_context.csv',df)
    match_strong=int(df.cost_ratio_stronger.between(.8,1.25).sum()) if len(df) else 0;gain_strong=int((df.variance_ratio_stronger<=.8).sum()) if len(df) else 0
    robust_variance=df[['variance_ratio','variance_ratio_stronger','variance_ratio_poststratified','variance_ratio_poststratified_pilot']].max(axis=1)
    robust_gain=int((robust_variance<=.8).sum());robust_cost=int(np.logical_and.reduce([df[c].between(.8,1.25) for c in ('cost_ratio','cost_ratio_stronger','cost_ratio_poststratified','cost_ratio_poststratified_pilot')]).sum())
    save(temp/'summary.json',dict(status='complete',contexts=len(df),independent_model_repetitions_per_method_context=8,estimand='same exhaustive G/A/residual B_energy on strict22, fixed context-last zero anchor for HT',
        cost_matched_contexts=match,variance_target_contexts=gain,practical_gate=bool(len(df)==5 and match>=4 and gain>=3),source_hashes=sources,
        stronger_cost_matched_contexts=match_strong,stronger_variance_target_contexts=gain_strong,stronger_practical_gate=bool(len(df)==5 and match_strong>=4 and gain_strong>=3),stronger_comparator_addendum_sha256=digest(root/'precision_comparator_addendum.json'),
        robust_variance_target_contexts=robust_gain,robust_cost_matched_contexts=robust_cost,robust_sensitivity_target=bool(len(df)==5 and robust_gain>=3 and robust_cost>=4),poststratification_addendum_sha256=digest(root/'poststratification_comparator_addendum.json'),
        limitation='Variance, not forecasting RMSE or calibration; natural HT anchor fixed before draws; eight replicates cannot establish a broad efficiency advantage.'))
    finalize(temp);publish_directory(temp,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--mode',choices=['targeted','precision_gate','precision'],required=True);p.add_argument('--permutations',type=int,default=19999)
    args=p.parse_args();root=Path(args.root).resolve()
    if args.mode=='targeted':targeted(root,args.permutations)
    elif args.mode=='precision_gate':precision_gate(root)
    else:precision_review(root)
