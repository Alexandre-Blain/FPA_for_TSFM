"""Post-reference coarsening sensitivity; all five fixed contexts retained."""
import argparse
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
from chronos_consequence_information import energy_cross
from chronos_full_token_information import coarsen_matrix,between
from benchmark_chronos_methodological import complete_snapshot,load,save,csv,digest
from analyze_chronos_contribution import finalize,validate_reduction
from results_io import publish_directory


def main(args):
    root=Path(args.root);out=root/'partition_resolution'
    if out.exists():raise FileExistsError(out)
    validate_reduction(root/'full_token_review');temp=out.with_suffix('.pending');temp.mkdir();shutil.copyfile(Path(__file__),temp/'executed_script.py');rows=[]
    for spec in load(root/'precision_gate.json')['contexts']:
        w=spec['window'];directory=root/'full_token_reference'/w['window_id'];marker,records=complete_snapshot(directory);design=load(directory/'design.json');support=design['tokens'];q=np.array([design['q50'][str(t)] for t in support]);g=design['greedy']
        arrays=[]
        for token in support:
            pair=sorted([(m,a) for m,a in records if m['identity']['token']==token],key=lambda p:p[0]['identity']['block']);arrays.append([a['values'][:,1:23]/w['context_iqr'] for m,a in pair])
        d=energy_cross([a[0] for a in arrays],[a[1] for a in arrays],q);full=d['between_energy'];ranked=[support.index(g)]+sorted([i for i,t in enumerate(support) if t!=g],key=lambda i:(-q[i],support[i]))
        for k in sorted(set([0,1,2,4,8,16,32,len(support)])):
            if k>len(support):continue
            selected=ranked[:k];lookup={i:j for j,i in enumerate(selected)};labels=np.array([lookup.get(i,k) for i in range(len(support))])
            if k==len(support):labels=np.array([lookup[i] for i in range(len(support))])
            m,wc=coarsen_matrix(d['matrix'],q,labels);coarse=between(m,wc)
            rows.append(dict(window_id=w['window_id'],dataset_id=w['dataset_id'],series_id=w['series_id'],explicit_singletons=k,coarse_strata=len(wc),explicit_probability_mass=q[selected].sum(),full_B=full,coarse_B=coarse,
                estimated_information_retention=coarse/full if abs(full)>1e-12 else None,discarded_B=full-coarse,
                scope='descriptive post-full-reference sensitivity; same exhaustive forced paths/exact mixture weights, not a cheap-collection variance or cost claim; signed estimates untrimmed'))
    csv(temp/'curves.csv',rows);save(temp/'manifest.json',dict(status='complete',source_sha256=digest(Path(__file__)),classification='Added after full reference results; no threshold choice, reselection, formal tests or new model work',
        grid=[0,1,2,4,8,16,32,'full'],full_reference_seal=digest(root/'full_token_review/complete.json'),new_model_calls=0))
    finalize(temp);publish_directory(temp,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
