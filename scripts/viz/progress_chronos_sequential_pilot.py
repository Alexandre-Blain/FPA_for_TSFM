"""Read-only progress: finalized unit markers are the authority."""
from pathlib import Path
import argparse,json,time

def show(root):
    root=root.resolve();mission=json.loads((root/'mission.json').read_text(encoding='utf-8'))
    completed=sorted((root/'units').glob('unit[0-9][0-9][0-9][0-9]/complete.json')) if (root/'units').exists() else []
    attempts=sorted((root/'attempts').glob('model_*.json')) if (root/'attempts').exists() else []
    state=json.loads(attempts[-1].read_text()) if attempts else {'status':'not_started'}
    print(f"{state['status']} | finalized {len(completed)}/{mission['config']['outer_units']} outer pairs | "
          f"{400*len(completed)} finalized generated positions | deadline {mission['hard_deadline_utc']}",flush=True)
    summary=root/'analysis/summary.json'
    if summary.exists() and (root/'analysis/complete.json').exists():
        data=json.loads(summary.read_text());print(f"D0:8={data['D_cross_product']:.8g} | descriptive SE={data['MC_SE_descriptive']:.8g}",flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('--watch',action='store_true')
    a=p.parse_args()
    while True:
        show(a.root)
        if not a.watch:break
        time.sleep(10)
