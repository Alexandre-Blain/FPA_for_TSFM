"""Read-only progress for a bounded sequential-estimator validation run."""
from pathlib import Path
import argparse,json
from datetime import datetime,timezone


def main(root):
    protocol=json.loads((root/'protocol.json').read_text(encoding='utf-8-sig'))
    progress=json.loads((root/'progress.json').read_text(encoding='utf-8-sig')) if (root/'progress.json').exists() else {}
    print(json.dumps(dict(stages={s:(root/(s+'_complete.json')).exists() for s in ['A','B','C','D']},
                         cell=progress.get('cell'),next_rep=progress.get('next_rep'),cells_total=len(protocol['cells']),
                         wall_remaining_seconds=max(0,(datetime.fromisoformat(protocol['deadline_utc'])-datetime.now(timezone.utc)).total_seconds()),
                         new_outputs_MiB=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())/2**20,
                         deadline_utc=protocol['deadline_utc']),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);main(p.parse_args().root)
