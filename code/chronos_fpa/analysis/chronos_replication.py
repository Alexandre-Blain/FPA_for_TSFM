"""Full-token energy estimators for the prospective replication (offline).

Classical energy/kernel and inverse-probability identities; no novelty claim.
All path coordinates are already context-centered and IQR-normalized.
"""
from __future__ import annotations

import numpy as np
from chronos_consequence_information import weights
from chronos_full_token_information import coarsen_matrix, between


def distances(left, right):
    """RMS ground distance, bounded temporary storage, stable explicit differences."""
    left, right = np.asarray(left, float), np.asarray(right, float)
    if left.ndim != 2 or right.ndim != 2 or left.shape[1] != right.shape[1] or not left.shape[1]:
        raise ValueError('Matched nonempty path coordinates required')
    if not np.isfinite(left).all() or not np.isfinite(right).all():
        raise ValueError('Finite paths required')
    out = np.empty((len(left), len(right)))
    for start in range(0, len(left), 32):
        out[start:start+32] = np.linalg.norm(
            left[start:start+32, None, :] - right[None, :, :], axis=2) / np.sqrt(left.shape[1])
    return out


def kernel(left, right, pilot=None):
    d = distances(left, right)
    if pilot is None:
        a = np.linalg.norm(left, axis=1) / np.sqrt(left.shape[1])
        b = np.linalg.norm(right, axis=1) / np.sqrt(right.shape[1])
        return .5 * (a[:, None] + b[None, :] - d)
    return .5 * (distances(left, pilot).mean(1)[:, None]
                 + distances(right, pilot).mean(1)[None, :] - d
                 - distances(pilot, pilot).mean())


def validate_labels(labels, count, k):
    labels = np.asarray(labels)
    if (labels.shape != (count,) or not np.issubdtype(labels.dtype,np.integer)
            or np.any(labels < 0) or np.any(labels >= k)):
        raise ValueError('Every natural token needs its full-support label')
    return labels


def natural_estimators(left, labels0, right, labels1, q, pilot=None):
    """Three unbiased full-target comparators, including absent strata.

    Distance IPW: E[(1-I(W=W')/q(W))*rho(Y,Y')]=B.
    Kernel HT: 2E[(I/q-1)*k(Y,Y')]=B.
    Inclusion-adjusted conditional means have E[mean_i*I(N_i>0)/pi_i]=mu_i.
    Products use independent blocks, including independent empty-stratum events.
    """
    q = weights(q, len(q))
    a = validate_labels(labels0, len(left), len(q))
    b = validate_labels(labels1, len(right), len(q))
    d = distances(left, right)
    same = a[:, None] == b[None, :]
    coefficient = np.where(same, 1 / q[a, None], 0.) - 1
    if pilot is None:
        kval = .5 * ((np.linalg.norm(left, axis=1)/np.sqrt(left.shape[1]))[:, None]
                      + (np.linalg.norm(right, axis=1)/np.sqrt(right.shape[1]))[None, :] - d)
    else:
        kval = .5 * (distances(left, pilot).mean(1)[:, None]
                      + distances(right, pilot).mean(1)[None, :] - d
                      - distances(pilot, pilot).mean())
    coeff = []
    for labels in (a, b):
        # Stable for tiny probabilities; never renormalize observed labels.
        with np.errstate(divide='ignore'):
            inclusion = -np.expm1(len(labels) * np.log1p(-q))
        counts = np.bincount(labels, minlength=len(q))
        coeff.append((np.arange(len(q))[:, None] == labels[None, :]) /
                     (np.maximum(counts, 1) * inclusion)[:, None])
    matrix = coeff[0] @ kval @ coeff[1].T
    return dict(natural_ipw_distance=float(-np.mean(d * coefficient)),
                natural_ht_centered=float(2 * np.mean(kval * coefficient)),
                natural_poststratified=float(2 * (q @ np.diag(matrix) - q @ matrix @ q)),
                missing0=int(np.sum(np.bincount(a, minlength=len(q)) == 0)),
                missing1=int(np.sum(np.bincount(b, minlength=len(q)) == 0)))


def stratum_matrix(left, labels0, right, labels1, q, within_u=False):
    q = weights(q, len(q)); k = len(q)
    a = validate_labels(labels0, len(left), k); b = validate_labels(labels1, len(right), k)
    n0 = np.bincount(a, minlength=k); n1 = np.bincount(b, minlength=k)
    if np.any(n0 == 0) or np.any(n1 == 0):
        raise ValueError('Exhaustive forced sampling requires all strata')
    d = distances(left, right)
    c0 = (np.arange(k)[:, None] == a[None, :]) / n0[:, None]
    c1 = (np.arange(k)[:, None] == b[None, :]) / n1[:, None]
    matrix = c0 @ d @ c1.T
    if within_u:
        if not np.array_equal(a, b) or not np.array_equal(left, right) or np.any(n0 < 2):
            raise ValueError('Independent within-block reference needs >=2 per token')
        ix = np.diag_indices(k)
        matrix[ix] *= n0 / (n0 - 1)
    return matrix


