"""Compact scientific packet and one-page brief; no raw trajectories in export."""
from __future__ import annotations
import argparse
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
import re,sys,textwrap,zipfile
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from analyze_chronos_translation_shape import checked,check_time
from analyze_chronos_specialization import load,save,sha,finalize


def main(root,output_label='review_assets'):
    if output_label not in ('review_assets','review_assets_v2','review_assets_v3'):raise ValueError('Dedicated compact export path required')
    check_time(root,closure=True);out=root/output_label;out.mkdir(exist_ok=False)
    active=load(root/'active_review.json')['directory']
    if active not in ('review','review_v2'):raise ValueError('Unknown active review')
    checked(root/active);files={}
    def add(source,name):
        if name in files:raise ValueError('Duplicate packet entry')
        if source.name in ('arrays.npz','contexts.npz','query.npz'):raise ValueError('Raw array prohibited')
        files[name]=source.read_bytes()
    for cohort in ('P','R'):
        for directory in (root/('analysis_'+cohort)).iterdir():
            if not directory.is_dir() or directory.name.startswith('.'):continue
            checked(directory)
            for source in directory.glob('*.npz'):
                with np.load(source) as data:
                    if any(k in data.files for k in ('paths','values','continuations')):raise ValueError('Raw trajectory key prohibited')
                    if 'tokens' in data and data['tokens'].ndim!=1:raise ValueError('Only token support IDs, not generated token paths, allowed')
                add(source,cohort+'_'+directory.name+'/'+source.name)
    for name in ['analysis_protocol.json','standardization_null_addendum.json','secondary_budget_amendment.json',
                 'usage_limit_pause_adjustment.json','usage_limit_pause_adjustment_2.json',
                 'sprint_plan.json','development_defect_journal.json','review_correction_impact.json',
                 'q50_token_partitions.csv','exact_block_draw_identity_manifest.csv','REPRODUCE.md']:
        add(root/name,'protocol/'+name)
    for name in ['input_inventory.csv','block_split_manifest.csv']:add(root/'inventory'/name,'protocol/'+name)
    for source in (root/active).glob('*.csv'):add(source,'review/'+source.name)
    for source in (root/'diagnostics').glob('*.csv'):add(source,'diagnostics/'+source.name)
    for name in ('calibration_P','calibration_R','standard_null_P','standard_null_R'):
        checked(root/name)
        for directory in (root/name).iterdir():
            if directory.is_dir() and not directory.name.startswith('.'):
                checked(directory);add(directory/'null_draws.csv',name+'/'+directory.name+'/null_draws.csv')
                add(directory/'receipt.json',name+'/'+directory.name+'/receipt.json')
    for source in (root/'synthetic_power').glob('*.csv'):add(source,'synthetic_power/'+source.name)
    format_text='''# Translation/shape scientific matrix packet

32 original-series contexts:12 P (2xN32) and20 R (2xN64), q50 effective support50,
Chronos-T5-mini b0. Primary strict coordinates1..22; late15..22 secondary.
704 conditional mean-distance matrices: raw U, fixed AR/flexible transforms,
train-A/eval-B centered and standardized U in both directions, plus historical
independent cross01.640 U evaluation matrices and64 historical cross matrices.

Mij=mean RMS distance (numeric values/context IQR); Mii excludes self pairs,
n(n-1). B=q'Mq-q'diag(M); energy distance2Mij-Mii-Mjj. Two mutually centered
blocks are NOT independent cross blocks. Directions average inside source.
Standardized distances use learned sd and their own total for dimensionless
ratios, not a purported fraction of raw dispersion. Covariance/mean-profile
NPZs hold aggregate conditional statistics only. q/decoded values/labels remain
original and fixed; each token is centered BEFORE exact probability mixing.

No raw numeric or generated-token paths are included. Token IDs are support
vectors only. Raw trajectories must remain local for fresh centering.
Fitted-null bootstrap rows and receipts retain all simulation results without
persisting simulated vectors. Nuisance fitted from saved data, not exact tests.
Review v1 is preserved locally; active corrected review v2 gates BOTH full and
group residual signal. Null/point score tables unchanged by that display fix.
See protocol, matched controls, signed moments, type-I/power, and full report.
'''
    files['MATRIX_FORMAT.md']=format_text.encode('utf-8')
    manifest=dict(schema='fpa_translation_shape_compact_v1',created_utc=datetime.now(timezone.utc).isoformat(),
        contexts=32,matrix_count=704,npz_count=sum(n.endswith('.npz') for n in files),raw_trajectories_included=False,
        active_review=active,files={n:hashlib.sha256(b).hexdigest() for n,b in files.items()})
    archive=out/'compact_token_matrices.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for n,b in sorted(files.items()):z.writestr(n,b)
        z.writestr('compact_matrix_manifest.json',json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    save(out/'compact_matrix_manifest.json',manifest)
    # One physical A4 PDF page; fixed text, no hosted/external conversion.
    source=ROOT/'docs/reference/FPA_TRANSLATION_SHAPE_BRIEF_20261207.md';text=source.read_text(encoding='utf-8')
    text=re.sub(r'\[([^]]+)\]\([^)]*\)',r'\1',text).replace('**','').replace('`','')
    paragraphs=text.split('\n\n');title=paragraphs[0].lstrip('# ')
    lines=[];font=FontProperties(family='DejaVu Sans',size=9.9)
    for paragraph in paragraphs[1:]:
        line=''
        for word in paragraph.split():
            trial=(line+' '+word).strip()
            if line and TextPath((0,0),trial,prop=font).get_extents().width>505:
                lines.append(line);line=word
            else:line=trial
        if line:lines.append(line)
        lines.append('')
    if len(lines)>54:raise ValueError('Brief exceeds one readable A4 page')
    fig=plt.figure(figsize=(8.27,11.69));fig.text(.065,.955,title,fontsize=13,weight='bold',va='top')
    fig.text(.065,.914,'\n'.join(lines),fontsize=9.9,linespacing=1.32,va='top',family='DejaVu Sans')
    fig.savefig(out/'translation_shape_brief_one_page.pdf');fig.savefig(out/'translation_shape_brief_one_page.png',dpi=150);plt.close(fig)
    save(out/'export_receipt.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),
        entries=len(files)+1,archive_bytes=archive.stat().st_size,expanded_bytes=sum(map(len,files.values())),
        archive_sha256=sha(archive),pdf_pages=1,brief_lines=len(lines),brief_source_sha256=sha(source),
        no_raw_trajectory_keys=True,raw_support_vector_only=True))
    finalize(out);print('COMPACT_EXPORT',len(files)+1,archive.stat().st_size,'brief lines',len(lines),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--output-label',default='review_assets');a=p.parse_args()
    main(a.root.resolve(),a.output_label)
