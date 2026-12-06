"""Export primary and contradictory sensitivity findings together."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa: E402,F401
import numpy as np
import pandas as pd
from benchmark_chronos_methodological import save,digest
from review_chronos_whitebox_topology import verify
from results_io import publish_directory


def main(args):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    root=Path(args.root).resolve();out=root/args.output;pending=out.with_name(out.name+'.pending')
    if not out.is_relative_to(root):raise ValueError('Dedicated local output required')
    if out.exists() or pending.exists():raise ValueError('New output required')
    pending.mkdir()
    for folder in ('saved_state_v1','saved_state_norm_controls','numeric_controls_v1','review_v1'):verify(root/folder)
    primary=pd.read_csv(root/'saved_state_v1/summary.csv')
    norm=pd.read_csv(root/'saved_state_norm_controls/summary.csv')
    numeric=pd.read_csv(root/'numeric_controls_v1/summary.csv')
    chosen=[('Primary gray',primary,'gray'),('Primary geometry',primary,'geometry'),
            ('Gray + raw q',norm,'gray'),('Normalized geometry',norm,'geometry'),
            ('Strong numeric',numeric,'numeric'),('Numeric + geometry',numeric,'numeric_geometry')]
    figure,axes=plt.subplots(2,2,figsize=(11.5,8),layout='constrained')
    colors={'source':'#286e9c','dataset':'#c06a30'}
    labels=[x[0] for x in chosen];records=[]
    for j,(scheme,color) in enumerate(colors.items()):
        rows=[table.query('scheme==@scheme and target=="D" and method==@method').iloc[0] for _,table,method in chosen]
        for ax,column,title in [(axes[0,0],'rmse','Continuous consequence magnitude'),(axes[0,1],'regret','Secondary top-fork retrieval')]:
            positions=np.arange(len(rows))+(j-.5)*.35
            if column=='rmse':
                ax.scatter([r[column] for r in rows],positions,color=color,label='Hold out '+scheme)
            else:
                ax.barh(positions,[r[column] for r in rows],height=.35,color=color,label='Hold out '+scheme)
            ax.set(yticks=np.arange(len(rows)),yticklabels=labels,title=title,xlabel=('RMSE' if column=='rmse' else 'Top-1 regret')+' / context IQR (lower is better)')
        for label,row in zip(labels,rows):records.append(dict(scheme=scheme,representation=label,rmse=row.rmse,regret=row.regret))
    axes[0,0].set_xlim(.26,.31);axes[0,0].legend(fontsize=8);axes[0,1].legend(fontsize=8)
    source=pd.read_csv(root/'saved_state_norm_controls/source_metrics.csv').query('scheme=="source" and target=="D"')
    pivot=source.pivot(index='series_id',columns='method',values='regret').sort_index()
    axes[1,0].barh(pivot.index,pivot.gray-pivot.geometry,color=['#c06a30' if v<0 else '#286e9c' for v in pivot.gray-pivot.geometry])
    axes[1,0].axvline(0,color='black',lw=.8)
    axes[1,0].set(title='Retrieval gain concentrated in one source',xlabel='Gray regret minus geometry regret / IQR')
    dep=pd.read_csv(root/'review_v1/quantization_and_scale.csv')
    axes[1,1].scatter(dep.hidden_vs_numeric_pair_rank,dep.in_cloud_linear_numeric_state_R2,color='#286e9c')
    axes[1,1].set(xlabel='Hidden/numeric pair-distance rank correlation',ylabel='In-cloud numerical state fit R²',
                  title='All 24 clouds: no H1 loops')
    figure.suptitle('Chronos geometry/topology: eight inspected sources; primary and later sensitivities',fontsize=12)
    figure.savefig(pending/'whitebox_topology_controls.png',dpi=180)
    with PdfPages(pending/'whitebox_topology_controls.pdf') as pdf:pdf.savefig(figure)
    plt.close(figure)
    pd.DataFrame(records).to_csv(pending/'whitebox_topology_controls.csv',index=False)
    save(pending/'complete.json',dict(status='complete',files_sha256={p.name:digest(p) for p in pending.iterdir() if p.is_file()}))
    publish_directory(pending,out)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);p.add_argument('--output',default='figures_v2');main(p.parse_args())
