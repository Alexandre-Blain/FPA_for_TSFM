"""Freeze one candidate and a timing-sized fresh panel before prospective draws."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
import shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/runs')]
import bootstrap  # noqa:F401,E402
import numpy as np
from results_io import save_json
from run_chronos_contribution import total

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(args):
    run=Path(args.root).resolve()
    if (run/'production_freeze.json').exists() or (run/'reference').exists() or (run/'benchmark').exists():raise FileExistsError('Prospective freeze/outputs already exist')
    if load(run/'seed_audit_before_collection.json')['status']!='pass' or load(run/'identity_audit.json')['status']!='pass':raise ValueError('Preflight identity/RNG gate failed')
    if load(run/'historical_metric_parity.json')['status']!='pass':raise ValueError('Historical parity failed')
    tests=[load(p) for p in (run/'attempts').glob('offline_preproduction_full_suite*.json')]
    if not any(t['status']=='complete' for t in tests):raise ValueError('New full offline suite must pass before production')
    calibration=load(run/'calibration_collection_complete.json')
    if calibration['status']!='complete':raise ValueError('Historical calibration incomplete')
    rows=calibration['results'];costs=np.array([r['total_seconds'] for r in rows])
    # Read timing/count fields only; scientific estimator outcomes are not used.
    unit=max(r['collection_seconds']/r['paths'] for r in rows)
    cohort=load(run/'cohort.json');plan=load(run/'sprint_plan.json');selected=None;forecasts={}
    for count in (16,12,8):
        if count>len(cohort['windows']):continue
        forecast=1.15*(count*64*64*unit+count*8*5*20.)+300
        forecasts[str(count)]=forecast
        if forecast<plan['model_seconds_ceiling']-total(run,'model') and forecast<(datetime.fromisoformat(plan['hard_deadline_utc'])-datetime.now(timezone.utc)).total_seconds()-2700:
            selected=count;break
    if selected is None:raise ValueError('No valid balanced prospective design fits remaining budgets')
    candidate=load(run/'candidate_selection.json');methods=['numeric_quantile','prob_top','numeric_dp','natural','uniform_full']
    protocol=dict(status='frozen_before_prospective_q_or_continuation_outcomes',frozen_utc=datetime.now(timezone.utc).isoformat(),
        windows=cohort['windows'][:selected],benchmark_windows=cohort['windows'][:selected],
        model=dict(id='amazon/chronos-t5-mini',revision='bd6a4fde8403b8469acd0abd52852b29dbe61c7b',C=512,H=32,b=0,cpu_threads=4,batch_size=32),
        policy='q50 valid-token-mask temperature1 top-k50 with cutoff ties top-p1; untruncated p_sel separate',
        candidate=candidate['candidate'],K=9,primary_support='strict22',primary_coordinates=list(range(1,23)),
        secondary_supports={'full31':list(range(1,32)),'early8':list(range(1,9)),'late8':list(range(15,23))},
        reference_per_block_token=32,reference_blocks=2,maximum_support_size=64,
        reference_noise='Two independent within-block U references for same-target MSE correction; cross-block resolution, paired whole-path conditional jackknife; negative estimates retained',
        primary='Equal dataset/equal original source weighted paired difference (B_numeric_quantile-B_prob_top)/T at K9 strict22;point+source95% interval,conditional-MC uncertainty,all datasets and all sources;retention secondary',
        practical_target='Descriptive +10pp panel retention or0.1pp loss/T reduction;not an automatic hard abandonment gate',
        reference_controls=['prob_top','numeric_dp','mass_balance','random_groups','random_singletons'],
        benchmark_methods=methods,evaluated_partitions=['numeric_quantile','prob_top','numeric_dp'],benchmark_repetitions=8,
        target_seconds=16.,estimator_reserve_seconds=.4,timing_factor={p:1. for p in methods},
        benchmark_counts='Independent32-path pilot per method/repetition;fixed final counts before final draws;uniform per group >=2 per independent block;partial batch exact-minimum rule;cap512/block;never stop on estimate',
        benchmark_cost='Fresh q/encoder,decoded-value mapping,grouping,independent charged pilot,allocation,mixed-token selection,suffix,dequantization,validation,raw atomic publication,all natural estimates,and common amortized model startup.Receipt write overhead reported separately when measured.',
        benchmark_estimands='Forced and natural estimators compare SAME B_G separately for each fixed partition. All coarse estimates relative to B_full are biased proxies including structural bias. Natural full-target corrected poststratification and uniform full support are strong controls.',
        benchmark_error='Signed corrected MSE=(estimate-R0)*(estimate-R1);naive MSE against mean reference,bias,replicate variance,reference sensitivities;RMSE undefined when aggregate corrected MSE<=0. Shared natural samples/reference perturbations paired across methods.',
        benchmark_cost_gate='Mean paired cost ratio[0.8,1.25] and>=80% sources within band;report achieved cost/errors if equal-time fails. No favorable repetition exclusions.',
        uncertainty={'source_bootstrap':1999,'seed':2026120610,'source_unit':'Original IDs within fixed datasets;no paths/coordinates as independent sources','conditional':'stratum delete-one whole-trajectory jackknife;approximate boundary flagged'},
        replacement_rule=cohort['replacement_rule'],selection='Context-only fixed calendar/hash;prior original IDs and contexts excluded;balanced round robin;first16 deterministic panel;no observed future',
        timing_preflight={'historical_contexts':2,'method_repetitions':len(rows),'seconds_min':float(costs.min()),'seconds_max':float(costs.max()),'seconds_mean':float(costs.mean()),'unit_cost_max':unit,'forecasts':forecasts,'selected_count':selected},
        stopping='Only validity/time/resource failures after freeze;retain partial pairs;no expansion/redraw/adaptive scientific outcomes;stop after report+handout')
    save_json(run/'protocol.json',protocol)
    files=list((ROOT/'code/chronos_fpa').rglob('*.py'))+[ROOT/p for p in ['scripts/runs/collect_chronos_replication.py','scripts/runs/collect_chronos_specialization.py','scripts/runs/freeze_chronos_specialization.py','scripts/runs/run_chronos_replication.py','scripts/data/prepare_chronos_specialization.py','scripts/viz/analyze_chronos_specialization.py']]
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in files}
    for p in files:
        target=run/'source_frozen'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
    inputs={p:sha(run/p) for p in ['protocol.json','cohort.json','contexts.npz','candidate_selection.json','seed_audit_before_collection.json','identity_audit.json','offline_plan.json','sprint_plan.json']}
    source_id=hashlib.sha256(json.dumps(dict(sources=sources,inputs=inputs),sort_keys=True).encode()).hexdigest()
    save_json(run/'production_freeze.json',dict(status='frozen',utc=datetime.now(timezone.utc).isoformat(),sources=sources,inputs=inputs,source_id=source_id))
    print('FROZEN',selected,'reference/benchmark IDs,2xN32,8 reps,5 methods;',source_id,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
