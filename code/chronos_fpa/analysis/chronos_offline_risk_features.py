"""Target-free context/signal features and source-grouped risk prediction.

Historical captures are development. No future, target, or fitted population
statistics enter feature extraction. Ridge preprocessing is fitted per fold.
"""
from __future__ import annotations

from itertools import permutations
import hashlib
import numpy as np
from chronos_task_risk import fit_raw_risk,predict_risk


def context_signal(context,scale,lag):
    x=np.asarray(context,float)
    if x.ndim!=1 or len(x)<8 or not np.isfinite(x).all() or scale<=0:
        raise ValueError('Finite historical context and positive scale required')
    z=x-x.mean();power=abs(np.fft.rfft(z))**2;power=power[1:]
    prob=power/power.sum() if power.sum()>0 else np.zeros(len(power))
    entropy=-float(np.sum(prob[prob>0]*np.log(prob[prob>0])))/np.log(len(power))
    triples=np.lib.stride_tricks.sliding_window_view(x,3)
    order=np.argsort(triples,axis=1,kind='stable')
    _,count=np.unique(order,axis=0,return_counts=True);p=count/count.sum()
    pe=-float(np.sum(p*np.log(p)))/np.log(6)
    acf=lambda k:float(np.corrcoef(x[:-k],x[k:])[0,1]) if k<len(x)-1 and np.std(x[:-k])>0 and np.std(x[k:])>0 else 0.
    return dict(ctx_std=float(x.std()/scale),ctx_diff=float(np.std(np.diff(x))/scale),
                ctx_acf1=acf(1),ctx_acfseason=acf(int(lag)),ctx_spectral_entropy=entropy,
                ctx_permutation_entropy=pe,ctx_tied_triples=float(np.mean(np.any(np.diff(np.sort(triples,axis=1),axis=1)==0,axis=1))),
                ctx_trend=float((x[-len(x)//4:].mean()-x[:len(x)//4].mean())/scale),
                ctx_zero_fraction=float(np.mean(x==0)))


def future_signal(paths,scale):
    if not np.isfinite(scale) or scale<=0:raise ValueError('Positive fixed historical scale required')
    x=np.asarray(paths,float)/scale
    if x.ndim!=2 or len(x)<2 or x.shape[1]!=32 or not np.isfinite(x).all():
        raise ValueError('At least two fixed H32 natural trajectories required')
    original=x.copy();bands=[]
    for _ in range(5):
        detail=(x[:,::2]-x[:,1::2])/np.sqrt(2)
        bands.append(float(np.mean(np.sum(detail**2,axis=1))))
        x=(x[:,::2]+x[:,1::2])/np.sqrt(2)
    pair=np.linalg.norm(original[:,None]-original[None,:],axis=-1)/np.sqrt(32)
    pair=pair[~np.eye(len(original),dtype=bool)]
    covariance=np.cov(original,rowvar=False);eigen=np.linalg.eigvalsh(covariance)
    result={f'band_energy{i}':v for i,v in enumerate(bands)}
    result.update(path_diversity=float(pair.mean()),path_distance90=float(np.quantile(pair,.9)),
                  covariance_concentration=float(max(eigen[-1],0)/eigen.clip(0).sum()) if eigen.clip(0).sum()>1e-15 else 0.,
                  path_abs_increment=float(np.mean(abs(np.diff(original,axis=1)))))
    return result


def source_folds(datasets,sources,folds=4,seed=2026120922):
    ds=np.asarray(datasets);ss=np.asarray(sources);result=np.full(len(ds),-1,int)
    for d in np.unique(ds):
        members=np.unique(ss[ds==d])
        members=sorted(members,key=lambda s:hashlib.sha256(f'{seed}|{d}|{s}'.encode()).hexdigest())
        for i,s in enumerate(members):result[(ds==d)&(ss==s)]=i%folds
    if np.min(result)<0:raise ValueError('Unassigned group')
    return result


def crossfit_risk(x,loss,datasets,sources,alphas,folds=4,seed=2026120922):
    x=np.asarray(x,float);y=np.asarray(loss,float)
    assignment=source_folds(datasets,sources,folds,seed);prediction=np.full(len(y),np.nan);models=[]
    for fold in range(folds):
        test=assignment==fold;validation=assignment==(fold+1)%folds
        train=~(test|validation)
        if min(train.sum(),validation.sum(),test.sum())<2:raise ValueError('Insufficient independent groups')
        model=fit_raw_risk(x[train],y[train],x[validation],y[validation],alphas)
        prediction[test]=predict_risk(model,x[test])[0]
        models.append(dict(fold=fold,train=int(train.sum()),validation=int(validation.sum()),
                           evaluation=int(test.sum()),alpha=model['alpha'],model=model))
    return prediction,assignment,models
