"""Exact observed/unobserved walk contribution to a fixed SGA DAG score."""
from __future__ import annotations
import numpy as np
from chronos_discovery import dtw_distance


def weighted_walk_audit(parents,weights,traces,alpha=.1):
    w=np.asarray(weights,float)
    if len(parents)!=len(w) or not np.isfinite(w).all() or np.any(w<0):
        raise ValueError('Aligned nonnegative node weights required')
    values={};visiting=set()
    def centrality(i):
        if i in values:return values[i]
        if i in visiting:raise ValueError('Graph is not acyclic')
        visiting.add(i)
        values[i]=float(w[i]+alpha*sum(centrality(j) for j in parents[i]))
        visiting.remove(i);return values[i]
    total=sum(centrality(i) for i in range(len(w)));observed=set()
    for trace in traces:
        for a,b in zip(trace,trace[1:]):
            if a not in parents[b]:raise ValueError('Observed trace is not a graph walk')
        for start in range(len(trace)):
            for stop in range(start+1,len(trace)+1):observed.add(tuple(trace[start:stop]))
    known=sum(float(w[path[0]])*alpha**(len(path)-1) for path in observed)
    if known>total+1e-9:raise ValueError('Observed walk weight exceeds all graph walks')
    return dict(graph_score=total,observed_walk_weight=known,unobserved_walk_weight=total-known,
                unobserved_walk_weight_fraction=(total-known)/total if total else None,
                observed_distinct_subwalks=len(observed))


def fixed_pool_walk_audit(paths,entropy,scale,threshold=.25):
    paths=np.asarray(paths,float);entropy=np.asarray(entropy,float)
    if paths.ndim!=2 or paths.shape!=entropy.shape or paths.shape[1]%4:
        raise ValueError('Aligned full slices required')
    nodes=[dict(layer=-1,representative=None,parents=set(),entropy=[])];traces=[]
    for path,ent in zip(paths,entropy):
        previous=0;trace=[0]
        for layer,start in enumerate(range(0,paths.shape[1],4)):
            segment=path[start:start+4]/max(abs(scale),1e-4)
            found=next((i for i,n in enumerate(nodes) if n['layer']==layer and
                        dtw_distance(n['representative'],segment)/4<=threshold),None)
            if found is None:
                found=len(nodes);nodes.append(dict(layer=layer,representative=segment,parents=set(),entropy=[]))
            nodes[found]['parents'].add(previous);nodes[found]['entropy'].append(float(ent[start:start+4].mean()))
            previous=found;trace.append(found)
        traces.append(trace)
    weights=[1+float(np.mean(n['entropy'])) if n['entropy'] else 1. for n in nodes]
    return weighted_walk_audit([n['parents'] for n in nodes],weights,traces)
