"""Recompute published pilot/H1 rankings without changing historical outputs."""
from pathlib import Path
import argparse,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from chronos_methodological import ranking_metrics,fit_ridge
from results_io import save_json


def main(root):
    out=root/'historical_reproduction';out.mkdir(exist_ok=False);checks=[];sources={}
    old=ROOT/'result/exploratory_benchmark_20261124T095906Z/analysis'
    sga=pd.read_csv(old/'sga_by_source.csv');scores=ranking_metrics(sga.sga_score_mean,sga.mase)
    saved=pd.read_csv(old/'sga_uncertainty_ranking.csv');row=saved[saved.scope.eq('cohort')].iloc[0]
    for metric,prior in [('AURC','aurc'),('NEAURC','neaurc')]:
        checks.append(dict(scope='pilot6_SGA',metric=metric,observed=scores[metric],historical=row[prior],absolute_error=abs(scores[metric]-row[prior])))
    # The dense score and SAME forecast loss are exported together per window.
    source=pd.read_csv(old/'conventional_comparison_by_window.csv')
    source.to_csv(out/'pilot_original_per_window.csv',index=False)
    natural=source[source.point_forecast.eq('natural_mean')]
    prior_table=pd.read_csv(old/'conventional_uncertainty_ranking.csv')
    for indicator in ['dense_FPA_ED','SGA_author_code_H32_3xK20']:
        measured=ranking_metrics(natural[indicator],natural.mase)
        prior=prior_table[(prior_table.scope=='new_cohort')&(prior_table.point_forecast=='natural_mean')&(prior_table.indicator==indicator)].iloc[0]
        for metric,field in [('AURC','aurc'),('NEAURC','neaurc')]:
            checks.append(dict(scope='pilot6_'+indicator,metric=metric,observed=measured[metric],historical=prior[field],absolute_error=abs(measured[metric]-prior[field])))
    # H1 corrected compact models, exact historical conventions and preprocessing.
    directory=ROOT/'result/methodological_sprint_20261203/offline_v1'
    frame=pd.read_csv(directory/'H1_features_and_losses.csv')
    config=json.loads((ROOT/'configs/chronos_methodological/offline_v1.json').read_text())
    historical=pd.read_csv(directory/'H1_risk_metrics.csv')
    train=frame.split.eq('train');val=frame.split.eq('validation');core=config['core_features']
    for method,columns in [('passive_capacity',core+[config['capacity_control']]),('task_numeric',core+['late_abs_deviation'])]:
        x=frame[columns].to_numpy();y=frame.MASE.to_numpy()
        fit=fit_ridge(x[train],y[train],x[val],y[val],x,config['ridge_alphas'],'raw',config['training_z_bound'])
        for cohort,mask in [('internal',frame.split.eq('test')),('Weather_OOD',frame.split.eq('ood_test'))]:
            observed=ranking_metrics(fit['prediction'][mask],y[mask])
            prior=historical[(historical.population=='full')&(historical.target=='MASE')&(historical.method==method)&(historical.cohort==cohort)&(historical.dataset_id=='ALL')&(historical.integration=='trapezoid')].iloc[0]
            for metric in ['AURC','NEAURC']:
                checks.append(dict(scope=cohort+'_'+method,metric=metric,observed=observed[metric],historical=prior[metric],absolute_error=abs(observed[metric]-prior[metric])))
    for p in [old/'sga_by_source.csv',old/'sga_uncertainty_ranking.csv',old/'conventional_comparison_by_window.csv',directory/'H1_features_and_losses.csv',directory/'H1_risk_metrics.csv',ROOT/'configs/chronos_methodological/offline_v1.json']:
        sources[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    pd.DataFrame(checks).to_csv(out/'historical_metric_checks.csv',index=False)
    assert max(x['absolute_error'] for x in checks)<1e-10,checks
    save_json(out/'receipt.json',dict(status='complete',checks=len(checks),maximum_absolute_error=max(x['absolute_error'] for x in checks),tolerance=1e-10,
        sources=sources,scope='Historical pilot6 and corrected nine-feature H1 on old observed internal/Weather panels; reproduction only, never new prospective validation.'))
    print('HISTORICAL_METRICS_REPRODUCED',len(checks),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);main(p.parse_args().root.resolve())
