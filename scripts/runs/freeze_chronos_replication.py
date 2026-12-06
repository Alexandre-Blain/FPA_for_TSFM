"""Pre-outcome scientific/runtime freeze after historical and synthetic development."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib
import gzip
import json
from pathlib import Path
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs'),str(ROOT/'scripts/data')]
import bootstrap  # noqa:F401,E402
import numpy as np
from results_io import save_json
from collect_chronos_replication import seed_for
from run_chronos_contribution import total
from prepare_chronos_replication import identities


def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def historical_audit(run):
    """Concurrent read-only metadata audit, resumable per old result root."""
    with gzip.open(run/'prior_artifact_stats.json.gz','rt',encoding='utf-8') as stream:
        inventory=json.load(stream)
    groups={}
    for path,stat in inventory.items():
        if path.startswith('result/') and path.endswith('/manifest.json'):
            groups.setdefault(Path(path).parts[1],[]).append((path,stat))
    cache=run/'historical_manifest_audit';cache.mkdir(exist_ok=True)
    old_seeds=set();old_identities=set();count=0
    def read(entry):
        data=load(ROOT/entry[0]);rng=data.get('metadata',{}).get('rng',{})
        seed=rng.get('seed',data.get('identity',{}).get('seed'))
        return (None if seed is None else int(seed)&0xffffffff),identities(data)
    with ThreadPoolExecutor(max_workers=12) as pool:
        for name,entries in sorted(groups.items()):
            fingerprint=hashlib.sha256(json.dumps(sorted(entries),sort_keys=True).encode()).hexdigest()
            path=cache/f'{name}.json'
            if path.exists():
                row=load(path)
                if row['inventory_fingerprint']!=fingerprint:raise ValueError('Historical audit input changed')
            else:
                print('AUDIT HISTORICAL',name,len(entries),'manifests',flush=True)
                seeds=set();sources=set();scanned=0
                for seed,source_ids in pool.map(read,entries):
                    if seed is not None:seeds.add(seed);scanned+=1
                    sources.update(source_ids)
                row=dict(inventory_fingerprint=fingerprint,effective32=sorted(seeds),
                    identities=sorted(map(list,sources)),rng_manifests=scanned,manifest_count=len(entries))
                save_json(path,row)
            old_seeds.update(row['effective32']);old_identities.update(map(tuple,row['identities']))
            count+=row['rng_manifests']
    return old_seeds,old_identities,count


def main(args):
    run=Path(args.root).resolve()
    if (run/'production_freeze.json').exists():raise FileExistsError('Production protocol already frozen')
    if (run/'reference').exists() or (run/'benchmark').exists():raise ValueError('Prospective queries already started')
    cohort=load(run/'cohort.json');calibration=load(run/'calibration.json');plan=load(run/'sprint_plan.json')
    if not load(run/'synthetic_validation.json')['unbiasedness_screen_pass']:raise ValueError('Synthetic gate failed')
    if load(run/'identity_audit.json')['status']!='pass':raise ValueError('Identity gate failed')
    receipts=[load(p) for p in (run/'attempts').glob('offline_full_tests_before_freeze*.json')]
    if not any(r['status']=='complete' for r in receipts):raise ValueError('Full offline suite must pass before freeze')
    # Reserve worst-case tied support; reduce benchmark panel before outcomes.
    max_support=64;reference_n=64;repetitions=8;target=16.
    units=[r['collection_seconds']/r['paths'] for r in load(run/'microbenchmark.json')['results']]
    conservative_unit=float(max(units))
    spent=total(run,'model');available=plan['model_seconds_ceiling']-spent-300
    primary=cohort['windows'];counts=[20,16,12]
    selected_count=None;forecast={}
    for count in counts:
        if count>len(primary):continue
        forecast[str(count)]=1.10*(len(primary)*2*max_support*reference_n*conservative_unit+count*repetitions*3*target)
        if selected_count is None and forecast[str(count)]<=available:selected_count=count
    if selected_count is None:
        selected_count=min(12,len(primary))
        feasibility='Reduced pilot; worst-case full-support forecast exceeds remaining model budget. Time/space validity stops only.'
    else:feasibility='Bounded worst-case support/timing forecast fits remaining model allowance.'
    benchmark=primary[:selected_count]
    # All possible production seeds are fixed now; compare to historical saved RNG metadata.
    old_seeds,old_identities,historical_manifests=historical_audit(run)
    if {(w['dataset_id'],w['series_id']) for w in primary}&old_identities:
        raise ValueError('Historical raw-manifest source exposure missed by cohort catalogs')
    prospective=[]
    for w in primary:
        for block in (0,1):prospective.append(seed_for(w['balanced_rank'],50,0,block))
    for w in benchmark:
        for rep in range(repetitions):
            for method in range(3):
                for block in range(3):prospective.append(seed_for(w['balanced_rank'],rep,method,block))
    if len(set(prospective))!=len(prospective) or set(prospective)&old_seeds:
        raise ValueError('Prospective effective32 seed alias; freeze must be revised before collection')
    design=load(run/'calibration_design.json')
    # Timing checks are recorded, not silently improved using performance labels.
    times=np.array([r['total_seconds'] for r in calibration['results']]);ratios=times/target
    protocol=dict(status='frozen_before_prospective_queries_and_paths',
        frozen_utc=datetime.now(timezone.utc).isoformat(),windows=primary,benchmark_windows=benchmark,
        model=plan['model'],q50='Valid numeric mask, T1, top-k50 including cutoff ties, top-p1; exact normalized float64 q weights and distinct raw float32 q/p_sel saved.',
        estimand='B_full=sum_ij q_i q_j E RMS(Z_i-Z_j)-sum_i q_i E RMS(Z_i-Z_i_prime); Z=(values[:,1:23]-context_last)/context_IQR. Forced coordinate0 excluded. J retained separately. No observed-future target.',
        reference_per_block_token=reference_n,reference_blocks=2,maximum_support_size=max_support,
        reference_rationale='Raise initial2xN32 to2xN64 before prospective outcomes: historical finite-MC intervals are wide relative to B, and independent reference noise must be measured for an efficiency test. Worst-case support forecast includes this increase.',
        reference_estimators='Cross-block energy for resolution; separate within-block U-statistics for two independent benchmark references. Stratified exact delete-one jackknife diagnoses each reference variance and boundary instability.',
        coarse_partition='Greedy / highest-q non-greedy (token-ID ascending tie) / all remaining positive-q tokens. Same reference paths and exact q weights.',
        secondary_partitions=dict(explicit_counts=[0,1,2,4,8,16,32,64],retained_masses=[.5,.75,.9,.95,.99,1.]),
        primary_replication='Dataset-balanced mean across original series of (B_full-B_coarse)/total_energy; signed estimates retained. Empirical replication requires source-bootstrap and conditional-MC95% lower bounds>0, positive mean in>=3/4 datasets, positive point direction after every leave-one-dataset removal. Practical magnitude reported with no post-hoc threshold.',
        uncertainty=dict(conditional_bootstrap=499,source_bootstrap=9999,benchmark_bootstrap=9999,
            seeds=dict(resolution=2026120603,law_tests=2026120604,aggregate=2026120605,benchmark=2026120606),
            source_unit='Original series, resampled within each fixed dataset; equal1/4 dataset weights and equal within-dataset series weights. Require>=3 completed series/dataset for aggregate resampling.',
            scope='Fixed deterministic local panel, not random sampling of datasets/population. Conditional-MC and between-series heterogeneity reported separately; finite-ensemble bootstrap/jackknife not guaranteed at degenerate boundaries.',
            retention='Report signed coarse/full estimate, but mark denominator uncertain if conditional95% full-B interval includes0; never promote an unstable ratio.'),
        benchmark_repetitions=repetitions,benchmark_design=design,
        candidate='One two-stage regularized influence allocation:2 independent pilot paths/token,25% uniform floor,>=2 final paths/token/block. Pilot discarded from final estimate and fully charged.',
        comparators=['natural_ipw_distance','natural_ht_centered','natural_poststratified','uniform'],
        benchmark_target='Every method targets B_full. Natural methods use actual first-token labels, known q and independent blocks; missing strata retained with exact inclusion correction. Uniform forced baseline covers all positive-q tokens.',
        benchmark_time='Common16s target, fresh encoder/logit query and independent local timing pilot each method-repetition. Historical timing factors predict all final counts before final draws; allocate the maximum complete paired32-path batches, cap512/block. Faster predicted methods generate more real paths; residual headroom is less than one paired batch unless the512 cap binds. No final-outcome/runtime stopping.',
        cost_gate='Mean method elapsed must lie[.8,1.25]x16s and candidate/best comparator mean ratio[.8,1.25] in>=80% completed source contexts; all pilot, logits, allocation, generation, numeric processing, distances, validation and raw publication included. Common warm model; cold load separately measured/amortized equally. No time ratio tolerance adjusted after outcomes.',
        efficiency_primary='Adaptive candidate versus best prespecified comparator among three natural estimators and uniform.>=20% aggregate RMSE reduction, uncertainty on gain excluding0, favorable direction in>=3/4 datasets. Bootstrap best comparator anew within each draw. Full-target uniform versus strongest natural is explicitly secondary/classical baseline evidence.',
        reference_noise='Naive MSE uses mean of independent U references. Corrected signed error=(estimate-R0)*(estimate-R1). Reference jackknife-normal sensitivity shared across methods; report source-only, repetition and reference sensitivities. If corrected MSE/ratios unstable, valid fraction<95%, or gain ranking fails on either separate reference, efficiency is indeterminate. No clipping signed MSE into RMSE.',
        secondary_laws='Reuse unchanged, persistent J, context AR1 and ridge AR(p) prescriptions; strict22, each path own J. Conditional block1 whole-path label permutations given block0 witnesses,1999 permutations/law, max-p four-law IUT and Holm over20 prospective source slots. Secondary to resolution, not intrinsic-nonlinearity evidence.',
        secondary_null='Split each original greedy N64 block into two actual disjoint N32 halves, giving two equal-law labels in each independent witness/test block.1999 whole-path permutations, diagnostic only; not two invented N64 controls.',
        order='References in frozen balanced source order, then benchmark in balanced prefix order; rotate method order by(rep+balanced_rank)%3. No scientific-outcome early stop or sample expansion.',
        technical_replacement=cohort['replacement_rule'],
        independence=cohort['independence'],budget_forecast=dict(spent_model_seconds=spent,
            available_after300s_reserve=available,conservative_seconds_per_path=conservative_unit,
            forecasts_with10percent_margin=forecast,benchmark_contexts=selected_count,feasibility=feasibility),
        calibration=dict(mean_seconds=float(times.mean()),minimum=float(times.min()),maximum=float(times.max()),
            fraction_within_cost_band=float(np.mean((ratios>=.8)&(ratios<=1.25)))),
        inherited=['Pinned checkpoint,C512,H32,b0,strict22,q50,IQR scale,energy units,signed cross-block estimates'],
        departures=['20 new original IDs; no q>=.05 eligibility filter;2xN64 exhaustive reference; full-target strong natural estimators; pre-final independent timing pilots; prospective efficiency gate.'],
        stopping='Only validity/time/storage after prospective collection begins. Stop and report at end of bounded mission; no next campaign automatically launched.')
    save_json(run/'protocol.json',protocol)
    save_json(run/'seed_audit_before_collection.json',dict(status='pass',historical_manifest_count=historical_manifests,
        historical_manifest_identities=len(old_identities),prospective_exposure_overlap=0,
        distinct_historical_effective32=len(old_seeds),prospective_effective32=prospective,
        aliases=0,qualification='Distinct RNG streams audit, not a proof of independence.'))
    source_paths=list((ROOT/'code/chronos_fpa').rglob('*.py'))+[ROOT/'scripts/runs'/name for name in
        ['collect_chronos_replication.py','run_chronos_replication.py','freeze_chronos_replication.py']]
    source_paths += [ROOT/'scripts/data/prepare_chronos_replication.py',ROOT/'scripts/viz/validate_chronos_replication.py']
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in source_paths}
    for p in source_paths:
        dst=run/'source_frozen'/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst)
    inputs={name:sha(run/name) for name in ['protocol.json','cohort.json','contexts.npz',
        'identity_audit.json','seed_audit_before_collection.json','calibration.json',
        'synthetic_validation.json','calibration_design.json','sprint_plan.json']}
    source_id=hashlib.sha256(json.dumps(dict(sources=sources,inputs=inputs),sort_keys=True).encode()).hexdigest()
    save_json(run/'production_freeze.json',dict(status='frozen',source_id=source_id,
        frozen_utc=protocol['frozen_utc'],sources=sources,inputs=inputs))
    print(json.dumps(dict(primary_contexts=len(primary),benchmark_contexts=len(benchmark),
        forecasts=forecast,available=available,source_id=source_id),indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
