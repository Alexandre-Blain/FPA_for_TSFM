"""Small-cloud persistent homology and fixed probes, using NumPy only.

This reference implementation is deliberately bounded to twelve points. It
computes H0/H1 over F2 from the full Rips 2-skeleton, without projections or
an optimized PH dependency. It is not a large-cloud production algorithm.
"""
from __future__ import annotations

from itertools import combinations
import numpy as np


def pair_distances(points):
    x = np.asarray(points, dtype=float)
    if x.ndim != 2 or not np.isfinite(x).all() or len(x) < 2:
        raise ValueError('At least two finite points required')
    return np.linalg.norm(x[:, None] - x[None, :], axis=2)


def _checked_distances(distances):
    d = np.asarray(distances, dtype=float)
    if d.ndim != 2 or d.shape[0] != d.shape[1] or not 2 <= len(d) <= 12:
        raise ValueError('Square distance matrix, 2..12 points required')
    if not np.isfinite(d).all() or np.any(d < 0) or not np.allclose(d, d.T, atol=1e-12, rtol=0) or np.any(np.diag(d) != 0):
        raise ValueError('Finite symmetric nonnegative distances with zero diagonal required')
    return d


def rips_barcodes(distances):
    """Finite positive H0/H1 intervals; threshold means maximum edge length.

    Faces precede cofaces at equal filtration values. Zero-length intervals
    and the essential H0 interval are excluded. Triangles suffice to kill H1;
    no higher-dimensional simplices or representative cycles are returned.
    """
    d = _checked_distances(distances)
    simplices = []
    for size in (1, 2, 3):
        for s in combinations(range(len(d)), size):
            value = max((d[i, j] for i, j in combinations(s, 2)), default=0.)
            simplices.append((float(value), size - 1, s))
    simplices.sort()
    index = {s: i for i, (_, _, s) in enumerate(simplices)}
    reduced, owner, bars = {}, {}, {0: [], 1: []}
    tolerance = 1e-12 * max(1., float(d.max()))
    for j, (death, dim, simplex) in enumerate(simplices):
        column = set() if dim == 0 else {index[face] for face in combinations(simplex, len(simplex) - 1)}
        while column and max(column) in owner:
            column ^= reduced[owner[max(column)]]
        reduced[j] = column
        if column:
            low = max(column)
            owner[low] = j
            birth, homology_dim, _ = simplices[low]
            if homology_dim in bars and death - birth > tolerance:
                bars[homology_dim].append((birth, death))
    return {k: np.asarray(sorted(v), dtype=float).reshape(-1, 2) for k, v in bars.items()}


def mst_lengths(distances):
    """Independent Kruskal reference; finite H0 deaths equal these lengths."""
    d = _checked_distances(distances)
    parent = list(range(len(d)))
    def find(i):
        while parent[i] != i:
            i = parent[i]
        return i
    lengths = []
    for value, i, j in sorted((d[i, j], i, j) for i, j in combinations(range(len(d)), 2)):
        u, v = find(i), find(j)
        if u != v:
            parent[u] = v
            lengths.append(value)
    return np.asarray(lengths, dtype=float)


def lifetime_summary(bars):
    a = np.asarray(bars, dtype=float).reshape(-1, 2)
    life = a[:, 1] - a[:, 0]
    total = float(life.sum())
    if total == 0:
        return np.zeros(3)
    p = life / total
    return np.array([total, life.max(), -np.sum(p * np.log(p))])


def cloud_descriptors(points, greedy_index):
    """Candidate-indexed geometry and deletion summaries at one common scale.

    A global cloud descriptor alone cannot rank candidates in that cloud.
    Deleting a candidate defines a target-free candidate-specific summary.
    Its signed change is retained; it is not an influence or causal estimate.
    """
    x = np.asarray(points, dtype=float)
    d = pair_distances(x)
    _checked_distances(d)
    if len(x) < 3 or not 0 <= greedy_index < len(x):
        raise ValueError('At least three points and valid greedy index required')
    scale = float(np.median(d[np.triu_indices(len(x), 1)]))
    if scale <= 0:
        raise ValueError('Positive cloud median pair distance required')
    normalized = d / scale
    bars = rips_barcodes(normalized)
    mst = mst_lengths(normalized)
    np.testing.assert_allclose(np.sort(bars[0][:, 1]), np.sort(mst[mst > 1e-12 * max(1., normalized.max())]), atol=1e-12)
    base = {k: lifetime_summary(v) for k, v in bars.items()}
    centered = x - x.mean(0)
    eigenvalues = np.linalg.svd(centered, compute_uv=False) ** 2
    fractions = eigenvalues / eigenvalues.sum()
    anisotropy = float(fractions.max())
    effective_rank = float(1. / np.sum(fractions ** 2))
    norms = np.linalg.norm(x, axis=1)
    if np.any(norms == 0):
        raise ValueError('Nonzero states required for cosine distance')
    cos = 1. - (x @ x[greedy_index]) / (norms * norms[greedy_index])
    result = []
    for i in range(len(x)):
        sub = np.delete(np.delete(normalized, i, axis=0), i, axis=1)
        deleted = rips_barcodes(sub)
        deleted_mst = mst_lengths(sub)
        np.testing.assert_allclose(np.sort(deleted[0][:, 1]), np.sort(deleted_mst[deleted_mst > 1e-12 * max(1., sub.max())]), atol=1e-12)
        neighbor = np.sort(np.delete(normalized[i], i))
        row = dict(hidden_l2=float(d[i, greedy_index]), hidden_cosine=float(cos[i]),
                   relative_l2=float(d[i, greedy_index] / norms[greedy_index]),
                   unit_chord=float(np.linalg.norm(x[i]/norms[i]-x[greedy_index]/norms[greedy_index])),
                   norm_ratio=float(norms[i]/norms[greedy_index]),
                   centered_radius=float(np.linalg.norm(centered[i]) / scale),
                   anisotropy=anisotropy, effective_rank=effective_rank)
        row.update({f'neighbor_{j+1}': float(v) for j, v in enumerate(neighbor)})
        for k in (0, 1):
            delta = base[k] - lifetime_summary(deleted[k])
            row.update({f'h{k}_delete_{name}': float(v) for name, v in zip(('total', 'max', 'entropy'), delta)})
        result.append(row)
    return result, {'scale': scale, 'h0': bars[0].tolist(), 'h1': bars[1].tolist(),
                    'mst_lengths': mst.tolist(), 'anisotropy': anisotropy,
                    'effective_rank': effective_rank, 'distances': d}


