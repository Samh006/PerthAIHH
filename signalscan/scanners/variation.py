"""Does a rate really vary across groups, and are the rates stable at all?

These two scanners cover the single most common false finding in operational
health data: the league table. Somebody groups a failure rate by clinic,
sorts descending, and presents the top row. The grouping is usually chance,
and the top row is usually the smallest group.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..core import Finding, Verdict
from ..stats import grouped_rate_test, poisson_cv


def scan_group_variation(
    df: pd.DataFrame,
    outcome: str,
    group: str,
    claim: str | None = None,
    n_draws: int = 20_000,
    seed: int = 0,
    alpha: float = 0.05,
    trivial_spread: float = 0.05,
    min_rows: int = 30,
) -> Finding:
    """Test whether a binary `outcome` rate varies across `group`.

    The verdict is NOISE when the whole grouping is indistinguishable from a
    constant rate, even if some individual group looks alarming. It is
    TRIVIAL when the variation is real but the spread between the best and
    worst group is smaller than `trivial_spread` -- which happens constantly
    once n is large, and is where "statistically significant" stops meaning
    "worth acting on".
    """
    data = df[[outcome, group]].dropna()
    claim = claim or f"{outcome} rate varies by {group}"
    if len(data) < min_rows or data[group].nunique() < 2:
        return Finding(claim, Verdict.UNDERPOWERED, "group_variation",
                       n=len(data), note="too few rows or groups to test")

    r = grouped_rate_test(data[outcome], data[group], n_draws=n_draws, seed=seed)
    big = r.table[r.table["n"] >= 10]
    spread = float(big["rate"].max() - big["rate"].min()) if len(big) >= 2 else float("nan")

    if r.p_value > alpha:
        note = (f"{r.n_groups} groups, permutation test. Observed dispersion "
                f"{r.statistic:.1f} against {r.null_mean:.1f} expected by chance. "
                f"Worst group {r.worst_group!r} reaches p={r.worst_p_raw:.3g} alone "
                f"but p={r.worst_p_adjusted:.2g} once corrected for looking at all "
                f"{r.n_groups}.")
        return Finding(claim, Verdict.NOISE, "group_variation",
                       effect=f"spread {spread:.1%}" if np.isfinite(spread) else None,
                       stat=r.statistic, p_value=r.p_value, n=r.n, note=note,
                       detail={"table": r.table})

    verdict = Verdict.TRIVIAL if np.isfinite(spread) and spread < trivial_spread else Verdict.SIGNAL
    note = (f"{r.n_groups} groups. Dispersion {r.excess_dispersion:.1f}x chance. "
            f"Baseline rate {r.base_rate:.1%}.")
    if verdict is Verdict.TRIVIAL:
        note += (f" Real but the best-to-worst spread is only {spread:.1%}: "
                 f"significant because n={r.n:,}, not because it matters.")
    return Finding(claim, verdict, "group_variation",
                   effect=f"spread {spread:.1%}" if np.isfinite(spread) else None,
                   stat=r.statistic, p_value=r.p_value, n=r.n, note=note,
                   detail={"table": r.table})


def scan_small_numbers(
    df: pd.DataFrame,
    count: str,
    group: str,
    rate: str | None = None,
    cv_limit: float = 0.30,
    claim: str | None = None,
) -> list[Finding]:
    """Flag groups whose rates rest on too few events to rank.

    A rate per 100,000 built on two events carries a Poisson coefficient of
    variation of 71%. Sorting such rates produces a ranking of noise, and the
    smallest groups reliably come top or bottom.
    """
    data = df[[count, group] + ([rate] if rate else [])].dropna(subset=[count, group])
    totals = data.groupby(group, observed=True)[count].sum()
    claim = claim or f"{group} can be ranked by {rate or count}"
    if totals.empty:
        return []

    cv = totals.map(poisson_cv)
    empty = totals[totals <= 0]
    # stable sort, so ties (many groups share CV 100%) keep group order and the
    # examples quoted below do not change from run to run
    unstable = cv[(cv > cv_limit) & (totals > 0)].sort_values(ascending=False,
                                                                 kind="mergesort")
    findings: list[Finding] = []
    if len(unstable) or len(empty):
        worst = ", ".join(f"{g} ({int(totals[g])} events, CV {cv[g]:.0%})"
                          for g in unstable.index[:4])
        bits = [f"Groups whose rate rests on too few events to rank: {worst}."] \
            if len(unstable) else []
        if len(empty):
            bits.append(f"A further {len(empty)} group(s) have no events at all, "
                        f"so their rate is zero by absence rather than by "
                        f"performance.")
        bits.append(f"A Poisson CV above {cv_limit:.0%} means the ordering is "
                    f"dominated by chance, so publish counts with intervals "
                    f"instead of a league table.")
        findings.append(Finding(
            claim, Verdict.TRAP, "small_numbers",
            effect=f"{len(unstable) + len(empty)} of {len(totals)} groups too sparse",
            n=int(totals.sum()),
            note=" ".join(bits),
            detail={"counts": totals, "cv": cv},
        ))
    return findings
