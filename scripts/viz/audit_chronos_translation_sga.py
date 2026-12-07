"""Read-only bounded exact-window SGA/MASE availability join; never computes SGA."""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'code/chronos_fpa'),str(ROOT/'scripts/viz')]
import bootstrap  # noqa:F401,E402
import pandas as pd
from analyze_chronos_specialization import save, finalize


def main(root,include_development=False):
    start=time.perf_counter();out=root/('sga_audit_full37' if include_development else 'sga_audit');out.mkdir(exist_ok=False)
    inputs=pd.read_csv(root/'inventory/input_inventory.csv');targets=set(inputs.window_id)
    if include_development:
        gate=json.loads((ROOT/'result/contribution_sprint_20261204/precision_gate.json').read_text(encoding='utf-8-sig'))
        extra=[dict(cohort='C',**{k:s['window'][k] for k in ('window_id','dataset_id','series_id')}) for s in gate['contexts']]
        inputs=pd.concat([inputs,pd.DataFrame(extra)],ignore_index=True);targets=set(inputs.window_id)
    tables=[];matches=[];unique_sga=set();unique_mase=set();errors=[];count=0
    for folder,dirs,files in os.walk(ROOT/'result'):
        dirs[:]=[d for d in dirs if not d.startswith(('.pending','source_','entry_sources','canonical_','source-'))
                 and (Path(folder)/d).resolve()!=root.resolve()]
        if time.perf_counter()-start>1750:raise TimeoutError('SGA search budget reached')
        for name in files:
            if not name.endswith('.csv'):continue
            count+=1;p=Path(folder)/name
            try:
                with p.open(encoding='utf-8-sig',newline='') as stream:
                    reader=csv.DictReader(stream);fields=reader.fieldnames or []
                    sga=[f for f in fields if 'sga' in f.lower() and not any(x in f.lower() for x in ('second','cost','feature','rmse','gain','delta'))]
                    mase=[f for f in fields if f.lower()=='mase']
                    wid=next((f for f in fields if f.lower() in ('window_id','window')),None)
                    if not wid or not(sga or mase):continue
                    n=0;hits=0
                    for row in reader:
                        n+=1;identity=row[wid]
                        if sga:unique_sga.add(identity)
                        if mase:unique_mase.add(identity)
                        if identity in targets:
                            hits+=1;matches.append(dict(source=p.relative_to(ROOT).as_posix(),window_id=identity,
                                sga_fields=';'.join(sga),mase_fields=';'.join(mase),
                                row_json=json.dumps(row,ensure_ascii=False)))
                    tables.append(dict(path=p.relative_to(ROOT).as_posix(),rows=n,matched_rows=hits,
                        has_sga=bool(sga),has_mase=bool(mase),sga_fields=';'.join(sga),mase_fields=';'.join(mase),
                        point_forecast_field=next((f for f in fields if 'point_forecast'==f),''),
                        sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
            except Exception as exc:errors.append(dict(path=p.relative_to(ROOT).as_posix(),error=str(exc)))
    pd.DataFrame(tables).to_csv(out/'candidate_tables.csv',index=False)
    pd.DataFrame(matches,columns=['source','window_id','sga_fields','mase_fields','row_json']).to_csv(out/'exact_matches.csv',index=False)
    per=[]
    for _,r in inputs.iterrows():
        wid=r.window_id
        has_sga=wid in unique_sga;has_mase=wid in unique_mase
        per.append(dict(cohort=r.cohort,window_id=wid,dataset_id=r.dataset_id,series_id=r.series_id,
            raw_numeric_quantile_K9_available=True,sga_available=has_sga,mase_available=has_mase,
            same_natural_forecast_verified=False,eligible=False,
            missing_fields=';'.join([x for x,b in [('SGA',has_sga),('MASE',has_mase)] if not b])+
                ';natural_forecast_identity_unverified'))
    pd.DataFrame(per).to_csv(out/'join_availability.csv',index=False)
    summary=dict(status='closed_no_usable_overlap',start_utc=datetime.fromtimestamp(time.time()-(time.perf_counter()-start),timezone.utc).isoformat(),
        end_utc=datetime.now(timezone.utc).isoformat(),elapsed_seconds=time.perf_counter()-start,
        search_csv_files=count,candidate_tables=len(tables),unique_sga_window_ids=len(unique_sga),unique_mase_window_ids=len(unique_mase),
        fpa_targets_before_join=len(targets),target_ids_with_sga=len(targets&unique_sga),target_ids_with_mase=len(targets&unique_mase),
        target_ids_with_both=len(targets&unique_sga&unique_mase),usable_after_join=0,
        ranking_executed=False,reason='No same-window compatible SGA/natural-forecast/MASE record; no new inference or surrogate join allowed',
        errors=errors,limit_seconds=1800)
    if targets&unique_sga:
        summary['status']='blocked_forecast_provenance_requires_review'
    save(out/'summary.json',summary);finalize(out);print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True)
    p.add_argument('--include-development',action='store_true');a=p.parse_args()
    main(a.root.resolve(),a.include_development)
