"""Pack compact matrix review assets only; raw data/weights are never included."""
from __future__ import annotations
import argparse,hashlib,json,io
from pathlib import Path
import shutil,sys,zipfile
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz'),str(ROOT/'scripts/maintenance')]
import bootstrap  # noqa:F401,E402
import numpy as np
from analyze_chronos_specialization import load,save,sha,finalized_contexts
from prepare_chatgpt_handout import validate_matrix_archive


def main(args):
    run=Path(args.root).resolve();archive=run/'compact_token_matrices.zip'
    if archive.exists():raise FileExistsError('Matrix packet already finalized')
    entries={'MATRIX_FORMAT.md':(run/'MATRIX_FORMAT.md').read_bytes()};index=[]
    for name in ('development_v2','prospective_analysis_v1'):
        for directory in finalized_contexts(run/name):
            meta=load(directory/'metadata.json');prefix=name+'/'+directory.name
            entries[prefix+'/metadata.json']=(directory/'metadata.json').read_bytes();entries[prefix+'/assignments.npz']=(directory/'assignments.npz').read_bytes()
            q=np.array(meta['q']);values=np.array(meta['values']);group_stats={}
            with np.load(directory/'assignments.npz',allow_pickle=False) as assignments:
                for key in assignments.files:
                    labels=assignments[key];group_stats[key+'__mass']=np.bincount(labels,weights=q)
                    group_stats[key+'__numeric_min']=np.array([values[labels==g].min() for g in np.unique(labels)])
                    group_stats[key+'__numeric_max']=np.array([values[labels==g].max() for g in np.unique(labels)])
            buffer=io.BytesIO();np.savez_compressed(buffer,**group_stats);entries[prefix+'/group_masses_and_spreads.npz']=buffer.getvalue()
            for p in sorted((directory/'matrices').glob('*.npz')):
                with np.load(p,allow_pickle=False) as data:
                    if set(data.files)!={'matrix','tokens','q','decoded_values','context_iqr','coordinates','block','estimator','N'}:raise ValueError('Unexpected matrix fields;no raw trajectory allowed')
                    if data['matrix'].shape!=(len(data['q']),len(data['q'])) or not np.isfinite(data['matrix']).all():raise ValueError('Invalid compact matrix')
                key=prefix+'/'+p.name;entries[key]=p.read_bytes();index.append(dict(path=key,cohort=meta['cohort'],dataset_id=meta['dataset_id'],series_id=meta['series_id'],window_id=meta['window_id'],sha256=sha(p)))
    manifest=dict(schema='specialization_compact_token_matrices_v1',contexts=len({x['window_id'] for x in index}),matrices=len(index),files={k:hashlib.sha256(v).hexdigest() for k,v in entries.items()},matrix_index=index,raw_contexts_or_paths_included=False)
    entries['compact_matrix_manifest.json']=json.dumps(manifest,indent=2).encode()
    pending=archive.with_suffix('.zip.tmp')
    with zipfile.ZipFile(pending,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(entries.items()):z.writestr(name,data)
    pending.replace(archive);validate_matrix_archive(archive);save(run/'compact_matrix_manifest.json',manifest)
    assets=run/'review_assets';assets.mkdir(exist_ok=True)
    mappings={
      'crossfit_development_v1/matched_quality_vs_K.png':'development_quality_vs_K.png',
      'crossfit_prospective_v1/matched_quality_vs_K.png':'prospective_quality_vs_K.png',
      'benchmark_analysis_v1/actual_error_vs_cost.png':'actual_error_vs_cost.png',
      'development_v2/outcome_heatmap.png':'development_outcome_heatmap.png',
      'prospective_analysis_v1/outcome_heatmap.png':'prospective_outcome_heatmap.png',
      'outcomes_v1/regime_features.png':'regime_features.png',
      'development_v2/conditional_profiles.png':'all_development_conditional_profiles.png',
      'development_v2/panel_summary.csv':'development_panel_summary.csv',
      'prospective_analysis_v1/panel_summary.csv':'prospective_panel_summary.csv',
      'crossfit_development_v1/matched_estimator_panel_summary.csv':'matched_development_summary.csv',
      'crossfit_prospective_v1/matched_estimator_panel_summary.csv':'matched_prospective_summary.csv',
      'development_v2/primary_source_results.csv':'development_primary_sources.csv',
      'prospective_analysis_v1/primary_source_results.csv':'prospective_primary_sources.csv',
      'benchmark_analysis_v1/benchmark_summary.csv':'benchmark_summary.csv',
      'benchmark_analysis_v1/per_repetition.csv':'benchmark_per_repetition.csv',
      'outcomes_v1/token_metadata.csv':'token_metadata.csv',
      'outcomes_v1/outcome_panel_summary.csv':'outcome_panel_summary.csv',
      'outcomes_v1/Traffic_context_only_matches.csv':'Traffic_context_only_matches.csv',
      'allocation_oracle_v1/allocation_oracle.csv':'allocation_oracle.csv'}
    for source,dest in mappings.items():shutil.copyfile(run/source,assets/dest)
    if (run/'benchmark_per_repetition_indexed.csv').exists():shutil.copyfile(run/'benchmark_per_repetition_indexed.csv',assets/'benchmark_per_repetition.csv')
    save(run/'matrix_packet_verification.json',dict(status='pass',archive=str(archive),bytes=archive.stat().st_size,sha256=sha(archive),matrices=len(index),contexts=manifest['contexts'],entries=len(entries),all_manifest_hashes_verified=True,raw_data_included=False))
    print('MATRIX PACKET',archive.stat().st_size,'bytes',len(index),'matrices',manifest['contexts'],'contexts',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True);main(p.parse_args())
