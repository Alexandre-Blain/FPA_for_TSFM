"""Stable task-risk review, including a strong unbiased passive HT control.

This is scalar numerical stabilization/control variates, not a trajectory
shape/recentering experiment. Acquisition diagnostics are preserved separately.
"""
from __future__ import annotations
import numpy as np
from chronos_methodological import probability_weights
from chronos_task_risk import (conditional_loss_components,passive_loss_components,
    functional_loss,labels_checked)


def stable_between(ma,mb,masses):
    a,b=np.asarray(ma,float),np.asarray(mb,float);q=probability_weights(masses,len(a))
    if b.shape!=a.shape or a.ndim!=1 or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('Aligned finite means required')
    # Exact same weighted cross covariance; remove large origins before products.
    a=a-a[0];b=b-b[0]
    return float(q@(a*b)-(q@a)*(q@b))


def stable_loss_components(blocks,masses):
    result=conditional_loss_components(blocks,masses)
    q=probability_weights(masses,len(blocks));a=result['r_g_A'];b=result['r_g_B']
    result['legacy_between']=float(q@(a*b)-(q@a)*(q@b))
    result['between']=stable_between(result['r_g_A'],result['r_g_B'],masses)
    result['total']=result['between']+result['within']
    result['S_loss']=result['between']/result['total'] if result['total']>1e-12 else np.nan
    return result


def passive_control_variate(a,la,b,lb,masses,baseline):
    """Fixed pre-acquisition baseline t: m_g=t+mean(I_g*(Z-t)/q_g).

    Conditional on forecast pool and t this is unbiased for every group mean,
    including absent groups. Weighted sum equals the natural mean. Independent
    block products unbiasedly estimate V_between. A constant loss equal to t
    has exactly zero estimated between variance, unlike uncentered HT noise.
    """
    a,b=np.asarray(a,float),np.asarray(b,float);q=probability_weights(masses,len(masses))
    if not np.isfinite(baseline):raise ValueError('Finite fixed independent baseline required')
    result=passive_loss_components(a,la,b,lb,q)
    la=labels_checked(la,len(a),len(q));lb=labels_checked(lb,len(b),len(q))
    da=np.bincount(la,weights=a-baseline,minlength=len(q))/(len(a)*q)
    db=np.bincount(lb,weights=b-baseline,minlength=len(q))/(len(b)*q)
    result['legacy_between']=result['between'];result['between']=stable_between(da,db,q)
    result['within']=result['total']-result['between']
    result['S_loss']=result['between']/result['total'] if result['total']>1e-12 else np.nan
    result['r_g_HT']=baseline+(da+db)/2
    result['r_q_SE']=float(np.sqrt(result['total']/(len(a)+len(b))))
    result['control_variate_baseline']=float(baseline)
    result['scope']='Baseline from common forecast pool, fixed before independent scoring draws; absent-stratum HT target unchanged, no observed-group renormalization.'
    return result


def reviewed_features(c,point,natural,mc,forced,group_labels,masses,token_ids,sga,sga_strong):
    from collect_chronos_task_risk import features
    row,legacy=features(c,point,natural,mc,forced,group_labels,masses,token_ids,sga,sga_strong)
    components={};d=c.window['seasonal_scale']
    for name,start in [('full',0),('post',1)]:
        z=[functional_loss(a['values'],point,d,start) for a in forced]
        labs=[group_labels[c.labels(a)] for a in forced]
        groups=[[z[b][labs[b]==g] for b in (0,1)] for g in range(len(masses))]
        fpa=stable_loss_components(groups,masses)
        baseline=float(functional_loss(natural,point,d,start).mean())
        zm=[functional_loss(a['values'],point,d,start) for a in mc]
        passive=passive_control_variate(zm[0],group_labels[c.labels(mc[0])],zm[1],group_labels[c.labels(mc[1])],masses,baseline)
        components[name]=dict(forced=fpa,passive=passive)
        row[f'legacy_fpa_between_{name}']=fpa['legacy_between']
        row[f'legacy_passive_between_{name}']=legacy[name]['passive']['between']
        row.update({f'fpa_between_{name}':fpa['between'],f'fpa_total_{name}':fpa['total'],f'fpa_S_{name}':fpa['S_loss'],
            f'passive_between_{name}':passive['between']})
    means=[]
    for a in forced:
        labs=group_labels[c.labels(a)]
        means.append(np.array([((a['values'][labs==g,1:].astype(float)-point[1:])/d).mean(0) for g in range(len(masses))]))
    row['legacy_post_vector_between']=row['post_vector_between']
    row['post_vector_between']=float(np.mean([stable_between(means[0][:,j],means[1][:,j],masses) for j in range(len(point)-1)]))
    return row,components
