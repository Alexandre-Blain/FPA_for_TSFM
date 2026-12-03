"""Target-free representations of existing H1 paths, versioned for the sprint."""
from __future__ import annotations

import numpy as np
from chronos_distances import empirical_w1_by_horizon, energy_distance_v
from chronos_incremental import future_events
from chronos_methodological import variance_components, probability_weights


def grouped_records(records, fork):
    """Return exhaustive groups as explicit independent [block0,block1]."""
    b=fork['b']; tokens=list(fork['selected_tokens'])
    if fork['residual_mass']>0:tokens.append(None)
    groups=[];weights=[]
    for token in tokens:
        role='residual' if token is None else 'conditional'
        pair=sorted([(m,a) for m,a in records if m['identity']['role']==role and m['identity']['position']==b and m['identity'].get('token')==token],key=lambda x:x[0]['identity']['block'])
        if [m['identity']['block'] for m,a in pair]!=[0,1] or any(len(a['values'])!=20 for m,a in pair):
            raise ValueError(f'Missing independent N20 blocks at position {b}, token {token}')
        groups.append(pair);weights.append(fork['residual_mass'] if token is None else fork['probabilities'][str(token)])
    probability_weights(weights,len(groups))
    return tokens,np.asarray(weights),groups


def represent_fork(records, fork, context, greedy, point):
    """Full/fixed22, matched N20 null, event and scalar consequence features.

    late_mean_downside and terminal direction exclude the forced coordinate at
    all available b<=9. The original excursion events are kept separate.
    All values are target-free. Prefix weighting is a sensitivity descriptor,
    not an exhaustive natural mixture across overlapping prefix positions.
    """
    c,g,p=map(lambda a:np.asarray(a,float),(context,greedy,point))
    iqr=float(np.subtract(*np.percentile(c,[75,25])))
    if not np.isfinite(iqr) or iqr<=1e-12:raise ValueError('Positive context IQR required')
    b=fork['b']
    if not 0<=b<=9 or g.shape!=(32,) or p.shape!=(32,):raise ValueError('H32 and b0..9 required')
    tokens,w,groups=grouped_records(records,fork); gi=tokens.index(fork['greedy'])
    arrays=[np.concatenate([a['values'] for _,a in pair]) for pair in groups]
    reference=arrays[gi]; qevents=[future_events(a,c,g) for a in arrays]
    event_means=np.array([a.mean(0) for a in qevents]);event_ref=event_means[gi]
    null=[a['values'] for m,a in records if m['identity']['role']=='null' and m['identity']['position']==b]
    if len(null)!=1 or len(null[0])!=20:raise ValueError('Missing independent same-token N20 control')
    result={'b':b,'prefix_mass':fork['greedy_prefix_mass'],
            'residual_mass':fork['residual_mass'],'event_probability':w@event_means}
    for support,end in [('fixed22',b+23),('full',32)]:
        unweighted=[];weighted=0.;matched=[];ed=0.;profile_weighted=np.zeros(end-b-1)
        for j,a in enumerate(arrays):
            if j==gi:continue
            profile=empirical_w1_by_horizon(reference[:,b+1:end],a[:,b+1:end])/iqr
            weighted+=w[j]*profile.mean();profile_weighted+=w[j]*profile
            ed+=w[j]*energy_distance_v(reference[:,b+1:end],a[:,b+1:end])/iqr
            # Residual included in weighted representation, excluded from the
            # historical unweighted selected-token comparison.
            if tokens[j] is not None:
                unweighted.append(profile.mean())
                matched.append(empirical_w1_by_horizon(reference[:20,b+1:end],a[:20,b+1:end]).mean()/iqr)
        result.update({f'W1_weighted_{support}':float(weighted),f'W1_unweighted_{support}':float(np.mean(unweighted)) if unweighted else 0.,
                       f'ED_weighted_{support}':float(ed),
                       f'W1_matched20_{support}':float(np.mean(matched)) if matched else 0.,
                       f'null20_{support}':float(empirical_w1_by_horizon(reference[:20,b+1:end],null[0][:,b+1:end]).mean()/iqr)})
    result['event_E3_gap']=float(w@abs(event_means[:,2]-event_ref[2]))
    result['event_mean_gap']=float(np.mean(w@abs(event_means-event_ref)))
    result['event_max_gap']=float(abs(event_means-event_ref).max())
    result['late_abs_deviation']=float(sum(v*np.mean(abs(a[:,24:32]-p[24:32]))/iqr for v,a in zip(w,arrays)))
    result['terminal_mean_gap']=float(sum(v*abs(a[:,31].mean()-reference[:,31].mean())/iqr for v,a in zip(w,arrays)))
    for name,function in [('late_mean',lambda a:(a[:,24:32].mean(1)-c[-1])/iqr),
                          ('event_E3',lambda a:future_events(a,c,g)[:,2].astype(float))]:
        components=variance_components([[function(a['values']) for _,a in pair] for pair in groups],w)
        result.update({f'{name}_{key}':value for key,value in components.items()})
    # Block0 consequences can select block1 production; no reference/test
    # outcomes are inputs. Pilot-selection replay pays all three block0 forks.
    for block in (0,1):
        ev=np.array([future_events(pair[block][1]['values'],c,g).mean(0) for pair in groups])
        result[f'event_E3_gap_block{block}']=float(w@abs(ev[:,2]-ev[gi,2]))
    result['generation_seconds']=float(sum(m['metadata']['generation_seconds'] for pair in groups for m,a in pair))
    result['null_seconds']=float(sum(m['metadata']['generation_seconds'] for m,a in records if m['identity']['role']=='null' and m['identity']['position']==b))
    result['block0_seconds']=float(sum(pair[0][0]['metadata']['generation_seconds'] for pair in groups))
    result['block1_seconds']=float(sum(pair[1][0]['metadata']['generation_seconds'] for pair in groups))
    return result
