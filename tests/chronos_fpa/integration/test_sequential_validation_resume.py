"""Actual subprocess interruption and resume, excluding time-only metadata."""
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

from scientific_batch_store import sha256


def test_interrupted_and_continuous_replicates_are_identical(tmp_path):
    repo=Path(__file__).resolve().parents[3]
    config=json.loads((repo/'configs/chronos_sequential/night_validation_v1.json').read_text())
    config.update(repeats=8,batch_repeats=4,cell_limit=1,outer_grid=[4],inner_grid=[1])
    cfg=tmp_path/'small.json';cfg.write_text(json.dumps(config))
    script=repo/'scripts/runs/run_chronos_sequential_validation.py'
    def run(root,*extra):
        return subprocess.run([sys.executable,str(script),'--config',str(cfg),'--root',str(root),*extra],
                              capture_output=True,text=True,check=True,timeout=120)
    interrupted=tmp_path/'interrupted';continuous=tmp_path/'continuous'
    assert 'CONTROLLED_INTERRUPTION' in run(interrupted,'--max-new-batches','1').stdout
    first=interrupted/'batches/cell0000_00000/data.json';before=sha256(first)
    (interrupted/'batches/.pending-interrupted').mkdir()
    run(interrupted);run(continuous)
    for batch in ['cell0000_00000','cell0000_00004']:
        a=json.loads((interrupted/'batches'/batch/'data.json').read_text())
        b=json.loads((continuous/'batches'/batch/'data.json').read_text())
        for key in ['means','unit_variances','coverage','negative']:
            np.testing.assert_array_equal(a[key],b[key])
    assert sha256(first)==before
    assert 'B_ALREADY_COMPLETE' in run(interrupted).stdout


def test_hard_kill_after_publication_before_progress_does_not_lose_draws(tmp_path):
    import time
    repo=Path(__file__).resolve().parents[3]
    config=json.loads((repo/'configs/chronos_sequential/night_validation_v1.json').read_text())
    config.update(repeats=8,batch_repeats=4,cell_limit=1,outer_grid=[4],inner_grid=[1])
    cfg=tmp_path/'small.json';cfg.write_text(json.dumps(config))
    interrupted=tmp_path/'killed';continuous=tmp_path/'continuous';ready=tmp_path/'kill_ready'
    wrapper=tmp_path/'crash_fixture.py'
    wrapper.write_text('''import sys,time
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,sys.argv[1])
import run_chronos_sequential_validation as run
original=run.ScientificBatchStore.publish
def publish(self,key,value):
    result=original(self,key,value)
    if key=='cell0000_00000':
        Path(sys.argv[4]).write_text('finalized before progress')
        time.sleep(30)
    return result
run.ScientificBatchStore.publish=publish
run.main(SimpleNamespace(root=Path(sys.argv[2]),config=Path(sys.argv[3]),check_only=False,max_new_batches=0))
''')
    child=subprocess.Popen([sys.executable,str(wrapper),str(repo/'scripts/runs'),str(interrupted),str(cfg),str(ready)],
                           stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    try:
        deadline=time.monotonic()+60
        while not ready.exists() and child.poll() is None and time.monotonic()<deadline:time.sleep(.02)
        assert ready.exists(),'Fixture never reached finalized checkpoint'
        first=interrupted/'batches/cell0000_00000/data.json';before=sha256(first)
        child.kill();child.wait(timeout=10)
        assert child.returncode!=0
    finally:
        if child.poll() is None:child.kill();child.wait(timeout=10)
        child.stderr.close()
    script=repo/'scripts/runs/run_chronos_sequential_validation.py'
    for root in [interrupted,continuous]:
        subprocess.run([sys.executable,str(script),'--config',str(cfg),'--root',str(root)],
                       capture_output=True,text=True,check=True,timeout=120)
    assert sha256(first)==before
    for batch in ['cell0000_00000','cell0000_00004']:
        a=json.loads((interrupted/'batches'/batch/'data.json').read_text())
        b=json.loads((continuous/'batches'/batch/'data.json').read_text())
        for key in ['means','unit_variances','coverage','negative']:
            np.testing.assert_array_equal(a[key],b[key])
