"""Plot the finalized single-context pilot without adding model draws."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / 'code/chronos_fpa'))
import bootstrap  # noqa: E402,F401
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scientific_batch_store import atomic_json, sha256


def plot(root):
    root = root.resolve()
    analysis = root / 'analysis'
    receipt = json.loads((analysis / 'complete.json').read_text(encoding='utf-8'))
    for name, digest in receipt['files'].items():
        if sha256(analysis / name) != digest:
            raise ValueError(f'Finalized analysis checksum mismatch: {name}')
    summary = json.loads((analysis / 'summary.json').read_text(encoding='utf-8'))
    frame = pd.read_csv(analysis / 'per_outer_pair.csv')
    destination = root / 'figures'
    destination.mkdir(exist_ok=True)
    target = destination / 'pilot_diagnostics.png'
    if target.exists() or (destination / 'complete.json').exists():
        raise FileExistsError('Refusing to overwrite finalized pilot figures')

    plt.rcParams.update({'font.size': 9, 'axes.spines.top': False,
                         'axes.spines.right': False})
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True)
    h = frame['contribution'].to_numpy()
    index = np.arange(1, len(h) + 1)
    colors = np.where(h >= 0, '#247ba0', '#c44536')
    axes[0, 0].bar(index, h, color=colors, width=.9)
    axes[0, 0].axhline(0, color='.3', lw=.7)
    axes[0, 0].set(xlabel='Outer pair (fixed prospective order)',
                   ylabel='Cross-product contribution', title='Signed outer-pair contributions')
    means = np.cumsum(h) / index
    ses = np.full(len(h), np.nan)
    for count in range(2, len(h) + 1):
        ses[count - 1] = np.std(h[:count], ddof=1) / np.sqrt(count)
    axes[0, 1].plot(index, means, color='#247ba0', label='Cumulative mean')
    axes[0, 1].fill_between(index, means - ses, means + ses, color='#247ba0',
                             alpha=.18, label='+/- 1 descriptive MC SE')
    axes[0, 1].axhline(0, color='.3', lw=.7)
    axes[0, 1].set(xlabel='Finalized outer pairs', ylabel='D estimate',
                   title='Diagnostic trace; no adaptive stopping')
    axes[0, 1].legend(fontsize=8)

    coord = summary['coordinate_decomposition']
    values = [coord['D_prefix'], coord['D_strict_suffix'],
              coord['twice_prefix_suffix_covariance'], summary['D_cross_product']]
    axes[1, 0].bar(['Prefix', 'Strict suffix', '2 covariance', 'Full D'], values,
                    color=['#6c8c42', '#247ba0', '#e3a330', '#5a4a78'])
    axes[1, 0].axhline(0, color='.3', lw=.7)
    axes[1, 0].set(ylabel='Variance component (loss squared)',
                   title='Common H32 denominator; signed cross term')
    prediction = summary['n_extrapolation']
    if prediction:
        ns = [row['inner_draws_per_block_arm'] for row in prediction]
        relative = [100 * row['relative_SE_at_observed_R'] for row in prediction]
        axes[1, 1].plot(ns, relative, 'o-', color='#247ba0')
        axes[1, 1].axvline(summary['suffixes_per_block_arm'], color='.5', ls=':', label='Observed n')
        axes[1, 1].set(xlabel='Suffix draws per arm / block (n)',
                       ylabel='Plug-in relative MC SE (%)',
                       title=f'Exploratory n extrapolation at R={len(h)}')
        axes[1, 1].set_xticks(ns)
        axes[1, 1].legend(fontsize=8)
    else:
        axes[1, 1].axis('off')
        axes[1, 1].text(.05, .6, 'n extrapolation withheld:\nnonpositive D or negative variance component',
                         transform=axes[1, 1].transAxes)
    fig.suptitle('Chronos-T5-Mini natural D0:8 pilot — one revealed development context\n'
                 'Internal q50 model law; no real-risk ranking or calibrated confidence interval', fontsize=12)
    fig.savefig(target, dpi=145)
    plt.close(fig)
    atomic_json(destination / 'complete.json', {
        'status': 'complete', 'analysis_complete_sha256': sha256(analysis / 'complete.json'),
        'source_sha256': sha256(Path(__file__)), 'files': {target.name: sha256(target)},
        'new_model_calls': 0, 'new_random_draws': 0,
    })
    print(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    plot(parser.parse_args().root)
