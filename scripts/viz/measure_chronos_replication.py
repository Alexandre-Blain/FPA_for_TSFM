"""Measure finalized prospective references only; no pretrained model is loaded."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
from ensemble_store import read_snapshot
from results_io import save_json,publish_directory
from chronos_replication import partition_labels,resolution_estimates
from chronos_replication_uncertainty import reference_jackknife,bootstrap_cross_resolution
from chronos_full_token_information import coarsen_matrix,between
from chronos_consequence_information import context_impulse,transform,conditional_label_test,LAWS


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def quantile(values):return list(map(float,np.nanquantile(values,[.025,.975])))


def checked_reference(run,window):
    directory=run/'reference'/window['window_id'];marker=load(directory/'complete.json')
    query=load(directory/'query.json')
    if any(sha(directory/name)!=digest for name,digest in marker.get('metadata_sha256',{}).items()):
        raise ValueError('Reference metadata/cost seal mismatch')
    if sha(directory/'query.npz')!=query['query_sha256']:raise ValueError('Reference query changed')
    snapshot=read_snapshot(directory/'ensembles',expected_scope=marker['scope'])
    if marker['snapshot_id']!=snapshot['snapshot_id'] or marker['manifest_sha256']!=snapshot['manifest_sha256']:
        raise ValueError('Reference seal/snapshot mismatch')
    records={m['identity']['label']:(m,a) for m,a in snapshot['records']}
    if set(records)!={'reference_block0','reference_block1'}:raise ValueError('Two independent reference blocks required')
    tokens=np.array(sorted(map(int,query['q50'])),int);q=np.array([query['q50'][str(t)] for t in tokens])
    arrays=[records[f'reference_block{b}'][1] for b in (0,1)]
    labels=[np.searchsorted(tokens,a['tokens'][:,0]) for a in arrays]
    for a,l in zip(arrays,labels):
        if np.any(l>=len(tokens)) or not np.array_equal(tokens[l],a['tokens'][:,0]):raise ValueError('Natural/forced token outside q50')
        if not np.all(np.bincount(l,minlength=len(tokens))==marker['N_per_block_token']):raise ValueError('Reference cardinality mismatch')
        if hashlib.sha256(a['context'].tobytes()).hexdigest()!=window['context_sha256']:raise ValueError('Context checksum changed')
    return directory,marker,query,tokens,q,arrays,labels


def measure_window(run,window,protocol,destination):
    start=time.perf_counter();directory,marker,query,tokens,q,arrays,labels=checked_reference(run,window)
    context=arrays[0]['context'];iqr=window['context_iqr'];center=float(context[-1]);coords=np.arange(1,23)
    x=[(a['values'][:,coords].astype(float)-center)/iqr for a in arrays]
    groups=[[values[label==i] for i in range(len(q))] for values,label in zip(x,labels)]
    coarse,mass=partition_labels(tokens,q,query['greedy'],explicit_count=2)
    point=resolution_estimates(x[0],labels[0],x[1],labels[1],q,coarse)
    rng=np.random.default_rng(protocol['uncertainty']['seeds']['resolution']+window['balanced_rank'])
    draws=bootstrap_cross_resolution(groups[0],groups[1],q,coarse,
                                    protocol['uncertainty']['conditional_bootstrap'],rng)
    ci={name:quantile(draws[:,i]) for i,name in enumerate(['full','coarse','loss','total'])}
    ci['loss_ratio']=quantile(draws[:,2]/draws[:,3]);ci['full_ratio']=quantile(draws[:,0]/draws[:,3])
    uncertain=ci['full'][0]<=0<=ci['full'][1]
    if not uncertain:ci['retention']=quantile(draws[:,1]/draws[:,0])
    references=[reference_jackknife(values,label,q) for values,label in zip(x,labels)]
    refs=[dict(value=r['value'],variance=r['variance'],SE=r['SE']) for r in references]
    curves=[]
    matrix=resolution_matrix=None
    # One cross matrix shared by all deterministic secondary partitions.
    from chronos_replication import stratum_matrix
    matrix=stratum_matrix(x[0],labels[0],x[1],labels[1],q)
    for count in protocol['secondary_partitions']['explicit_counts']:
        lab,covered=partition_labels(tokens,q,query['greedy'],explicit_count=count)
        m,w=coarsen_matrix(matrix,q,lab);value=between(m,w)
        curves.append(dict(kind='explicit_count',level=count,explicit_mass=covered,
            groups=len(w),coarse=value,full=point['full'],total=point['total'],
            retention=value/point['full'] if abs(point['full'])>1e-12 else None,
            denominator_uncertain=uncertain))
    for target in protocol['secondary_partitions']['retained_masses']:
        lab,covered=partition_labels(tokens,q,query['greedy'],retained_mass=target)
        m,w=coarsen_matrix(matrix,q,lab);value=between(m,w)
        curves.append(dict(kind='retained_mass',level=target,explicit_mass=covered,
            groups=len(w),coarse=value,full=point['full'],total=point['total'],
            retention=value/point['full'] if abs(point['full'])>1e-12 else None,
            denominator_uncertain=uncertain))
    greedy_value=float(arrays[0]['values'][labels[0]==int(np.flatnonzero(tokens==query['greedy'])[0]),0][0])
    impulse=context_impulse(context,window['lag'],32)
    tests=[];phi=float(window['lag1'])
    residual=np.flatnonzero(coarse==2)
    # Post-freeze outcome-blind secondary audit, explicitly logged in the run.
    # For G/A/residual, loss=q_R*B_within_R; this tests its exact equal-law null.
    if len(residual)>1:
        qr=q[residual]/q[residual].sum()
        residual_test=conditional_label_test([groups[0][i] for i in residual],
            [groups[1][i] for i in residual],qr,1999,
            np.random.default_rng(2026120680+window['balanced_rank']))
    else:
        residual_test=dict(p=1.,statistic=0.,permutations=0,
            conditioning='Residual has at most one token; no within-residual resolution loss possible.')
    residual_test.update(mass=float(q[residual].sum()),tokens=len(residual),
        scope='Outcome-blind secondary audit added after freeze; separate20-slot Holm family; does not change primary replication gate.')
    for law_index,law in enumerate(LAWS):
        transformed=[transform(a['values'],0,coords,greedy_value,iqr,phi,
                     impulse['impulse'],law,center=center) for a in arrays]
        g=[[v[label==i] for i in range(len(q))] for v,label in zip(transformed,labels)]
        result=conditional_label_test(g[0],g[1],q,1999,
            np.random.default_rng(protocol['uncertainty']['seeds']['law_tests']+100*window['balanced_rank']+law_index))
        tests.append(dict(law=law,**result))
    # An actual disjoint-half same-token diagnostic, never two invented N64 blocks.
    gi=int(np.flatnonzero(tokens==query['greedy'])[0]);n=len(groups[0][gi])//2
    null=conditional_label_test([groups[0][gi][:n],groups[0][gi][n:2*n]],
        [groups[1][gi][:n],groups[1][gi][n:2*n]],[.5,.5],1999,
        np.random.default_rng(2026120690+window['balanced_rank']))
    suffix=[(a['values'][:,1:32].astype(float)-center)/iqr for a in arrays]
    suffix_point=resolution_estimates(suffix[0],labels[0],suffix[1],labels[1],q,coarse)
    token_rows=[]
    with np.load(directory/'query.npz') as data:psel=data['p_sel'][0]
    for i,token in enumerate(tokens):
        value=float(arrays[0]['values'][labels[0]==i,0][0])
        token_rows.append(dict(token=int(token),q50=float(q[i]),p_sel=float(psel[token]),
            forced_value=value,J=value-greedy_value,J_over_IQR=(value-greedy_value)/iqr,
            coarse_label=int(coarse[i]),reference_paths_each_block=marker['N_per_block_token']))
    np.savez_compressed(destination/'conditional_MC_draws.npz',draws=draws)
    save_json(destination/'measurements.json',dict(status='complete',window=window,point=point,CI95=ci,
        retention_denominator_uncertain=uncertain,references=refs,curves=curves,
        law_tests=tests,four_law_IUT_p=max(t['p'] for t in tests),same_token_control=null,
        residual_raw_test=residual_test,
        same_token_control_count_each_half=n,full_suffix_secondary=suffix_point,tokens=token_rows,
        arp=dict(p=impulse['p'],spectral_radius=impulse['spectral_radius'],unstable=impulse['unstable']),
        elapsed_seconds=time.perf_counter()-start,reference_complete_sha256=sha(directory/'complete.json'),
        query_sha256=query['query_sha256'],protocol_sha256=sha(run/'protocol.json'),
        reference_scope='Two actually independent2xN64/token blocks; within-block U references independent of benchmark. Jackknife and finite-path bootstrap are conditional diagnostics, not exact truth or new model draws.',
        boundary='Do not infer equality from non-rejection, or use retention when full denominator is unresolved. Four numerical prescriptions are not all possible numeric explanations.'))


def main(args):
    run=Path(args.root).resolve();out=Path(args.output).resolve()
    if not (run/'collection_complete.json').exists():raise RuntimeError('Collection must be closed before review')
    if (out/'complete.json').exists():raise FileExistsError('Measurement output already finalized')
    out.mkdir(parents=True,exist_ok=True);windows_dir=out/'windows';windows_dir.mkdir(exist_ok=True)
    protocol=load(run/'protocol.json');completed=[]
    for w in protocol['windows']:
        if not (run/'reference'/w['window_id']/'complete.json').exists():continue
        destination=windows_dir/w['window_id']
        if not (destination/'complete.json').exists():
            pending=Path(tempfile.mkdtemp(prefix=w['window_id']+'.pending-',dir=windows_dir))
            measure_window(run,w,protocol,pending)
            files={p.name:sha(p) for p in pending.iterdir() if p.is_file()}
            save_json(pending/'complete.json',dict(status='complete',files=files))
            publish_directory(pending,destination)
        marker=load(destination/'complete.json')
        if any(sha(destination/name)!=digest for name,digest in marker['files'].items()):
            raise ValueError('Cached finalized window measurement changed')
        completed.append(dict(window_id=w['window_id'],complete_sha256=sha(destination/'complete.json')))
        print('MEASURED',w['dataset_id'],w['series_id'],flush=True)
    save_json(out/'complete.json',dict(status='complete',windows=completed,
        protocol_sha256=sha(run/'protocol.json'),collection_sha256=sha(run/'collection_complete.json'),
        created_utc=datetime.now(timezone.utc).isoformat(),analysis_source_sha256=sha(Path(__file__))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True)
    p.add_argument('--output',required=True);main(p.parse_args())
