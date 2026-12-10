"""Finite-law sequential revelation and independent-replicate estimators.

No model, dataset or network imports. Outcomes remain fixed across prefixes.
Natural-prefix averages and fixed-prefix effects are different estimands.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
import numpy as np


@dataclass
class FiniteLaw:
    name: str
    bits: np.ndarray
    probability: np.ndarray
    paths: np.ndarray
    outcome: np.ndarray

    def __post_init__(self):
        self.bits = np.asarray(self.bits, int)
        self.probability = np.asarray(self.probability, float)
        self.paths = np.asarray(self.paths, float)
        self.outcome = np.asarray(self.outcome, float)
        if (self.bits.ndim != 2 or self.paths.shape != self.bits.shape
                or self.outcome.shape != (len(self.bits),)
                or self.probability.shape != self.outcome.shape
                or np.any(self.probability <= 0)
                or not np.isclose(self.probability.sum(), 1)
                or not np.isfinite(self.paths).all()
                or not np.isfinite(self.outcome).all()):
            raise ValueError('Finite complete law with positive leaf masses required')

    @property
    def horizon(self):
        return self.bits.shape[1]

    def labels(self, t):
        if not 0 <= t <= self.horizon:
            raise ValueError('Prefix outside horizon')
        return self.bits[:, :t] @ (2 ** np.arange(t - 1, -1, -1))

    def groups(self, t):
        labels = self.labels(t)
        return [(int(g), np.flatnonzero(labels == g), float(self.probability[labels == g].sum()))
                for g in np.unique(labels)]

    def draw(self, t, labels, uniforms):
        """Inverse conditional CDF in the fixed leaf order, preserving marginals."""
        labels, uniforms = np.broadcast_arrays(labels, uniforms)
        if np.any((uniforms < 0) | (uniforms >= 1)):
            raise ValueError('Uniforms must be in [0,1)')
        result = np.empty(labels.shape, dtype=int)
        available = dict((g, (ix, mass)) for g, ix, mass in self.groups(t))
        for g in np.unique(labels):
            if int(g) not in available:
                raise ValueError('Impossible prefix')
            ix, mass = available[int(g)]
            cdf = np.cumsum(self.probability[ix] / mass)
            cdf[-1] = 1.
            mask = labels == g
            result[mask] = ix[np.searchsorted(cdf, uniforms[mask], side='right')]
        return result

    def profile(self, distributional=False):
        p = self.probability
        if distributional:
            distance = np.linalg.norm(self.paths[:, None] - self.paths[None, :], axis=-1)
        result = []
        for t in range(self.horizon + 1):
            within = 0.
            for _, ix, mass in self.groups(t):
                q = p[ix] / mass
                if distributional:
                    within += mass * float(q @ distance[np.ix_(ix, ix)] @ q) / 2
                else:
                    z = self.outcome[ix]
                    within += mass * float(q @ (z - q @ z) ** 2)
            result.append(within)
        return np.asarray(result)


def finite_laws():
    bits = np.array(list(product((0, 1), repeat=4)))
    laws = []
    for kind in ('null', 'spread', 'late', 'persistent', 'rare', 'heteroscedastic', 'nonlinear', 'event'):
        p = np.ones(len(bits))
        for t in range(4):
            if kind == 'rare':
                prob = np.full(len(bits), .01 if t == 0 else .3)
            else:
                prob = np.full(len(bits), .3) if t == 0 else .15 + .65 * bits[:, t-1]
            p *= np.where(bits[:, t], prob, 1-prob)
        innovation = 2*bits - 1
        paths = innovation.astype(float)
        if kind == 'persistent':
            paths = np.cumsum(paths, axis=1)
        elif kind == 'heteroscedastic':
            paths[:, 1:] *= (1 + 3*bits[:, :1])
        elif kind == 'nonlinear':
            paths[:, 2:] *= innovation[:, :1]
        # A fixed zero forecast, unit historical scale, full-trajectory loss.
        if kind == 'null':
            z = np.zeros(len(bits))
        elif kind == 'late':
            z = bits[:, -1].astype(float)
        elif kind == 'spread':
            z = bits @ np.array([.5, 1., 1.5, 2.])
        elif kind == 'rare':
            z = 20*bits[:, 0] + bits[:, -1]
        elif kind == 'event':
            z = (np.sum(bits, axis=1) >= 3).astype(float)
        else:
            z = np.mean(abs(paths - .25), axis=1)
        laws.append(FiniteLaw(kind, bits, p, paths, z))
    return laws


def cross_product(law, s, t, outer, inner, rng, coupling='independent', distributional=False):
    """One independent outer-unit vector; A/B share prefixes, not extensions.

    Common uniforms only within a replicate block. Blocks 0/1 independent.
    For the distributional contrast inner=1 is intentional; averaging inner
    contrasts would also be unbiased but has a different variance.
    """
    if not 0 <= s < t <= law.horizon or outer < 2 or inner < 1:
        raise ValueError('Valid interval, >=2 outer and >=1 inner required')
    leaf = law.draw(0, 0, rng.random(outer))
    prefix = law.labels(s)[leaf]
    extension = law.draw(s, prefix[:, None], rng.random((outer, 2)))
    branch = law.labels(t)[extension]
    blocks = []
    for _ in range(2):
        ua = rng.random((outer, inner))
        if coupling == 'independent':
            ub = rng.random((outer, inner))
        elif coupling == 'common':
            ub = ua
        elif coupling == 'antithetic':
            ub = 1 - ua
            ub = np.minimum(ub, np.nextafter(1., 0.))
        else:
            raise ValueError('Unknown coupling')
        a = law.draw(t, branch[:, :1], ua)
        b = law.draw(t, branch[:, 1:], ub)
        blocks.append((a, b))
    if distributional:
        a1, b1 = [law.paths[ix] for ix in blocks[0]]
        a2, b2 = [law.paths[ix] for ix in blocks[1]]
        dist = lambda x, y: np.linalg.norm(x-y, axis=-1)
        values = (dist(a1, b2)+dist(b1, a2)-dist(a1, a2)-dist(b1, b2)).mean(1)/4
    else:
        d = [(law.outcome[a]-law.outcome[b]).mean(1) for a,b in blocks]
        values = d[0]*d[1]/2
    return values


def pick_freeze(law, t, outer, rng, distributional=False):
    leaf = law.draw(0, 0, rng.random(outer))
    prefix = law.labels(t)[leaf]
    a = law.draw(t, prefix, rng.random(outer))
    b = law.draw(t, prefix, rng.random(outer))
    if distributional:
        return np.linalg.norm(law.paths[a]-law.paths[b], axis=-1)/2
    return (law.outcome[a]-law.outcome[b])**2/2


def anova_between(samples):
    """Unbiased balanced random-effects between variance; retains negatives."""
    x = np.asarray(samples, float)
    if x.ndim != 2 or min(x.shape) < 2 or not np.isfinite(x).all():
        raise ValueError('At least two independent groups and observations')
    return float(np.var(x.mean(1), ddof=1)-np.var(x, axis=1, ddof=1).mean()/x.shape[1])


def anova_variance(k, n, between, within_mean, var_mean_squared, mean_tau2_v, mean_v2):
    if k < 2 or n < 2:
        raise ValueError('K,n>=2')
    return ((var_mean_squared + 4*mean_tau2_v/n + 2*mean_v2/(n*(n-1)))/k
            + 2*(between+within_mean/n)**2/(k*(k-1)))


def exact_cross_moments(law, s, t, distributional=False):
    """Full enumeration of all latent choices and four conditional leaves."""
    values, probs = [], []
    target = law.paths if distributional else law.outcome[:, None]
    for _, ix_s, mass_s in law.groups(s):
        for a_label in np.unique(law.labels(t)[ix_s]):
            ia = np.flatnonzero(law.labels(t) == a_label)
            pa = law.probability[ia]; ma = pa.sum(); pa = pa/ma
            for b_label in np.unique(law.labels(t)[ix_s]):
                ib = np.flatnonzero(law.labels(t) == b_label)
                pb = law.probability[ib]; mb = pb.sum(); pb = pb/mb
                for a1,a2,b1,b2 in product(range(len(ia)), range(len(ia)), range(len(ib)), range(len(ib))):
                    x1,x2,y1,y2 = target[ia[a1]],target[ia[a2]],target[ib[b1]],target[ib[b2]]
                    if distributional:
                        norm = np.linalg.norm
                        value=(norm(x1-y2)+norm(y1-x2)-norm(x1-x2)-norm(y1-y2))/4
                    else:
                        value=float((x1[0]-y1[0])*(x2[0]-y2[0])/2)
                    values.append(value)
                    probs.append(mass_s*(ma/mass_s)*(mb/mass_s)*pa[a1]*pa[a2]*pb[b1]*pb[b2])
    v,p=np.asarray(values),np.asarray(probs)
    mean=float(p@v)
    return dict(mean=mean,variance=float(p@(v-mean)**2),mass=float(p.sum()))


def independent_anova_exact_rademacher(k=3, n=2, between=1.):
    """Independent polynomial/Gaussian-moment calculation, not Monte Carlo.

    ANOVA Bhat = x' A x; Gaussian tau and enumerated Rademacher errors.
    Conditional quadratic-form moments provide the unconditional variance.
    """
    size=k*n
    group=np.repeat(np.eye(k), n, axis=0)
    center=np.eye(k)-np.ones((k,k))/k
    within=np.eye(size)-group@group.T/n
    a=group@center@group.T/(n*n*(k-1))-within/(n*k*(n-1))
    cov=between*group@group.T
    means=[];seconds=[]
    for signs in product((-1.,1.), repeat=size):
        e=np.array(signs)
        mean=float(np.trace(a@cov)+e@a@e)
        var=float(2*np.trace(a@cov@a@cov)+4*e@a@cov@a@e)
        means.append(mean);seconds.append(var+mean*mean)
    return float(np.mean(means)),float(np.mean(seconds)-np.mean(means)**2)


def summarize(values, truth):
    x=np.asarray(values,float)
    variance=float(x.var(ddof=1));se=float(np.sqrt(variance/len(x)))
    bias=float(x.mean()-truth)
    return dict(repeats=len(x),truth=float(truth),mean=float(x.mean()),bias=bias,
                bias_se=se,bias_z=bias/se if se>0 else (0. if bias==0 else float('inf')),
                bias_ci_low=bias-1.96*se,bias_ci_high=bias+1.96*se,
                variance=variance,rmse=float(np.sqrt(np.mean((x-truth)**2))),
                negative_fraction=float(np.mean(x<0)),
                relative_rmse=float(np.sqrt(np.mean((x-truth)**2))/abs(truth)) if truth else None)
