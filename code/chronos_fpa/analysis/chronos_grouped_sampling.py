"""Exact group mixtures and pre-outcome fixed count admission; no model imports."""
from __future__ import annotations
import numpy as np
from chronos_consequence_information import weights
from chronos_numerical_partitions import canonical_labels
from chronos_replication import integer_allocation

class BudgetCoverageError(RuntimeError):
    """Independent pilot cannot fit exact coverage within the frozen time band."""


def group_distribution(q,labels):
    q=weights(q,len(q));labels=canonical_labels(labels)
    if labels.shape!=q.shape:raise ValueError('Aligned exhaustive partition required')
    return np.bincount(labels,weights=q)


def group_tokens(tokens,q,labels,counts,rng):
    tokens=np.asarray(tokens);q=weights(q,len(q));labels=canonical_labels(labels);mass=group_distribution(q,labels);counts=np.asarray(counts)
    if tokens.shape!=q.shape or len(np.unique(tokens))!=len(tokens) or not np.issubdtype(tokens.dtype,np.integer) or counts.shape!=mass.shape or not np.issubdtype(counts.dtype,np.integer) or np.any(counts<1):raise ValueError('Distinct token IDs and positive integer count per group required')
    selected=[];groups=[]
    for g,n in enumerate(counts):
        ix=np.flatnonzero(labels==g);selected.extend(rng.choice(tokens[ix],size=int(n),p=q[ix]/mass[g]));groups.extend([g]*int(n))
    return np.array(selected,dtype=np.int64),np.array(groups,dtype=np.int64)


def frozen_counts(remaining_seconds,seconds_per_path,groups,target_seconds=16.,maximum=512,minimum=2):
    """Independent pilot only: paired batches, exact-minimum partial-batch repair."""
    if not np.isfinite(remaining_seconds) or not np.isfinite(seconds_per_path) or seconds_per_path<=0 or groups<1:raise ValueError('Finite pilot costs and positive groups required')
    n=min(int(np.floor(max(0.,remaining_seconds)/(2*seconds_per_path*32)))*32,maximum)
    required=minimum*groups;fallback=False
    if n<required:
        if 2*required*seconds_per_path<=remaining_seconds+.25*target_seconds:n=required;fallback=True
        else:raise BudgetCoverageError('Exact minimum coverage exceeds frozen upper time band')
    return integer_allocation(n,np.ones(groups)/groups,minimum),fallback
