"""Reproduce the explicitly exploratory capacity and SGA panel controls."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'code/chronos_fpa'))
import bootstrap  # noqa:F401,E402
import numpy as np
import pandas as pd
from scientific_batch_store import ScientificBatchStore,seed_for,atomic_json
from chronos_sga_audit import audit_metrics
from chronos_offline_risk_features import crossfit_risk


def main(root,write_new=False):
    config=json.loads((root/'protocol.json').read_text())['config'];store=ScientificBatchStore(root)
    c=pd.read_csv(root/'C_development_features_predictions.csv');protocol=json.loads((root/'C_protocol.json').read_text())
    base=protocol['blocks']['context']+protocol['blocks']['passive']
    if write_new:
        if (root/'C_capacity_complete.json').exists():raise FileExistsError('Capacity controls already finalized')
        atomic_json(root/'C_capacity_protocol.json',dict(scope='historical development capacity control, not confirmatory',
                    features=base,added_independent_features=5,fold_seed=protocol['seed'],selection='one fixed matched-dimension control'))
    noise=np.array([np.random.default_rng(seed_for(config['master_seed'],'C_capacity',row.dataset_id,row.series_id)).normal(size=5) for row in c.itertuples()])
    x=np.column_stack([c[base].to_numpy(),noise])
    pred,fold,model=crossfit_risk(x,c.MASE,c.dataset_id,c.series_id,config['ridge_alphas'],config['development_folds'],protocol['seed'])
    np.testing.assert_array_equal(fold,c.outer_fold)
    metrics=dict(method='context_passive_plus5_independent_features',features=x.shape[1],
                 **audit_metrics(pred,c.MASE),risk_MSE=float(np.mean((pred-c.MASE)**2)))
    if write_new:
        pd.DataFrame([metrics]).to_csv(root/'C_capacity_metrics.csv',index=False)
        pd.DataFrame({'window_id':c.window_id,'prediction':pred}).to_csv(root/'C_capacity_predictions.csv',index=False)
        atomic_json(root/'C_capacity_complete.json',dict(status='complete',models=model,metrics=metrics))
    saved=pd.read_csv(root/'C_capacity_predictions.csv')
    assert saved.window_id.tolist()==c.window_id.tolist()
    np.testing.assert_allclose(pred,saved.prediction,rtol=1e-11,atol=1e-12)
    original=json.loads((root/'C_capacity_complete.json').read_text())['metrics']
    for k,v in metrics.items():
        if isinstance(v,(float,int)):np.testing.assert_allclose(v,original[k],rtol=1e-11,atol=1e-12)
        else:assert v==original[k]
    cohort=pd.read_csv(root/'D_aurc_contributions.csv');graphs=pd.read_csv(root/'D_order_threshold_graphs.csv')
    mst=pd.read_csv(root/'D_mst_passive.csv');rows=[]
    for dataset,g in mst.groupby('dataset'):
        ids=sorted(g.id);y=cohort[cohort.dataset.eq(dataset)].set_index('id').loc[ids].loss.to_numpy()
        graph=graphs[(graphs.dataset==dataset)&(graphs.multiplier==1)&(graphs.permutation==0)].set_index('id').loc[ids]
        scores={'native_SGA':graph.score.to_numpy(),'base_graph_only':graph.base_score.to_numpy(),
                'entropy_graph_only':graph.entropy_score.to_numpy(),'MST':g.set_index('id').loc[ids].mst_mean.to_numpy(),
                'SD':g.set_index('id').loc[ids].sd.to_numpy(),
                'MC_risk':np.array([store.read('D_'+dataset+'_'+sid)['passive_risk'] for sid in ids])}
        for method,score in scores.items():rows.append(dict(dataset=dataset,method=method,**audit_metrics(score,y)))
    actual=pd.DataFrame(rows)
    if write_new:
        if (root/'D_panel_comparators.csv').exists():raise FileExistsError('Panel comparator export already exists')
        actual.to_csv(root/'D_panel_comparators.csv',index=False)
    saved=pd.read_csv(root/'D_panel_comparators.csv')
    assert actual[['dataset','method']].equals(saved[['dataset','method']])
    np.testing.assert_allclose(actual.select_dtypes('number'),saved.select_dtypes('number'),rtol=1e-11,atol=1e-12)
    print('CAPACITY_AND_PANEL_REPLAY_COMPLETE',len(rows))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    p.add_argument('--write-new',action='store_true');a=p.parse_args();main(a.root,a.write_new)
