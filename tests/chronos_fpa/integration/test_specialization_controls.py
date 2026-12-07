"""Boundary exports must retain signed uncertainty and preserve sealed inputs."""
import csv
import json
from pathlib import Path
import subprocess
import sys

import numpy as np


def test_boundary_export_retains_negative_mse_and_enforces_cost_gate(tmp_path):
    source = tmp_path / 'benchmark_analysis_v1'
    source.mkdir()
    marker = source / 'complete.json'
    marker.write_text('{"status":"complete"}\n')
    before = marker.read_bytes()
    np.savez_compressed(source / 'full_bootstrap.npz',
                        corrected_MSE=np.array([[-4., 1.], [-1., 4.], [1., 9.], [4., 16.]]),
                        methods=np.array(['boundary', 'positive']))
    decisions = [dict(target='full', candidate='candidate', best_comparator='baseline',
                      paired_mean_cost_ratio=1., sources_within_cost_band=.75,
                      valid_gain_bootstrap_fraction=.5)]
    (source / 'benchmark_decisions.json').write_text(json.dumps(decisions))
    script = Path(__file__).resolve().parents[3] / 'scripts/viz/export_chronos_specialization_controls.py'
    command = [sys.executable, str(script), '--root', str(tmp_path)]
    subprocess.run(command, check=True, capture_output=True)
    out = tmp_path / 'benchmark_controls_v1'
    with (out / 'signed_MSE_intervals.csv').open() as f:
        rows = list(csv.DictReader(f))
    assert float(rows[0]['MSE_signed_CI95_low']) < 0 < float(rows[0]['MSE_signed_CI95_high'])
    assert float(rows[0]['positive_MSE_fraction']) == .5
    with (out / 'cost_compliance.csv').open() as f:
        assert next(csv.DictReader(f))['frozen_relative_cost_gate_passed'] == 'False'
    assert marker.read_bytes() == before
    assert json.loads((out / 'complete.json').read_text())['status'] == 'complete'
    assert subprocess.run(command, capture_output=True).returncode != 0
    assert marker.read_bytes() == before
