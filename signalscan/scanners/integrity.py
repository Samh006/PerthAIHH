"""Schema traps: fields that leak the outcome, and blanks that are not missing.

Both of these are silent. A leaking feature produces a model with excellent
metrics and no content. A structurally blank column invites an imputation
that fabricates events.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..core import Finding, Verdict
from ..stats import cramers_v, two_proportion


def scan_leakage(
    df: pd.DataFrame,
    outcome: str,
    candidates: list[str] | None = None,
    max_levels: int = 30,
    zero_share: float = 0.25,
    min_rate: float = 0.01,
) -> list[Finding]:
    """Find columns that separate the outcome too well to be honest.

    The signature of a post-outcome field is one-sided perfect separation:
    some categories contain *no* events at all while others are dense with
    them, and the empty categories cover a large share of the data. A genuine
    risk factor produces a gradient; a field updated after the event produces
    a wall.
    """
    y = df[outcome]
    if y.dropna().nunique() != 2:
        return []
    y = y.astype(bool)
    base = float(y.mean())
    if base < min_rate:
        return []

    cols = candidates or [c for c in df.columns if c != outcome]
    findings: list[Finding] = []
    for col in cols:
        s = df[col]
        if s.dropna().nunique() > max_levels or s.dropna().empty:
            continue
        tab = pd.crosstab(s, y)
        if tab.shape[1] != 2:
            continue
        n_by = tab.sum(axis=1)
        rate = tab[True] / n_by
        empty = rate[(rate == 0.0) & (n_by >= 10)]
        dense = rate[rate >= 0.5]
        if empty.empty or dense.empty:
            continue
        share_empty = float(n_by[empty.index].sum() / n_by.sum())
        captured = float(tab.loc[dense.index, True].sum() / tab[True].sum())
        if share_empty >= zero_share and captured >= 0.95:
            findings.append(Finding(
                f"{col} predicts {outcome}", Verdict.TRAP, "leakage",
                effect=f"{captured:.1%} of events in {len(dense)} of {len(rate)} levels",
                n=int(n_by.sum()),
                note=(f"One-sided perfect separation: levels covering "
                      f"{share_empty:.0%} of rows contain zero events, while "
                      f"{captured:.0%} of all events sit in levels at or above a "
                      f"50% rate. That is the signature of a field updated after "
                      f"the outcome, not of a risk factor. Cramer's V "
                      f"{cramers_v(tab.to_numpy()):.2f}. Find the version of this "
                      f"field recorded before the outcome and use that instead."),
                detail={"rates": rate, "n": n_by},
            ))
    return findings


def scan_missingness(
    df: pd.DataFrame,
    columns: list[str] | None = None,
    explain_with: list[str] | None = None,
    outcome: str | None = None,
    min_blank: float = 0.05,
    max_levels: int = 40,
) -> list[Finding]:
    """Classify each column's blanks as structural, informative, or ordinary.

    STRUCTURAL means blankness is a deterministic function of another column,
    so the blank is an encoding rather than an absence -- imputing it would
    invent data. Reported with the column that explains it.
    """
    cols = columns or list(df.columns)
    explain = explain_with or [c for c in df.columns if df[c].dropna().nunique() <= max_levels]
    findings: list[Finding] = []

    for col in cols:
        miss = df[col].isna()
        frac = float(miss.mean())
        if frac < min_blank or frac == 1.0:
            continue

        explainer = None
        for other in explain:
            if other == col:
                continue
            per = miss.groupby(df[other].astype("object"), observed=True).nunique()
            if len(per) > 1 and (per <= 1).all():
                explainer = other
                break

        if explainer is not None:
            mapping = (miss.groupby(df[explainer].astype("object"), observed=True)
                       .first().astype(bool))
            blank_when = [str(k) for k, v in mapping.items() if v][:4]
            findings.append(Finding(
                f"{col} is {frac:.0%} missing and needs imputing",
                Verdict.STRUCTURAL, "missingness",
                effect=f"{frac:.1%} blank", n=int(len(df)),
                note=(f"Not missing data. Blankness is a deterministic function of "
                      f"{explainer!r} (blank exactly when {explainer} is "
                      f"{', '.join(blank_when)}), with no exceptions in "
                      f"{len(df):,} rows. The blank encodes the event's absence, so "
                      f"imputing it fabricates events and dropping those rows "
                      f"deletes the outcome. Analyse {explainer!r} instead."),
                detail={"explained_by": explainer},
            ))
            continue

        if outcome and outcome in df.columns and df[outcome].dropna().nunique() == 2:
            y = df[outcome].astype(bool)
            k1, n1 = int(y[miss].sum()), int(miss.sum())
            k2, n2 = int(y[~miss].sum()), int((~miss).sum())
            diff, pv, _ = two_proportion(k1, n1, k2, n2)
            if pv < 0.05 and abs(diff) > 0.02:
                findings.append(Finding(
                    f"{col} blanks can be dropped as missing at random",
                    Verdict.TRAP, "missingness",
                    effect=f"{diff:+.1%} in {outcome}", p_value=pv, n=int(len(df)),
                    note=(f"Informative missingness: rows where {col!r} is blank "
                          f"differ in {outcome} by {diff:+.1%}. A complete-case "
                          f"analysis is biased, so model the missingness or "
                          f"restrict the claim to the observed subset and say so."),
                ))
    return findings