def q50_numpy(logits, first_value_token=2):
    """Valid numeric mask, T1, top-k50 including ties, top-p1; not p_sel."""
    x = np.asarray(logits, float)
    if x.ndim != 1 or len(x) < first_value_token + 50 or not np.isfinite(x).all():
        raise ValueError('Finite vocabulary logits required')
    valid = x[first_value_token:]
    cutoff = np.partition(valid, len(valid) - 50)[len(valid) - 50]
    keep = valid >= cutoff
    p = np.zeros_like(x)
    a = np.exp(valid[keep] - valid[keep].max())
    p[np.where(keep)[0] + first_value_token] = a / a.sum()
    return p


def numeric_w1_and_js(p, q, grid):
    p, q = map(lambda x: np.asarray(x, dtype=float), (p, q))
    grid = np.asarray(grid, dtype=float)
    widths = np.full(len(p)-1, float(grid)) if grid.ndim == 0 else np.diff(grid)
    if p.shape != q.shape or p.ndim != 1 or np.any(p < 0) or np.any(q < 0) or not np.isclose(p.sum(), 1.) or not np.isclose(q.sum(), 1.) or widths.shape != (len(p)-1,) or not np.isfinite(widths).all() or np.any(widths < 0):
        raise ValueError('Normalized probabilities and a monotone numerical grid required')
    middle = (p + q) / 2
    js = 0.
    for a in (p, q):
        use = a > 0
        js += .5 * np.sum(a[use] * np.log(a[use] / middle[use]))
    return float(np.abs(np.cumsum(p-q)[:-1]) @ widths), float(js)


def fixed_ridge(train_x, train_y, test_x, penalty=1.):
    """No target clipping, tuned parameters, test-fitted scaling or intercept penalty."""
    x, y, test = map(lambda a: np.asarray(a, dtype=float), (train_x, train_y, test_x))
    if x.ndim != 2 or test.ndim != 2 or x.shape[1] != test.shape[1] or y.shape != (len(x),) or penalty <= 0:
        raise ValueError('Compatible features/targets and positive penalty required')
    if not all(np.isfinite(a).all() for a in (x, y, test)):
        raise ValueError('Finite inputs required')
    mean, scale = x.mean(0), x.std(0)
    scale = np.where(scale > 1e-12, scale, 1.)
    z, t = (x - mean) / scale, (test - mean) / scale
    center = y.mean()
    coef = np.linalg.solve(z.T @ z + penalty * np.eye(z.shape[1]), z.T @ (y - center))
    return center + t @ coef, {'mean': mean.tolist(), 'scale': scale.tolist(),
                               'coef': coef.tolist(), 'intercept': float(center), 'penalty': penalty}


def layer_product_metric(candidate_layer_states):
    """Direct-sum metric from within-layer distances, never cross-layer points.

    Input axes are candidates, fixed layers, coordinates. Equal layer weights
    and positive cloud-median scales are target-free. Independent orthogonal
    coordinate changes and uniform rescaling within each layer leave the
    result unchanged. This defines geometry; it does not assert layerwise
    semantic alignment, a manifold, persistent topology or causal influence.
    """
    x = np.asarray(candidate_layer_states, dtype=float)
    if x.ndim != 3 or len(x) < 2 or x.shape[1] < 1 or not np.isfinite(x).all():
        raise ValueError('Finite candidate/layer/coordinate array required')
    layer_distances = np.stack([pair_distances(x[:, l]) for l in range(x.shape[1])])
    indices = np.triu_indices(len(x), 1)
    scales = np.median(layer_distances[:, indices[0], indices[1]], axis=1)
    if np.any(scales <= 0):
        raise ValueError('Every predefined layer needs a positive cloud scale')
    normalized = layer_distances / scales[:, None, None]
    return np.sqrt(np.mean(normalized ** 2, axis=0)), scales
