"""Compare a sealed pilot and its two prospectively fixed context extensions.

No pretrained model is loaded. Collection and numerical-path review remain
separate; only atomically finalized outer pairs enter the comparison.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'code/chronos_fpa'), str(REPO / 'scripts/runs')]
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from analyze_chronos_sequential_pilot import analyze as analyze_context
from collect_chronos_sequential_pilot import read_pair
from results_io import publish_directory
from scientific_batch_store import atomic_json, sha256

BASELINE = REPO / 'result/sequential_chronos_pilot_20261210T090947Z'
MEMBERS = [(0, BASELINE), (1, Path('contexts/source001')), (2, Path('contexts/source002'))]


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def progress(root):
    for rank, location in MEMBERS:
        path = location if location.is_absolute() else root / location
        count = len(list((path / 'units').glob('unit[0-9][0-9][0-9][0-9]/complete.json')))
        status = 'collection_complete' if (path / 'collection_complete.json').exists() else 'partial_or_not_started'
        print(f'source {rank}: {status}, finalized pairs {count}/64, positions {400*count}', flush=True)


def _anova(x):
    groups = x.transpose(0, 2, 1, 3).reshape(2 * len(x), -1)
    return groups.mean(-1).var(ddof=1) - groups.var(-1, ddof=1).mean() / groups.shape[-1]


def context_row(root, rank, *, baseline):
    mission = load(root / 'mission.json')
    selected = load(root / 'selection.json')['selected']
    source = selected['source']
    pairs = [read_pair(root, i) for i in range(64)]
    pairs = [pair for pair in pairs if pair is not None]
    row = dict(original_source_rank=rank, dataset_id=source['dataset_id'],
               series_id=source['series_id'], window_id=source['window_id'],
               forecast_origin=source['forecast_origin'], baseline_reused=baseline,
               root=root.relative_to(REPO).as_posix(), outer_pairs=len(pairs),
               natural_prefix_paths=2*len(pairs), conditional_suffix_paths=16*len(pairs),
               sampled_positions_on_finalized_pairs=400*len(pairs),
               collection_status='complete' if (root / 'collection_complete.json').exists() else 'partial',
               horizon=32, prefix_length=8, inner_per_arm_block=4,
               new_model_calls_by_analysis=0)
    if baseline:
        attempts = [load(p) for p in (root / 'attempts').glob('*.json')]
    else:
        parent = root.parents[1]
        attempts = [load(p) for p in (parent / 'attempts').glob('*.json')]
        attempts = [a for a in attempts if Path(a['child_root']) == root.relative_to(parent)]
    row['model_process_wall_seconds'] = sum(a.get('wall_seconds', a.get('allocated_seconds', 0)) for a in attempts)
    row['peak_job_commit_bytes'] = max((a.get('peak_job_memory_bytes', 0) for a in attempts), default=0)
    if len(pairs) < 2:
        row['analysis_status'] = 'insufficient_finalized_outer_pairs'
        return row
    if not (root / 'analysis/complete.json').exists():
        analyze_context(root)
    receipt = load(root / 'analysis/complete.json')
    for name, digest in receipt['files'].items():
        if sha256(root / 'analysis' / name) != digest:
            raise ValueError(f'Finalized analysis checksum changed: {name}')
    for unit, digest in receipt['unit_completion_sha256'].items():
        if sha256(root / 'units' / unit / 'complete.json') != digest:
            raise ValueError(f'Finalized unit changed: {unit}')
    summary = load(root / 'analysis/summary.json')
    if summary['outer_pairs'] != len(pairs):
        raise ValueError('Analysis omitted newly finalized units')
    fields = ['D_cross_product', 'MC_SE_descriptive', 'relative_MC_SE_descriptive',
              'V8_within_variance', 'V8_mean_SE_clustered_by_outer_pair', 'conditional_inner_noise_unbiased',
              'conditional_inner_noise_mean_SE_descriptive', 'conditional_noise_fraction_signed',
              'outer_signal_variance_C_signed', 'n_variance_coefficient_A',
              'n_variance_coefficient_B_signed', 'negative_contribution_fraction',
              'negative_noise_estimate_fraction', 'n_extrapolation_components_valid']
    row.update({name: summary[name] for name in fields})
    coordinates = summary['coordinate_decomposition']
    row.update({name: coordinates[name] for name in ['D_prefix', 'D_strict_suffix', 'twice_prefix_suffix_covariance']})
    row['D_remaining_suffix_average_separate_estimand'] = coordinates['suffix_remaining_average_separate_estimand']['D']
    row['D_anova_same_samples'] = summary['anova_alternative']['D']
    total = summary['total_variance_D_plus_V8_signed']
    row['D_fraction_of_internal_loss_variance_descriptive'] = summary['D_cross_product']/total if total > 0 else None
    row['MC_precision_practical_flag'] = ('nonpositive_D' if summary['D_cross_product'] <= 0 else
        'RSE_above_50pct' if summary['relative_MC_SE_descriptive'] > .5 else 'RSE_at_most_50pct')
    x = np.asarray([pair['losses']['z'] for pair in pairs], dtype=float)
    diff = x.mean(-1)[:, :, 0] - x.mean(-1)[:, :, 1]
    h = diff[:, 0]*diff[:, 1]/2
    squared = (h-h.mean())**2
    row['top5_contributions_share_of_squared_deviations'] = float(np.sort(squared)[-5:].sum()/squared.sum()) if squared.sum() else None
    row['anova_minus_cross_product'] = float(_anova(x)-h.mean())
    if len(x) >= 3:
        leave = np.asarray([_anova(np.delete(x, i, 0))-np.delete(h, i).mean() for i in range(len(x))])
        row['paired_jackknife_SE_anova_minus_cross_descriptive'] = float(np.sqrt((len(x)-1)/len(x)*np.sum((leave-leave.mean())**2)))
    row['analysis_status'] = summary['status']
    row['actual_model_parity_status'] = summary['actual_model_parity']['status']
    row['analysis_complete_sha256'] = sha256(root / 'analysis/complete.json')
    return row


def plot(rows, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    valid = [row for row in rows if 'D_cross_product' in row]
    if not valid:
        return
    labels = [r['dataset_id'].removeprefix('monash_')+'\n'+r['series_id'] for r in valid]
    index = np.arange(len(valid))
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), constrained_layout=True)
    axes[0, 0].errorbar(index, [r['D_cross_product'] for r in valid],
        yerr=[r['MC_SE_descriptive'] for r in valid], fmt='o', capsize=5, color='#247ba0')
    axes[0, 0].set(title='D0:8 +/- 1 descriptive MC SE', ylabel='Squared context-scaled loss')
    axes[0, 0].axhline(0, color='.6', lw=.7)
    for j, (field, label, color) in enumerate([
        ('D_prefix', 'Prefix', '#6c8c42'), ('D_strict_suffix', 'Strict suffix', '#247ba0'),
        ('twice_prefix_suffix_covariance', '2 covariance', '#e3a330')]):
        axes[0, 1].bar(index+(j-1)*.23, [r[field] for r in valid], width=.23, label=label, color=color)
    axes[0, 1].axhline(0, color='.6', lw=.7)
    axes[0, 1].set(title='Common H32 loss denominator', ylabel='Signed variance component')
    axes[0, 1].legend(fontsize=8)
    axes[1, 0].bar(index, [100*r['conditional_noise_fraction_signed']
        if r['conditional_noise_fraction_signed'] is not None else np.nan for r in valid], color='#247ba0')
    axes[1, 0].set(title='Estimated inner-noise fraction', ylabel='Fraction of outer-pair variance (%)')
    axes[1, 0].axhline(0, color='.6', lw=.7)
    rse = [100*r['relative_MC_SE_descriptive'] if r['relative_MC_SE_descriptive'] is not None else np.nan for r in valid]
    axes[1, 1].bar(index, rse, color='#247ba0')
    axes[1, 1].axhline(50, color='#c44536', ls=':', label='Practical audit threshold')
    axes[1, 1].set(title='Descriptive relative MC SE', ylabel='SE / D (%)')
    axes[1, 1].legend(fontsize=8)
    for ax in axes.flat:
        ax.set_xticks(index, labels, fontsize=8)
        ax.spines[['top', 'right']].set_visible(False)
    fig.suptitle('Natural q50 revelation: fixed historical development contexts\n'
        'One context per series; no population inference or real-error ranking', fontsize=12)
    fig.savefig(path, dpi=145)
    plt.close(fig)


def analyze(root):
    root = root.resolve()
    destination = root / 'panel_analysis'
    if destination.exists():
        raise FileExistsError('Refusing to overwrite finalized panel analysis')
    seal = load(BASELINE / 'complete.json')
    if sha256(BASELINE / 'delivery_manifest.json') != seal['delivery_manifest_sha256']:
        raise ValueError('Baseline delivery changed')
    rows = []
    for rank, location in MEMBERS:
        context = location if location.is_absolute() else root / location
        if not (context / 'frozen.json').exists():
            rows.append(dict(original_source_rank=rank, collection_status='not_prepared', outer_pairs=0))
        else:
            rows.append(context_row(context, rank, baseline=rank == 0))
    pending = Path(tempfile.mkdtemp(prefix='.pending-panel-analysis-', dir=root))
    pd.DataFrame(rows).to_csv(pending / 'context_comparison.csv', index=False, lineterminator='\n')
    plot(rows, pending / 'context_comparison.png')
    atomic_json(pending / 'summary.json', dict(contexts=rows, baseline_reused_without_new_draws=True,
        panel_scope='Ordered convenience extension fixed after the first pilot, before either new result; not a random sample or untouched predictive test.',
        estimand='Var(E_q50[fixed H32 numerical loss against historical forecast | first8 natural tokens])',
        uncertainty='64 outer pairs per complete context, conditional suffix clusters retained; all SE descriptive, no calibrated CIs.',
        no_NE_AURC_or_true_error_ranking=True, new_model_calls=0, new_random_draws=0))
    atomic_json(pending / 'complete.json', dict(status='complete', utc=datetime.now(timezone.utc).isoformat(),
        files={p.name: sha256(p) for p in pending.iterdir() if p.is_file()},
        source_sha256=sha256(Path(__file__)), new_model_calls=0, new_random_draws=0))
    publish_directory(pending, destination)
    print(pd.DataFrame(rows).to_string(columns=['original_source_rank', 'dataset_id', 'outer_pairs',
        'D_cross_product', 'MC_SE_descriptive', 'relative_MC_SE_descriptive', 'conditional_noise_fraction_signed'], index=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--progress', action='store_true')
    args = parser.parse_args()
    progress(args.root) if args.progress else analyze(args.root)