def forced_estimate(left, labels0, right, labels1, q):
    return between(stratum_matrix(left, labels0, right, labels1, q), q)


def partition_labels(tokens, q, greedy, explicit_count=None, retained_mass=None):
    """Greedy first; descending exact q, token-ID ties; remaining single group."""
    tokens = np.asarray(tokens, int); q = weights(q, len(tokens))
    g = int(np.flatnonzero(tokens == greedy)[0])
    order = [g] + sorted((i for i in range(len(tokens)) if i != g),
                         key=lambda i: (-q[i], tokens[i]))
    if retained_mass is not None:
        count = int(np.searchsorted(np.cumsum(q[order]), retained_mass, side='left') + 1)
    else:
        count = min(int(explicit_count), len(tokens))
    count = min(count, len(tokens)); labels = np.full(len(tokens), count, int)
    for label, i in enumerate(order[:count]):
        labels[i] = label
    if count == len(tokens):
        labels = labels.copy()  # no empty residual
    return labels, float(q[order[:count]].sum())


def resolution_estimates(left, labels0, right, labels1, q, coarse_labels, within_u=False):
    matrix = stratum_matrix(left, labels0, right, labels1, q, within_u)
    coarse, mass = coarsen_matrix(matrix, q, coarse_labels)
    full = between(matrix, q); low = between(coarse, mass)
    total = float(np.asarray(q) @ matrix @ np.asarray(q))
    return dict(full=full, coarse=low, loss=full-low, total=total,
                full_ratio=full/total if total > 0 else float('nan'),
                loss_ratio=(full-low)/total if total > 0 else float('nan'),
                retention=low/full if abs(full) > 1e-12 else float('nan'))


def allocation_weights(pilot, labels, q, uniform_mix=.25):
    """One fixed two-stage rule: regularized empirical influence allocation.

    Pilot and final draws are disjoint. The 25% uniform floor and q-only fallback
    prevent estimated zero variances from deleting any positive-q token.
    """
    q = weights(q, len(q)); labels = validate_labels(labels, len(pilot), len(q))
    d = distances(pilot, pilot); means = []
    for i in range(len(q)):
        if np.sum(labels == i) < 2:
            raise ValueError('At least two independent pilot paths per token')
        means.append(d[:, labels == i].mean(1))
    means = np.asarray(means).T; mixture = means @ q
    sd = np.array([np.std((mixture-means[:, i])[labels == i], ddof=1)
                   for i in range(len(q))])
    score = q * sd
    if score.sum() <= 1e-14:
        score = q.copy()
    return (1-uniform_mix) * score / score.sum() + uniform_mix / len(q)


def integer_allocation(total, proportions, minimum=2):
    p = weights(proportions, len(proportions)); total = int(total)
    if total < minimum * len(p):
        raise ValueError('Budget cannot cover full support with declared minimum')
    real = (total-minimum*len(p))*p; n = np.floor(real).astype(int) + minimum
    order = np.argsort(-(real-np.floor(real)), kind='stable')
    n[order[:total-int(n.sum())]] += 1
    return n


def corrected_squared_error(estimate, reference0, reference1):
    """Signed unbiased MSE estimate, if all three estimators are independent."""
    return (np.asarray(estimate)-np.asarray(reference0)) * (np.asarray(estimate)-np.asarray(reference1))


def validate_independent_streams(reference_records, benchmark_records):
    """Audit distinct finalized objects and effective CPU RNG seeds, not independence proof."""
    ref_ids={m['task_id'] for m,_ in reference_records}
    bench_ids={m['task_id'] for m,_ in benchmark_records}
    if ref_ids & bench_ids:
        raise ValueError('Reference and benchmark share a raw model-draw object')
    records=reference_records+benchmark_records
    seeds=[int(m['metadata']['rng']['seed']) & 0xffffffff for m,_ in records]
    if len(seeds)!=len(set(seeds)):
        raise ValueError('Reference/benchmark effective32 RNG alias')
    return dict(reference_objects=len(ref_ids),benchmark_objects=len(bench_ids),
                distinct_effective32=len(seeds),shared_objects=0)
