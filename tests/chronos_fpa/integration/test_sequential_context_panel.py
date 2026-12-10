"""Offline admission, selection and process-budget tests; no pretrained calls."""
from datetime import datetime, timezone
import json
from pathlib import Path

import pytest

import run_chronos_sequential_context_panel as panel
import run_chronos_sequential_pilot as original


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))
    return path


def test_fixed_sources_cannot_be_replaced_after_results():
    config = panel.load(panel.REPO / 'configs/chronos_sequential/context_panel_v1.json')
    protocol = panel.load(panel.REPO / config['source_protocol'])
    chosen = panel.validate_selection(protocol, config)
    assert [r['source']['series_id'] for r in chosen] == ['T000091', 'T000289']
    protocol['sources'][1] = protocol['sources'][0]
    with pytest.raises(ValueError, match='rank/window'):
        panel.validate_selection(protocol, config)


def test_all_3456_streams_have_distinct_low32_states():
    base = panel.load(panel.REPO / 'configs/chronos_sequential/pilot_real_v1.json')
    cfg = panel.load(panel.REPO / 'configs/chronos_sequential/context_panel_v1.json')
    grids = [original.seed_grid(base)]
    for window in cfg['source_windows']:
        grids.append(original.seed_grid({**base, 'master_seed': cfg['master_seed'],
            'seed_namespace': cfg['seed_namespace'] + ':' + window}))
    assert panel.validate_seed_streams(grids)['streams'] == 3456
    with pytest.raises(ValueError, match='low-32-bit'):
        panel.validate_seed_streams([[{'seed': 1}, {'seed': 2**32 + 1}]])


def test_unfinished_attempt_charges_allocation_and_unused_time_carries(tmp_path):
    first = write(tmp_path / 'first.json', dict(allocated_seconds=623., wall_seconds=550., heartbeat_seconds=10.))
    unfinished = write(tmp_path / 'unfinished.json', dict(allocated_seconds=100., heartbeat_seconds=2.))
    assert panel.charged_attempts([first, unfinished]) == 650.
    mission = dict(baseline_model_wall_seconds=553.6746578,
                   config=dict(cumulative_model_seconds_ceiling=1800.))
    allocated, charged = panel.budget_allocation(mission, [], 2, 3600.)
    assert allocated == pytest.approx((1800. - 553.6746578) / 2)
    allocated, charged = panel.budget_allocation(mission, [first], 1, 3000.)
    assert allocated == pytest.approx(1800. - 553.6746578 - 550.)
    allocated, _ = panel.budget_allocation(mission, [], 2, 20.)
    assert allocated == 0.


def test_frozen_parent_rejects_source_change(tmp_path, monkeypatch):
    monkeypatch.setattr(panel, 'REPO', tmp_path)
    root = tmp_path / 'result/panel'
    path = write(tmp_path / 'source.json', dict(value=1))
    write(root / 'panel_frozen.json', dict(files={'source.json': panel.sha256(path)}))
    path.write_text('{"value":2}')
    with pytest.raises(ValueError, match='Frozen panel evidence changed'):
        panel.verify(root)


def test_fake_worker_observes_fixed_order_and_stops_on_protocol_failure(tmp_path, monkeypatch):
    root = tmp_path / 'result/panel'
    children = [dict(root=f'contexts/source{i:03d}', original_source_rank=i) for i in [1, 2]]
    mission = dict(baseline_model_wall_seconds=553.6746578,
        inference_work_deadline_utc='2999-01-01T00:00:00+00:00', children=children,
        config=dict(cumulative_model_seconds_ceiling=1800.))
    write(root / 'panel_mission.json', mission)
    write(root / 'offline_gate.json', dict(status='pass'))
    monkeypatch.setattr(panel, 'verify', lambda root: None)
    seen = []
    def fake(root, child, mission, allocation):
        seen.append((child['original_source_rank'], allocation))
        record = dict(status='complete', child_root=child['root'], allocated_seconds=allocation, wall_seconds=550.)
        write(root / 'attempts' / f"source{child['original_source_rank']}.json", record)
        return record
    monkeypatch.setattr(panel, 'run_worker', fake)
    panel.execute(root)
    assert [row[0] for row in seen] == [1, 2]
    assert seen[1][1] == pytest.approx(1800. - 553.6746578 - 550.)
    assert panel.load(root / 'execution_complete.json')['cumulative_model_wall_seconds'] == pytest.approx(1653.6746578)
    with pytest.raises(RuntimeError, match='already finalized'):
        panel.execute(root)
    other = tmp_path / 'other'
    write(other / 'panel_mission.json', mission)
    write(other / 'offline_gate.json', dict(status='pass'))
    seen.clear()
    def fail(root, child, mission, allocation):
        seen.append(child['original_source_rank'])
        return dict(status='failed')
    monkeypatch.setattr(panel, 'run_worker', fail)
    with pytest.raises(RuntimeError, match='Panel stopped'):
        panel.execute(other)
    assert seen == [1]


def test_existing_attempt_cannot_silently_reset_budget(tmp_path, monkeypatch):
    root = tmp_path / 'panel'
    write(root / 'panel_mission.json', dict(children=[dict(root='contexts/source001')],
        inference_work_deadline_utc='2999-01-01T00:00:00+00:00'))
    write(root / 'offline_gate.json', dict(status='pass'))
    write(root / 'attempts/old.json', dict(child_root='contexts/source001', allocated_seconds=623.))
    monkeypatch.setattr(panel, 'verify', lambda root: None)
    monkeypatch.setattr(panel, 'run_worker', lambda *args: pytest.fail('A second worker must not be admitted'))
    with pytest.raises(RuntimeError, match='already has an attempt'):
        panel.execute(root)
