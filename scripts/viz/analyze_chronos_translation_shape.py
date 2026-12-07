"""Bounded saved-path translation/shape sprint, no model loading or inference.

Run subcommands in order: inventory, microbenchmark, freeze, calibrate, analyze,
summarize. The frozen protocol and finalized checkpoints gate later stages.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'code/chronos_fpa'), str(ROOT/'scripts/viz')]
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from chronos_translation_shape import (distance_matrix, normalize, energies, crossfit,
    moment_diagnostics, flexible_features, ridge_fit, ridge_predict, ar_vectors)
from chronos_numerical_partitions import partition
from chronos_consequence_information import context_impulse
from analyze_chronos_specialization import references, read_reference, load, sha, save, csv, finalize
from results_io import publish_directory

P_ROOT = ROOT/'result/specialization_night_20261206T181706Z'
R_ROOT = ROOT/'result/replication_prospective_20261206'
COORDS = {'strict22': np.arange(1, 23), 'late8': np.arange(15, 23)}
POLICIES = ('prob_top', 'numeric_quantile', 'numeric_dp')
SEED = 2026120711


def now(): return datetime.now(timezone.utc).isoformat()


def checked(directory):
    marker=load(directory/'complete.json')
    if marker['status']!='complete' or any(sha(directory/name)!=digest for name,digest in marker['files'].items()):
        raise ValueError('Finalized offline checkpoint changed: '+str(directory))
    return marker


def check_time(root, closure=False):
    plan = load(root/'sprint_plan.json')
    end = plan['hard_deadline_utc'] if closure else plan['new_science_stop_utc']
    if datetime.now(timezone.utc) >= datetime.fromisoformat(end):
        raise RuntimeError('Frozen wall deadline reached')


def windows(cohort): return list(references(cohort, P_ROOT if cohort == 'P' else None))


def read(cohort, run, w):
    t, q, v, p, paths, context, receipt = read_reference(cohort, run, w)
    query = load(run/'reference'/w['window_id']/'query.json')
    g = int(np.flatnonzero(t == query['greedy'])[0])
    if (query['scope']['model_revision'] != 'bd6a4fde8403b8469acd0abd52852b29dbe61c7b'
            or query['scope']['policy'] != 'q50_valid_mask_T1_topk50_ties_topp1'):
        raise ValueError('Checkpoint/policy mismatch')
    with np.load(run/'reference'/w['window_id']/'query.npz') as data:
        rawq=np.asarray(data['q50_raw'],float); supported=np.flatnonzero(rawq>0)
        if not np.array_equal(supported,t) or not np.allclose(rawq[t]/rawq.sum(),q,atol=1e-12,rtol=1e-10):
            raise ValueError('Exact effective q50 support/weights mismatch')
    identities=[]
    for oid in receipt['object_ids']:
        m=load(run/'reference'/w['window_id']/'ensembles'/oid/'manifest.json')
        identity=m['identity'];meta=m['metadata'];identities.append(identity)
        if (identity['sample_count']!=paths.shape[1]*paths.shape[2]
                or not meta['complete_prefix_conditioning'] or meta['policy']!=query['scope']['policy']
                or np.sort(identity['forced_tokens']).tolist()!=np.repeat(t,paths.shape[2]).tolist()):
            raise ValueError('First-token/prefix/conditioning provenance mismatch')
    if len(set(i['seed'] for i in identities))!=2 or {i['label'] for i in identities}!={'reference_block0','reference_block1'}:
        raise ValueError('Distinct complete reference blocks required')
    labels = {p: partition(p, t, q, v, 9, greedy=int(t[g])) for p in POLICIES}
    return t, q, v, paths, context, g, labels, receipt


def inventory(root):
    out = root/'inventory'; out.mkdir(exist_ok=False); rows = []; splits = []
    for cohort in ('P', 'R'):
        for run, w in windows(cohort):
            check_time(root); start = time.perf_counter()
            try:
                t, q, v, paths, context, g, labels, receipt = read(cohort, run, w)
                qi = np.subtract(*np.quantile(context, [.75, .25]))
                if not np.isclose(qi, w['context_iqr'], rtol=1e-10, atol=1e-12):
                    raise ValueError('Stored context IQR mismatch')
                n = paths.shape[2]
                row = dict(cohort=cohort, window_id=w['window_id'], dataset_id=w['dataset_id'],
                    series_id=w['series_id'], status='verified', tokens=len(q), N=n, paths=receipt['paths'],
                    context_iqr=w['context_iqr'], recomputed_iqr=float(qi), q_sum=float(q.sum()),
                    greedy=int(t[g]), greedy_q=float(q[g]), reference_complete_sha256=receipt['reference_complete_sha256'],
                    object_ids=';'.join(receipt['object_ids']), root=run.relative_to(ROOT).as_posix(),
                    elapsed=time.perf_counter()-start)
                rows.append(row)
                for direction in (0, 1):
                    splits.append(dict(cohort=cohort, window_id=w['window_id'], direction=direction,
                        train_block=direction, evaluation_block=1-direction,
                        train_object=receipt['object_ids'][0] if False else 'identity label reference_block'+str(direction),
                        evaluation_object='identity label reference_block'+str(1-direction), N=n,
                        convention='same evaluation block U: n(n-1) self-token, n^2 inter-token; directions averaged within source',
                        matched_control_N=n//2, control='A first/second halves learn, B first/second halves evaluate; reverse blocks',
                        raw_metadata_hash=receipt['reference_complete_sha256']))
                print('VERIFIED', cohort, w['series_id'], n, flush=True)
            except Exception as exc:
                rows.append(dict(cohort=cohort, window_id=w['window_id'], dataset_id=w['dataset_id'],
                    series_id=w['series_id'], status='unavailable', reason=str(exc)))
    csv(out/'input_inventory.csv', rows); csv(out/'block_split_manifest.csv', splits)
    good = [r for r in rows if r['status'] == 'verified']
    p = {(r['dataset_id'], r['series_id']) for r in good if r['cohort'] == 'P'}
    r = {(r['dataset_id'], r['series_id']) for r in good if r['cohort'] == 'R'}
    save(out/'summary.json', dict(created_utc=now(), verified=len(good), unavailable=len(rows)-len(good),
        paths=sum(r['paths'] for r in good), source_overlap_P_R=sorted(p&r),
        whole_support_available=all(r['tokens'] == 50 for r in good),
        classification='All new shape analyses retrospective; P prospective label applies only to original resolution collection'))
    finalize(out)


def microbenchmark(root):
    check_time(root); results = []
    rng = np.random.default_rng(SEED)
    for n in (16, 32, 64):
        q = np.arange(1, 51, dtype=float); q /= q.sum(); t = np.arange(50)
        labs = {p: partition(p, t, q, t.astype(float), 9, greedy=49) for p in POLICIES}
        x = ar_vectors(rng, (2, 50, n, 22))
        for rep in range(3):
            start = time.perf_counter()
            result, _, _ = crossfit(x, q, 49, labs)
            moment_diagnostics(x, q, 49)
            results.append(dict(N=n, repetition=rep, seconds=time.perf_counter()-start,
                                diagnostic_B=result['B'], synthetic_only=True))
    csv(root/'microbenchmark.csv', results)
    save(root/'microbenchmark.json', dict(created_utc=now(), results=results,
        peak_pair_distance_chunk_bytes=4*64*50*64*8,
        note='Synthetic data only, before new real effects; no SciPy/dependency changes'))
    print(json.dumps(results), flush=True)


def freeze(root):
    if (root/'analysis_protocol.json').exists(): raise FileExistsError('Protocol already frozen')
    inv = load(root/'inventory/summary.json'); bench = load(root/'microbenchmark.json')
    # Fixed after timing ONLY: no new empirical contrast is computed by inventory.
    times = {n: np.median([r['seconds'] for r in bench['results'] if r['N'] == n]) for n in (16, 32, 64)}
    # Main exact q50 null simulations, two full blocks and both correlated directions.
    # Reserve ample budget for alternative controls, analysis, tests and closure.
    reps = 399 if times[32] < .6 else 199 if times[32] < 1.5 else 99
    protocol = dict(schema='chronos_translation_shape_v1', frozen_utc=now(),
        inventory_sha256=sha(root/'inventory/complete.json'), microbenchmark_sha256=sha(root/'microbenchmark.json'),
        cohorts=dict(primary='P12, 12 original series, 4 fixed datasets; retrospective shape test',
                     secondary='R20, development for fixed flexible translation and secondary shape characterization'),
        exclusions='Only unavailable/corrupt/incomplete blocks or IQR<=1e-12; no effect-based exclusion. Keep London T000624.',
        supports={k: v.tolist() for k, v in COORDS.items()},
        scale='same context IQR per window, context[-1] common origin; forced coordinate 0 excluded',
        estimator='Mii=sum(rho distinct evaluation paths)/n(n-1); Mij=mean all independent token-pairs; B=qMq-q diag M; EDij=2Mij-Mii-Mjj',
        split='learn centers on A, evaluate B with U diagonal, reverse, average within source; never cross mutually centered blocks',
        raw='recompute U on identical evaluation paths and sizes; historical independent cross01 retained separately for parity',
        flexible=dict(features=['J','J*lag1','J*seasonal_context_correlation','J*log1p(diff_std/IQR)','J*trend_IQR','J*abs(J)'],
            family='multioutput ridge, no intercept, training-only weighted RMS column scaling', ridge=.01,
            training='all R20 two-block means, q weighting and equal dataset/source weights',
            evaluation='P12 only, assert no original-series or context-hash overlap; R20 grouped leave-one-source-out secondary',
            zero_jump='all features zero, predicted shift zero', comparison='same P branches/windows/evaluation paths for unchanged, AR, flexible and cross-block centers'),
        partitions=dict(K=9, policies=list(POLICIES), labels='original q50 and decoded values only; freeze before transforms; center each token before mixing'),
        diagnostics=dict(mean='q-weighted horizon displacement RMSE and signed independent-block mean-squared errors',
            dispersion='q-weighted |sd_i-sd_g| and independent-block product of variance differences',
            covariance='q-weighted Frobenius inner product of independent covariance contrasts /d^2; lags1,4,8; signed values retained',
            standardization='train-only sample sd, floor0.01 IQR; sensitivity floors0.005 and0.02; full-pipeline common-shape simulation'),
        calibration=dict(seed=SEED, main_reps=reps, R_reps=max(99, reps//2),
            families=['Gaussian AR1 rho0.7 with fitted common marginal scales',
                      'fitted pooled within-token/block centered residual vectors, variance corrected sqrt(n/(n-1))',
                      'fitted pooled two-block greedy residual vectors, within-block centered, variance corrected'],
            support='exact window q50, N, labels, horizons; independent FULL vector draws, centers reestimated every repetition',
            empirical_limitation='fitted-null bootstrap, not exact test; nuisance fitted from the same saved panel, no independent nuisance block; greedy small empirical law sensitivity reported',
            directions='two directions averaged in each simulation, preserving their dependence',
            denominator='each real window raw-U T, fixed common denominator for real/null/partitions, not simulation-specific denominator',
            standardization='same train-only centering and sd estimation every replicate',
            quantiles=[.025,.5,.95,.975], quantile_precision='order-statistic Monte Carlo rank interval using binomial normal approximation, report actual values/rank width',
            same_token='disjoint half-block train/eval pseudo-token pair, N/2; matched real full-support N/2 also recomputed; pair control not called full-support null'),
        simulations=dict(alternative_reps=199, validation_null_reps=199,
            scale_amplitudes=[.25,.5], covariance_amplitudes=[.3,.6], shape_amplitudes=[.5,1.],
            scale='exp(amplitude*f_i), f_i is centered weighted numeric rank in [-1,1]',
            covariance='rho_i=0.7-amplitude*(f_i+1)/2; exact unit marginal variances',
            shape='Gaussian vs standardized Student t5 mixture with token-dependent mixture probability amplitude*(f_i+1)/2; same first two moments',
            scope='known Gaussian/common t-mixture model scenarios only; no real-law Type I guarantee'),
        aggregation='one unit/original series; means within dataset then equal datasets; directions/halves stay within source; source bootstrap within datasets separate from conditional fitted-null simulation',
        sensitivity='leave every original series; leave each dataset including Traffic; near-null and contradictory windows retained',
        verdict='No justified practical threshold set. Discernible descriptive residual only when real full-support score exceeds both fitted pooled and greedy 97.5% null thresholds; Gaussian alone insufficient. Panel calibration independent per window, dataset-balanced; no confirmatory population claim. Otherwise indeterminate, not absence.',
        residual_retention='Only display residual retention when full residual clears both empirical null thresholds; compare grouped excess to its own pipeline null before claiming retained structure; absolute losses/T always reported',
        sga='<=1800s, exact window identity + same natural forecast + MASE + compatible SGA; fixed raw numeric_quantile K9 B_G/T; no overlap closes arm',
        no_model=True, no_new_paths=True, no_dependency_change=True)
    save(root/'analysis_protocol.json', protocol)
    print('FROZEN', protocol['frozen_utc'], 'main simulations', reps, 'timing', times, flush=True)


def simulation_statistics(x, q, greedy, labels):
    """Complete pipeline for both fixed supports, with nuisance refitting."""
    result = {}
    for support, coords in COORDS.items():
        z = x[..., coords-1]
        center = crossfit(z, q, greedy, labels)[0]
        std = crossfit(z, q, greedy, labels, standardize=True)[0]
        moments = moment_diagnostics(z, q, greedy)[0]
        for key, value in center.items(): result[support+'_center_'+key] = value
        for key, value in std.items(): result[support+'_standard_'+key] = value
        for key, value in moments.items(): result[support+'_'+key] = value
    return result


def null_draw(rng, family, z, q, greedy):
    """Fit common residual law and independently draw full vectors for all tokens.

    Fitted empirical laws use existing within-block centered vectors. A finite
    pool bootstrap is not an exact null test and cannot create new model draws.
    """
    n = z.shape[2]; residuals = z-z.mean(2, keepdims=True)
    if family == 'gaussian':
        var = z.var(2, ddof=1).mean(0)
        sd = np.sqrt(q@var)
        return ar_vectors(rng, z.shape, rho=.7, scale=sd[None, None, None, :])
    pool = residuals[:, greedy].reshape(-1, z.shape[-1]) if family == 'greedy' else residuals.reshape(-1, z.shape[-1])
    pool = pool*np.sqrt(n/(n-1))
    return pool[rng.integers(len(pool), size=z.shape[:-1])]


def calibrate(root, cohort):
    protocol = load(root/'analysis_protocol.json'); check_time(root)
    out = root/('calibration_'+cohort); out.mkdir(exist_ok=True)
    if (out/'complete.json').exists():checked(out);return
    # Secondary R deliberately receives one conservative pooled-law sensitivity.
    # Decision is budget-based, before empirical effects, preserved in amendment.
    amendment = root/'secondary_budget_amendment.json'
    if not amendment.exists():
        save(amendment, dict(created_utc=now(), reason='N64 complete-pipeline forecast and priority P12; reduce optional R calibration before real effects',
            original_R_reps=protocol['calibration']['R_reps'], actual_R_reps=99,
            R_families=['pooled'], P_reps=protocol['calibration']['main_reps'], P_families=['gaussian','pooled','greedy'],
            R_standardization_calibrated=True, no_selection_on_effects=True))
    repeats = protocol['calibration']['main_reps'] if cohort == 'P' else 99
    families = ('gaussian', 'pooled', 'greedy') if cohort == 'P' else ('pooled',)
    receipts = []
    for wi, (run, w) in enumerate(windows(cohort)):
        check_time(root)
        t, q, v, paths, context, g, labs, receipt = read(cohort, run, w)
        z = normalize(paths, context, w['context_iqr'], COORDS['strict22'])
        for fi, family in enumerate(families):
            destination = out/(w['window_id']+'_'+family)
            if (destination/'complete.json').exists():
                receipts.append(dict(window_id=w['window_id'],family=family,status='reused_complete'));continue
            pending = Path(tempfile.mkdtemp(prefix='.pending-', dir=out)); start=time.perf_counter()
            seed = SEED+100000*(1 if cohort == 'P' else 2)+wi*100+fi
            rng = np.random.default_rng(seed); rows=[]
            for rep in range(repeats):
                check_time(root)
                draw = null_draw(rng, family, z, q, g)
                rows.append(dict(repetition=rep, **simulation_statistics(draw, q, g, labs)))
                if (rep+1)%50 == 0:
                    csv(pending/'null_draws.partial.csv', rows)
                    print('NULL', cohort, w['series_id'], family, rep+1, round(time.perf_counter()-start,1), flush=True)
            csv(pending/'null_draws.csv', rows)
            (pending/'null_draws.partial.csv').unlink(missing_ok=True)
            save(pending/'receipt.json', dict(status='complete', cohort=cohort, window_id=w['window_id'],
                dataset_id=w['dataset_id'],series_id=w['series_id'],family=family,repeats=len(rows),seed=seed,
                N=z.shape[2], tokens=len(q), elapsed_seconds=time.perf_counter()-start,created_utc=now(),
                protocol_sha256=sha(root/'analysis_protocol.json'),reference_complete_sha256=receipt['reference_complete_sha256'],
                nuisance='same saved blocks; fitted-null approximation, not exact test; within-block empirical residuals variance corrected',
                denominator='null energy in context-IQR units; later divide by fixed observed raw-U total'))
            finalize(pending);publish_directory(pending,destination)
            receipts.append(dict(window_id=w['window_id'],family=family,status='complete'))
            print('FINALIZED_NULL', cohort, w['series_id'], family, flush=True)
    save(out/'summary.json',dict(created_utc=now(),families=list(families),repeats=repeats,receipts=receipts))
    finalize(out)


def calibrate_standard(root,cohort):
    """Common shape up to token/horizon location-scale, including floor effects.

    The main calibration's studentization is the homoscedastic special case.
    This sensitivity reinstates the observed fitted token-specific scales and
    reestimates sample sd at EVERY simulated fit. It is still a fitted null.
    """
    check_time(root);out=root/('standard_null_'+cohort);out.mkdir(exist_ok=True)
    if (out/'complete.json').exists():checked(out);return
    families=('pooled','greedy') if cohort=='P' else ('pooled',);repeats=199 if cohort=='P' else 99
    for wi,(run,w) in enumerate(windows(cohort)):
        t,q,v,paths,context,g,labs,receipt=read(cohort,run,w)
        z=normalize(paths,context,w['context_iqr'],COORDS['strict22'])
        sig=np.sqrt(z.var(2,ddof=1).mean(0))
        residual=z-z.mean(2,keepdims=True)
        for fi,family in enumerate(families):
            destination=out/(w['window_id']+'_'+family)
            if (destination/'complete.json').exists():continue
            pending=Path(tempfile.mkdtemp(prefix='.pending-',dir=out));rows=[];start=time.perf_counter()
            seed=SEED+500000+(0 if cohort=='P' else 100000)+100*wi+fi;rng=np.random.default_rng(seed)
            pool=residual[:,g].reshape(-1,22) if family=='greedy' else residual.reshape(-1,22)
            common_sd=pool.std(0)*np.sqrt(z.shape[2]/(z.shape[2]-1))
            multiplier=np.divide(sig,common_sd[None,:],out=np.zeros_like(sig),where=common_sd[None,:]>1e-12)
            for rep in range(repeats):
                check_time(root);x=null_draw(rng,family,z,q,g)*multiplier[None,:,None,:]
                values={}
                for support,coords in COORDS.items():
                    s=crossfit(x[...,coords-1],q,g,labs,standardize=True)[0]
                    values.update({support+'_standard_'+k:v for k,v in s.items()})
                rows.append(dict(repetition=rep,**values))
            csv(pending/'null_draws.csv',rows)
            save(pending/'receipt.json',dict(cohort=cohort,window_id=w['window_id'],family=family,N=z.shape[2],
                repeats=repeats,seed=seed,seconds=time.perf_counter()-start,created_utc=now(),
                fitted_token_scales=True,common_shape='whole residual-vector empirical common law, token-specific fitted marginal scale',
                floor=.01,degenerate_common_coordinates=int(np.sum(common_sd<=1e-12)),
                note='Fitted-null bootstrap, same saved data for nuisance, not an exact test'))
            finalize(pending);publish_directory(pending,destination)
            print('FINALIZED_STANDARD_NULL',cohort,w['series_id'],family,flush=True)
    finalize(out)


def power(root):
    """Known-model Type I and graded alternatives, first prospectively listed P source.

    Selection uses protocol order, never observed effect strength. Null calibration
    and validation RNG scopes are disjoint. Power is conditional on this scenario.
    """
    check_time(root); protocol=load(root/'analysis_protocol.json'); out=root/'synthetic_power'
    if out.exists():raise FileExistsError(out)
    pending=Path(str(out)+'.pending');pending.mkdir()
    run,w=windows('P')[0];t,q,v,paths,context,g,labs,_=read('P',run,w)
    z=normalize(paths,context,w['context_iqr'],COORDS['strict22']);sd=np.sqrt(q@z.var(2,ddof=1).mean(0))
    order=np.argsort(np.argsort(v,kind='stable'),kind='stable');f=2*order/(len(q)-1)-1.
    f=f-f@q;f/=max(abs(f));rng=np.random.default_rng(SEED+900000)
    scenarios=[('validation_null',0.)]+[('scale',a) for a in [.25,.5]]+[
        ('covariance',a) for a in [.3,.6]]+[('shape_t5',a) for a in [.5,1.]]
    receipts=[]
    for family,amplitude in scenarios:
        rows=[];start=time.perf_counter()
        for rep in range(protocol['simulations']['alternative_reps']):
            check_time(root)
            rho=.7-amplitude*(f+1)/2 if family=='covariance' else .7
            x=ar_vectors(rng,z.shape,rho=rho)
            if family=='scale':x*=np.exp(amplitude*f)[None,:,None,None]
            if family=='shape_t5':
                # Common random radial multiplier per vector gives multivariate
                # t5 with exactly the same population covariance as Gaussian.
                use=rng.random(z.shape[:-1])<(amplitude*(f+1)/2)[None,:,None]
                radial=np.sqrt(3/rng.chisquare(5,size=z.shape[:-1]))
                x*=np.where(use,radial,1.)[...,None]
            x*=sd[None,None,None,:]
            # A large KNOWN vector translation, erased by honest centering.
            shift=((v-v[g])/w['context_iqr'])[:,None]*np.exp(-np.arange(1,23)/8)[None,:]
            x+=shift[None,:,None,:]
            rows.append(dict(repetition=rep,**simulation_statistics(x,q,g,labs)))
            if (rep+1)%50==0:
                csv(pending/(family+'_'+str(amplitude)+'.partial.csv'),rows)
                print('SYNTHETIC',family,amplitude,rep+1,flush=True)
        name=family+'_'+str(amplitude)
        csv(pending/(name+'.csv'),rows);(pending/(name+'.partial.csv')).unlink(missing_ok=True)
        receipts.append(dict(family=family,amplitude=amplitude,repeats=len(rows),seconds=time.perf_counter()-start))
    save(pending/'receipt.json',dict(created_utc=now(),window_id=w['window_id'],N=z.shape[2],seed=SEED+900000,
        scenarios=receipts,known_marginal_variance='AR1 stationary covariance; t5 multiplier sqrt(3/chi2_5) has E R^2=1',
        scope='Type I and power only within these fixed common-law models, not real-law guarantee'))
    finalize(pending);publish_directory(pending,out)


def context_features(context, w):
    lag=int(w['lag']);c=np.asarray(context,float)
    seasonal=float(np.corrcoef(c[:-lag],c[lag:])[0,1])
    if not np.isfinite(seasonal): seasonal=0.
    return [w['lag1'],seasonal,w['diff_std_iqr'],w['trend_iqr']]


def training_data():
    data=[]
    for run,w in windows('R'):
        t,q,v,paths,context,g,labs,receipt=read('R',run,w)
        z=normalize(paths,context,w['context_iqr'],COORDS['strict22'])
        mu=z.mean(2).mean(0);response=mu-mu[g]
        feature=flexible_features((v-v[g])/w['context_iqr'],context_features(context,w))
        data.append(dict(w=w,features=feature,response=response,q=q,
                         source=w['dataset_id']+'/'+w['series_id']))
    return data


def fit_flexible(data, excluded=()):
    data=[d for d in data if d['source'] not in excluded]
    datasets=sorted(set(d['w']['dataset_id'] for d in data));counts={ds:sum(d['w']['dataset_id']==ds for d in data) for ds in datasets}
    f=np.concatenate([d['features'] for d in data]);y=np.concatenate([d['response'] for d in data])
    weights=np.concatenate([d['q']/len(datasets)/counts[d['w']['dataset_id']] for d in data])
    ids=np.concatenate([[d['source']]*len(d['q']) for d in data])
    return ridge_fit(f,y,weights,ids,excluded_sources=excluded,ridge=.01)


def matched_pair_control(z,q,g,labs):
    """Disjoint pseudo-token pairs from each original token, never full-q null.

    A[:half], A[half:] learn two independent centers. B corresponding halves
    evaluate the two pseudo-laws; reverse. Real contrasts recomputed at N/2.
    """
    n=z.shape[2];half=n//2
    if n%2 or half<2:raise ValueError('Even blocks with at least four paths required')
    controls=[];real=[]
    for b in (0,1):
        for i in range(len(q)):
            train=np.stack((z[b,i,:half],z[b,i,half:]))
            evaluate=np.stack((z[1-b,i,:half],z[1-b,i,half:]))
            y=evaluate-train.mean(1)[:,None,:]
            m=distance_matrix(y)
            controls.append(dict(direction=b,token_index=i,N=half,
                ED=2*m[0,1]-m[0,0]-m[1,1],
                raw_ED=2*np.linalg.norm(evaluate[0,:,None]-evaluate[1,None,:],axis=-1).mean()/np.sqrt(z.shape[-1])
                    -distance_matrix(evaluate)[0,0]-distance_matrix(evaluate)[1,1],
                q=q[i],scope='same-token pair only, not full-support null'))
    for h in (0,1):
        x=z[:,:,h*half:(h+1)*half]
        raw_m=(distance_matrix(x[0])+distance_matrix(x[1]))/2
        raw=energies(raw_m,q,g,labs);cen=crossfit(x,q,g,labs)[0]
        real.append(dict(half=h,N=half,**{'raw_'+k:v for k,v in raw.items()},
                         **{'center_'+k:v for k,v in cen.items()}))
    return controls,real


def validate_parity(root,suffix=''):
    """Numerical/source verification only; no new centered effects inspected."""
    rows=[];start=time.perf_counter()
    for cohort in ('P','R'):
        for run,w in windows(cohort):
            check_time(root);t,q,v,paths,context,g,labs,receipt=read(cohort,run,w)
            for support,coords in COORDS.items():
                z=normalize(paths,context,w['context_iqr'],coords)
                histdir=P_ROOT/('prospective_analysis_v1' if cohort=='P' else 'development_v2')/'contexts'/(cohort+'_'+w['window_id'])/'matrices'
                for which in ('cross01','U0','U1'):
                    result=distance_matrix(z[0],z[1]) if which=='cross01' else distance_matrix(z[int(which[-1])])
                    p=histdir/(support+'_'+which+'.npz')
                    with np.load(p) as data:expected=data['matrix']
                    error=float(np.max(abs(result-expected)))
                    rows.append(dict(cohort=cohort,window_id=w['window_id'],series_id=w['series_id'],
                        support=support,estimator=which,max_abs_error=error,pass_tolerance=error<=1e-8,
                        reference_sha256=receipt['reference_complete_sha256'],matrix_sha256=sha(p)))
    csv(root/('raw_historical_parity'+suffix+'.csv'),rows)
    save(root/('raw_historical_parity'+suffix+'.json'),dict(created_utc=now(),comparisons=len(rows),seconds=time.perf_counter()-start,
        all_passed=all(r['pass_tolerance'] for r in rows),max_abs_error=max(r['max_abs_error'] for r in rows),
        strengthened_input_checks='effective raw q50 support/normalization; two distinct block seeds/labels; forced-token allocation; complete-prefix metadata; checkpoint; context checksums and IQR; raw array/metadata checksums'))
    if not all(r['pass_tolerance'] for r in rows):raise AssertionError('Optimized geometry differs from literal historical reference')
    print('RAW_PARITY_PASS',len(rows),max(r['max_abs_error'] for r in rows),flush=True)


def validate_triangular_parity(root):return validate_parity(root,'_triangular')


def analyze(root,cohort):
    check_time(root)
    if not (root/'calibration_P/complete.json').exists():
        raise RuntimeError('Primary full-support calibration must complete before new empirical effects')
    checked(root/'calibration_P')
    if cohort=='R' and not(root/'calibration_R/complete.json').exists():
        raise RuntimeError('Secondary fitted-null calibration must complete first')
    out=root/('analysis_'+cohort);out.mkdir(exist_ok=True)
    if (out/'complete.json').exists():checked(out);return
    train=training_data();model=fit_flexible(train)
    pkeys={(w['dataset_id']+'/'+w['series_id'],w['context_sha256']) for _,w in windows('P')}
    if ({d['source'] for d in train}&{p[0] for p in pkeys}
            or {d['w']['context_sha256'] for d in train}&{p[1] for p in pkeys}):
        raise ValueError('P evaluation overlaps R training')
    np.savez_compressed(out/'flexible_R20_model.npz',beta=model['beta'],scale=model['scale'])
    save(out/'flexible_model.json',dict(ridge=model['ridge'],training_sources=model['training_sources'].tolist(),
        features=load(root/'analysis_protocol.json')['flexible']['features'],
        P_evaluation='out-of-source; all R training only',R_evaluation='leave one original series out; no P used to fit',
        no_intercept=True,zero_J_prediction_zero=True))
    for run,w in windows(cohort):
        check_time(root);destination=out/w['window_id']
        if (destination/'complete.json').exists():continue
        pending=Path(tempfile.mkdtemp(prefix='.pending-',dir=out));start=time.perf_counter()
        t,q,v,paths,context,g,labs,receipt=read(cohort,run,w)
        source=w['dataset_id']+'/'+w['series_id']
        selected_model=model if cohort=='P' else fit_flexible(train,[source])
        features=flexible_features((v-v[g])/w['context_iqr'],context_features(context,w))
        flex=ridge_predict(selected_model,features)
        impulse=context_impulse(context,w['lag'],32)
        jump=(v-v[g])/w['context_iqr']
        zfull=normalize(paths,context,w['context_iqr'],COORDS['strict22'])
        base=dict(cohort=cohort,window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'])
        rows=[];profiles=[];parts=[];moments=[];controlrows=[];matched=[];tokenrows=[];floorrows=[];parity=[]
        np.savez_compressed(pending/'weights_labels.npz',tokens=t,q=q,decoded_values=v,
            context_iqr=w['context_iqr'],greedy=t[g],jump_IQR=jump,**labs)
        for support,coords in COORDS.items():
            z=zfull[...,coords-1];d=z.shape[-1];delta=z.mean(2)-z[:,g:g+1].mean(2)
            pred={'unchanged':np.zeros((len(q),d)),
                  'AR':jump[:,None]*impulse['impulse'][coords][None,:],
                  'flexible':flex[:,coords-1]}
            matrices_by={};direction_stats={}
            raw_total=None
            for method in ('unchanged','AR','flexible','centered','standardized'):
                matrices=[];mean_squared=[];stats=[]
                for train_block in (0,1):
                    evaluation=1-train_block
                    if method in pred:
                        shift=pred[method];y=z[evaluation]-shift[:,None,:]
                        error=delta[evaluation]-shift
                    else:
                        mean=z[train_block].mean(1);sd=z[train_block].std(1,ddof=1)
                        y=z[evaluation]-mean[:,None,:]
                        if method=='standardized':y/=np.maximum(sd,.01)[:,None,:]
                        error=delta[evaluation]-delta[train_block]
                    m=distance_matrix(y);stat=energies(m,q,g,labs)
                    matrices.append(m);stats.append(stat)
                    if method!='standardized':
                        mean_squared.append(float(np.einsum('k,kh->',q,error**2)/d))
                        for hi,h in enumerate(coords):
                            profiles.append(dict(base,support=support,method=method,direction=train_block,horizon=int(h),
                                mean_error_squared=float(q@(error[:,hi]**2)),
                                mean_error_absolute=float(q@abs(error[:,hi])),
                                signed_observed_response=float(q@delta[evaluation,:,hi]),
                                signed_predicted_response=float(q@(pred[method][:,hi] if method in pred else delta[train_block,:,hi]))))
                    np.savez_compressed(pending/(support+'_'+method+'_U'+str(evaluation)+'.npz'),
                        matrix=m,tokens=t,q=q,decoded_values=v,coordinates=coords,N=z.shape[2],
                        estimator='within evaluation block U; train other block' if method in ('centered','standardized') else 'within evaluation block U',
                        **labs)
                values={key:np.mean([s[key] for s in stats]) for key in stats[0]}
                if method=='unchanged':raw_total=values['T']
                mse=float(np.mean(mean_squared)) if mean_squared else np.nan
                # Valid independent-block correction only for a predictor fixed
                # independently of this held-out source, never mutual centers.
                corrected=float(np.einsum('k,kh,kh->',q,delta[0]-pred[method],delta[1]-pred[method])/d) if method in pred else np.nan
                rows.append(dict(base,support=support,method=method,N=z.shape[2],context_iqr=w['context_iqr'],
                    **values,B_over_Traw=values['B']/raw_total,greedy_ED_over_Traw=values['greedy_ED']/raw_total,
                    B_over_Town=values['B']/values['T'] if values['T']>1e-14 else np.nan,
                    mean_response_MSE=mse,mean_response_RMSE=np.sqrt(mse),
                    independent_block_mean_MSE=corrected,
                    independent_block_mean_RMSE=np.sqrt(corrected) if corrected>=0 else np.nan,
                    B_direction0=stats[0]['B'],B_direction1=stats[1]['B'],
                    greedy_ED_direction0=stats[0]['greedy_ED'],greedy_ED_direction1=stats[1]['greedy_ED']))
                if method in ('unchanged','centered','standardized'):
                    for policy in POLICIES:
                        group=values['B_'+policy]
                        parts.append(dict(base,support=support,method=method,policy=policy,K=9,N=z.shape[2],
                            B_full=values['B'],B_group=group,Traw=raw_total,Town=values['T'],
                            full_over_Traw=values['B']/raw_total,group_over_Traw=group/raw_total,
                            loss_over_Traw=(values['B']-group)/raw_total,
                            full_over_Town=values['B']/values['T'] if values['T']>1e-14 else np.nan,
                            group_over_Town=group/values['T'] if values['T']>1e-14 else np.nan,
                            loss_over_Town=(values['B']-group)/values['T'] if values['T']>1e-14 else np.nan,
                            residual_retention=np.nan,retention_requires_calibration=True))
                matrices_by[method]=matrices;direction_stats[method]=stats
            # Historical cross01 parity is a separate estimator, not a centered
            # cross-product of mutually dependent nuisance-transformed blocks.
            cross=distance_matrix(z[0],z[1]);histdir=P_ROOT/('prospective_analysis_v1' if cohort=='P' else 'development_v2')/'contexts'/(cohort+'_'+w['window_id'])/'matrices'
            cached=histdir/(support+'_cross01.npz')
            if cached.exists():
                with np.load(cached) as f:historical=f['matrix']
                error=float(np.max(abs(cross-historical)))
                if error>1e-8:raise ValueError('Raw historical same-estimator parity failed')
                parity.append(dict(base,support=support,estimator='independent_cross01',max_abs_error=error,
                    historical_path=cached.relative_to(ROOT).as_posix(),historical_sha256=sha(cached),**energies(cross,q,g,labs)))
            else:raise FileNotFoundError('Historical parity matrix missing: '+str(cached))
            np.savez_compressed(pending/(support+'_historical_cross01.npz'),matrix=cross,tokens=t,q=q,coordinates=coords)
            md,arrays=moment_diagnostics(z,q,g);moments.append(dict(base,support=support,**md))
            np.savez_compressed(pending/(support+'_dispersion_covariance.npz'),tokens=t,q=q,coordinates=coords,**arrays)
            controls,real=matched_pair_control(z,q,g,labs)
            controlrows.extend(dict(base,support=support,token=int(t[c['token_index']]),**c) for c in controls)
            matched.extend(dict(base,support=support,**r) for r in real)
            for floor in (.005,.01,.02):
                s=crossfit(z,q,g,labs,standardize=True,floor=floor)[0]
                floorrows.append(dict(base,support=support,floor_IQR=floor,
                    clamped_coordinate_fraction=float(np.mean(z.std(2,ddof=1)<floor)),**s))
            cov=arrays['covariance'];var=arrays['variance']
            for i,token in enumerate(t):
                e=[2*m[i,g]-m[i,i]-m[g,g] for m in matrices_by['centered']]
                tokenrows.append(dict(base,support=support,token=int(token),q=q[i],J_IQR=jump[i],
                    centered_ED_direction0=e[0],centered_ED_direction1=e[1],
                    q_centered_ED_direction0=q[i]*e[0],q_centered_ED_direction1=q[i]*e[1],
                    centered_B_contribution_direction0=q[i]*(matrices_by['centered'][0][i]@q-matrices_by['centered'][0][i,i]),
                    centered_B_contribution_direction1=q[i]*(matrices_by['centered'][1][i]@q-matrices_by['centered'][1][i,i]),
                    sd_block0=float(np.sqrt(var[0,i]).mean()),sd_block1=float(np.sqrt(var[1,i]).mean()),
                    q_within_variance_block0=float(q[i]*var[0,i].mean()),q_within_variance_block1=float(q[i]*var[1,i].mean()),
                    q_variance_difference_vs_g_block0=float(q[i]*(var[0,i]-var[0,g]).mean()),
                    q_variance_difference_vs_g_block1=float(q[i]*(var[1,i]-var[1,g]).mean()),
                    conditional_mean_block_RMSE=float(np.sqrt(np.mean((z[0,i].mean(0)-z[1,i].mean(0))**2))),
                    maximum_abs_path_IQR=float(abs(z[:,i]).max()),minimum_path=float(paths[:,i].min()),maximum_path=float(paths[:,i].max())))
            np.savez_compressed(pending/(support+'_mean_profiles.npz'),tokens=t,q=q,coordinates=coords,
                observed_conditional_mean=z.mean(2),AR_shift=pred['AR'],flexible_shift=pred['flexible'],
                greedy_index=g,context_iqr=w['context_iqr'])
        for filename,data in [('methods',rows),('mean_error_profiles',profiles),('partitions',parts),
                              ('moment_diagnostics',moments),('same_token_pair_controls',controlrows),
                              ('matched_half_size_real',matched),('token_diagnostics',tokenrows),
                              ('standardization_floor_sensitivity',floorrows),('historical_parity',parity)]:
            csv(pending/(filename+'.csv'),data)
        save(pending/'receipt.json',dict(base,created_utc=now(),elapsed_seconds=time.perf_counter()-start,
            context_iqr=w['context_iqr'],N=paths.shape[2],reference=receipt,AR=context_impulse(context,w['lag'],32),
            flex_training_sources=selected_model['training_sources'].tolist(),protocol_sha256=sha(root/'analysis_protocol.json')))
        finalize(pending);publish_directory(pending,destination)
        print('FINALIZED_ANALYSIS',cohort,w['series_id'],round(time.perf_counter()-start,1),flush=True)
    finalize(out)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', required=True, type=Path)
    p.add_argument('stage', choices=['inventory', 'microbenchmark', 'freeze', 'validate_parity','validate_triangular_parity','calibrate_P', 'calibrate_R', 'power','standard_P','standard_R','analyze_P','analyze_R'])
    a = p.parse_args()
    if a.stage.startswith('calibrate_'):calibrate(a.root.resolve(),a.stage[-1])
    elif a.stage.startswith('analyze_'):analyze(a.root.resolve(),a.stage[-1])
    elif a.stage.startswith('standard_'):calibrate_standard(a.root.resolve(),a.stage[-1])
    else:globals()[a.stage](a.root.resolve())
