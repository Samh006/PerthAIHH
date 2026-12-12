"""Statistical primitives.

The important one is `grouped_rate_test`. Asking "does the failure rate differ
by device?" is a question about the whole grouping, and the honest test is a
permutation test against a constant-rate null. Picking the worst group and
quoting its p-value answers a much weaker question and will mislead you: in
real data the two routinely disagree.

The permutation null for *group sums* is exactly the multivariate
hypergeometric distribution, so we sample it directly rather than shuffling
the label vector. That is both exact and cheap: cost is O(groups) per draw
instead of O(rows), so a 38-group test over 6,200 rows with 20,000 draws runs
in milliseconds and uses no meaningful memory.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional, Sequence

import numpy as np
import pandas as pd
from scipy import stats as sps

__all__ = [
    "GroupedRateResult", "grouped_rate_test", "exact_binomial",
    "bonferroni", "benjamini_hochberg", "bootstrap_ci", "diff_in_diff",
    "cluster_diff_in_diff",
    "cochran_armitage", "cramers_v", "poisson_cv", "two_proportion",
]


# --------------------------------------------------------------------------
# grouped rates
# --------------------------------------------------------------------------

@dataclass
class GroupedRateResult:
    """Outcome of asking whether a binary rate varies across groups."""

    statistic: float
    p_value: float
    null_mean: float
    n_groups: int
    n: int
    base_rate: float
    table: pd.DataFrame          # per group: n, successes, rate, exact p, adjusted p
    worst_group: object
    worst_p_raw: float
    worst_p_adjusted: float

    @property
    def excess_dispersion(self) -> float:
        """Observed dispersion as a multiple of what chance alone produces."""
        return float(self.statistic / self.null_mean) if self.null_mean else float("nan")


def _dispersion(successes: np.ndarray, sizes: np.ndarray, p: float) -> np.ndarray:
    """Pearson dispersion of group counts about a constant-rate expectation.

    Works on a (draws, groups) array or a single row.
    """
    var = sizes * p * (1.0 - p)
    var = np.where(var > 0, var, np.inf)
    return np.sum((successes - sizes * p) ** 2 / var, axis=-1)


def grouped_rate_test(
    outcome,
    group,
    n_draws: int = 20_000,
    seed: int = 0,
    correction: str = "bonferroni",
    min_group: int = 1,
) -> GroupedRateResult:
    """Does a binary outcome rate really vary across groups?

    Parameters
    ----------
    outcome : 1-d boolean/0-1 array
    group   : 1-d array of group labels, same length
    n_draws : permutation draws for the null distribution
    min_group : groups smaller than this are pooled out of the per-group table
                (they still count toward the overall test)

    Returns a GroupedRateResult whose `p_value` is the test you should quote,
    and whose `worst_p_adjusted` is what the most extreme single group is
    worth once you account for having looked at all of them.
    """
    y = np.asarray(outcome).astype(bool).astype(np.int64)
    g = pd.Series(np.asarray(group)).astype("category")
    codes = g.cat.codes.to_numpy()
    keep = codes >= 0
    y, codes = y[keep], codes[keep]
    if y.size == 0:
        raise ValueError("no usable rows")

    k = int(codes.max()) + 1
    sizes = np.bincount(codes, minlength=k).astype(np.int64)
    succ = np.bincount(codes, weights=y, minlength=k).astype(np.int64)
    n, s = int(y.size), int(y.sum())
    p = s / n

    observed = float(_dispersion(succ.astype(float), sizes.astype(float), p))

    # multivariate hypergeometric null, sampled sequentially over groups
    rng = np.random.default_rng(seed)
    draws = np.empty((n_draws, k), dtype=np.int64)
    rem_n = np.full(n_draws, n, dtype=np.int64)
    rem_s = np.full(n_draws, s, dtype=np.int64)
    for j in range(k - 1):
        take = int(sizes[j])
        good = rem_s
        bad = rem_n - rem_s
        # nsample must not exceed the population
        x = rng.hypergeometric(np.maximum(good, 0), np.maximum(bad, 0),
                               np.minimum(take, rem_n))
        draws[:, j] = x
        rem_s -= x
        rem_n -= take
    draws[:, k - 1] = rem_s

    null = _dispersion(draws.astype(float), sizes.astype(float), p)
    # +1 smoothing: a p-value of exactly 0 is not something a finite number
    # of draws can justify
    p_value = float((np.sum(null >= observed) + 1) / (n_draws + 1))

    rows = []
    for j in range(k):
        if sizes[j] < min_group:
            continue
        pv = exact_binomial(int(succ[j]), int(sizes[j]), p)
        rows.append((g.cat.categories[j], int(sizes[j]), int(succ[j]),
                     succ[j] / sizes[j], pv))
    table = pd.DataFrame(rows, columns=["group", "n", "successes", "rate", "p_raw"])
    if len(table):
        table["p_adjusted"] = _correct(table["p_raw"].to_numpy(), correction)
        table = table.sort_values("p_raw").reset_index(drop=True)
        worst, wp, wpa = (table.loc[0, "group"], float(table.loc[0, "p_raw"]),
                          float(table.loc[0, "p_adjusted"]))
    else:  # pragma: no cover
        worst, wp, wpa = None, 1.0, 1.0

    return GroupedRateResult(
        statistic=observed, p_value=p_value, null_mean=float(null.mean()),
        n_groups=k, n=n, base_rate=p, table=table,
        worst_group=worst, worst_p_raw=wp, worst_p_adjusted=wpa,
    )


# --------------------------------------------------------------------------
# single tests and corrections
# --------------------------------------------------------------------------

def exact_binomial(k: int, n: int, p: float, alternative: str = "greater") -> float:
    """Exact binomial tail probability."""
    if n <= 0:
        return 1.0
    return float(sps.binomtest(int(k), int(n), float(p), alternative=alternative).pvalue)


def two_proportion(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float, float]:
    """Difference in two proportions: (difference, p-value, half-width of 95% CI)."""
    if n1 == 0 or n2 == 0:
        return float("nan"), 1.0, float("nan")
    p1, p2 = k1 / n1, k2 / n2
    diff = p1 - p2
    se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    pooled = (k1 + k2) / (n1 + n2)
    se0 = np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    pv = 1.0 if se0 == 0 else float(2 * sps.norm.sf(abs(diff) / se0))
    return float(diff), pv, float(1.96 * se)


def bonferroni(pvals) -> np.ndarray:
    pv = np.asarray(pvals, dtype=float)
    return np.minimum(1.0, pv * pv.size)


def benjamini_hochberg(pvals) -> np.ndarray:
    """BH step-up adjusted p-values (q-values)."""
    pv = np.asarray(pvals, dtype=float)
    m = pv.size
    if m == 0:
        return pv
    order = np.argsort(pv)
    ranked = pv[order] * m / (np.arange(m) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(m)
    out[order] = np.minimum(1.0, ranked)
    return out


def _correct(pvals, method: str) -> np.ndarray:
    return {"bonferroni": bonferroni, "bh": benjamini_hochberg,
            "none": lambda x: np.asarray(x, dtype=float)}[method](pvals)


# --------------------------------------------------------------------------
# resampling
# --------------------------------------------------------------------------

def bootstrap_ci(
    statistic: Callable[..., float],
    *samples: Sequence,
    n_boot: int = 2_000,
    seed: int = 0,
    alpha: float = 0.05,
    max_n: Optional[int] = None,
) -> tuple[float, float, float]:
    """Percentile bootstrap CI for a statistic of one or more samples.

    Each sample is resampled independently with replacement, which is the
    right scheme for comparing independent groups.
    """
    arrays = [np.asarray(s, dtype=float) for s in samples]
    point = float(statistic(*arrays))
    rng = np.random.default_rng(seed)
    out = np.empty(n_boot)
    sizes = [min(a.size, max_n) if max_n else a.size for a in arrays]
    for b in range(n_boot):
        draws = [a[rng.integers(0, a.size, size=sz)] for a, sz in zip(arrays, sizes)]
        out[b] = statistic(*draws)
    lo, hi = np.quantile(out, [alpha / 2, 1 - alpha / 2])
    return point, float(lo), float(hi)


# --------------------------------------------------------------------------
# designs
# --------------------------------------------------------------------------

@dataclass
class DiDResult:
    estimate: float
    ci_low: float
    ci_high: float
    treated_pre: float
    treated_post: float
    control_pre: float
    control_post: float
    n_treated: int
    n_control: int

    @property
    def robust(self) -> bool:
        """Does the interval exclude zero?"""
        return self.ci_low * self.ci_high > 0


def diff_in_diff(
    treated_pre, treated_post, control_pre, control_post,
    n_boot: int = 2_000, seed: int = 0, max_n: Optional[int] = 4_000,
) -> DiDResult:
    """Difference in differences on four samples of an outcome.

    Rows are resampled independently. If the intervention was assigned to
    whole units, use `cluster_diff_in_diff` instead: this interval will be
    too narrow.
    """
    def stat(a, b, c, d):
        return (b.mean() - a.mean()) - (d.mean() - c.mean())

    est, lo, hi = bootstrap_ci(
        stat, treated_pre, treated_post, control_pre, control_post,
        n_boot=n_boot, seed=seed, max_n=max_n,
    )
    a, b, c, d = (np.asarray(x, dtype=float) for x in
                  (treated_pre, treated_post, control_pre, control_post))
    return DiDResult(est, lo, hi, a.mean(), b.mean(), c.mean(), d.mean(),
                     a.size + b.size, c.size + d.size)


def cluster_diff_in_diff(
    treated_pre, treated_post, control_pre, control_post,
    units, n_boot: int = 2_000, seed: int = 0, alpha: float = 0.05,
) -> DiDResult:
    """Difference in differences with a two-stage cluster bootstrap.

    Use this when the intervention was assigned to whole units (communities,
    clinics) rather than to rows. Resampling rows treats every visit as an
    independent observation and gives an interval that is too narrow, because
    visits in the same community share whatever else happened to it.

    `units` is a 4-tuple of unit-label arrays aligned with the four samples.
    Each bootstrap draw resamples units within each arm (keeping a unit's pre
    and post rows together), then resamples rows within each drawn unit, so a
    single-unit arm still carries its within-unit variance.
    """
    vals = [np.asarray(x, dtype=float) for x in
            (treated_pre, treated_post, control_pre, control_post)]
    labs = [np.asarray(u) for u in units]

    def arm(pre_v, pre_u, post_v, post_u):
        ids = sorted(set(pre_u.tolist()) | set(post_u.tolist()), key=str)
        return [(pre_v[pre_u == i], post_v[post_u == i]) for i in ids]

    t_arm = arm(vals[0], labs[0], vals[1], labs[1])
    c_arm = arm(vals[2], labs[2], vals[3], labs[3])
    rng = np.random.default_rng(seed)

    def draw(arm_units):
        pre_s = pre_n = post_s = post_n = 0.0
        for k in rng.integers(0, len(arm_units), size=len(arm_units)):
            p, q = arm_units[k]
            if p.size:
                pre_s += p[rng.integers(0, p.size, size=p.size)].sum(); pre_n += p.size
            if q.size:
                post_s += q[rng.integers(0, q.size, size=q.size)].sum(); post_n += q.size
        if not pre_n or not post_n:
            return np.nan
        return post_s / post_n - pre_s / pre_n

    out = np.array([draw(t_arm) - draw(c_arm) for _ in range(n_boot)])
    lo, hi = np.nanquantile(out, [alpha / 2, 1 - alpha / 2])
    a, b, c, d = vals
    est = (b.mean() - a.mean()) - (d.mean() - c.mean())
    return DiDResult(float(est), float(lo), float(hi), a.mean(), b.mean(), c.mean(),
                     d.mean(), a.size + b.size, c.size + d.size)


def cochran_armitage(successes, sizes, scores=None) -> tuple[float, float]:
    """Trend test across ordered groups. Returns (z, two-sided p).

    Use this for an ordered exposure (severity, dose band) where a monotone
    gradient is the thing worth believing, not an unordered difference.
    """
    s = np.asarray(successes, dtype=float)
    n = np.asarray(sizes, dtype=float)
    x = np.arange(len(s), dtype=float) if scores is None else np.asarray(scores, float)
    N, S = n.sum(), s.sum()
    if N == 0 or S in (0, N):
        return 0.0, 1.0
    p = S / N
    num = np.sum(x * (s - n * p))
    xbar = np.sum(n * x) / N
    var = p * (1 - p) * np.sum(n * (x - xbar) ** 2)
    if var <= 0:
        return 0.0, 1.0
    z = num / np.sqrt(var)
    return float(z), float(2 * sps.norm.sf(abs(z)))


# --------------------------------------------------------------------------
# effect sizes
# --------------------------------------------------------------------------

def cramers_v(table) -> float:
    """Cramer's V: a chi-square effect size that does not grow with n."""
    t = np.asarray(table, dtype=float)
    if t.sum() == 0:
        return 0.0
    chi2 = sps.chi2_contingency(t, correction=False)[0]
    n = t.sum()
    r, c = t.shape
    denom = n * (min(r, c) - 1)
    return float(np.sqrt(chi2 / denom)) if denom > 0 else 0.0


def poisson_cv(count: float) -> float:
    """Coefficient of variation of a Poisson count: how unstable a rate is.

    A rate built on 2 events has a CV of 71%, so ranking on it ranks noise.
    """
    return float("inf") if count <= 0 else float(1.0 / np.sqrt(count))
