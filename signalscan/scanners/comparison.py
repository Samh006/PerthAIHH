"""Is the comparison fair? Selection, gradients, and reversal under strata.

A fair comparison is the whole game. These scanners check the three ways one
goes wrong: the subset you measured is not like the rest, the exposure has no
gradient so the association is not dose-responsive, or the association flips
sign once you stratify.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as sps

from ..core import Finding, Verdict
from ..stats import cochran_armitage, two_proportion


def scan_selection(
    df: pd.DataFrame,
    subset: pd.Series,
    compare: list[str],
    subset_name: str = "subset",
    alpha: float = 0.05,
) -> list[Finding]:
    """Is `subset` representative of the rest on each column in `compare`?

    This is the partial-verification question. If only some samples got a
    reference test, accuracy computed on them generalises only when they look
    like the others. Worth running *before* quoting any number from a subset.
    """
    mask = subset.astype(bool).reindex(df.index, fill_value=False)
    findings: list[Finding] = []
    if mask.sum() == 0 or (~mask).sum() == 0:
        return findings

    for col in compare:
        s = df[col]
        inside, outside = s[mask].dropna(), s[~mask].dropna()
        if inside.empty or outside.empty:
            continue

        if pd.api.types.is_numeric_dtype(s) and s.dropna().nunique() > 10:
            stat, pv = sps.ks_2samp(inside, outside)
            effect = f"median {inside.median():.3g} vs {outside.median():.3g}"
        else:
            tab = pd.crosstab(mask, s)
            if tab.shape[1] < 2:
                continue
            stat, pv = sps.chi2_contingency(tab.to_numpy(), correction=False)[:2]
            # for a boolean, report the True share: "False: 57%" reads wrong
            top = (True if pd.api.types.is_bool_dtype(s)
                   else s.dropna().value_counts().index[0])
            k1, n1 = int((inside == top).sum()), len(inside)
            k2, n2 = int((outside == top).sum()), len(outside)
            effect = f"{top}: {k1 / n1:.1%} vs {k2 / n2:.1%}"

        if pv < alpha:
            findings.append(Finding(
                f"the {subset_name} is representative on {col}",
                Verdict.TRAP, "selection", effect=effect, p_value=float(pv),
                n=int(len(inside) + len(outside)),
                note=(f"It is not: {col} differs between the {subset_name} and the "
                      f"rest ({effect}). Anything computed on this subset is "
                      f"conditional on how it was selected, so either say so or "
                      f"reweight."),
            ))
        else:
            findings.append(Finding(
                f"the {subset_name} is representative on {col}",
                Verdict.SIGNAL, "selection", effect=effect, p_value=float(pv),
                n=int(len(inside) + len(outside)),
                note=(f"No detectable difference in {col} ({effect}), so a figure "
                      f"computed on the {subset_name} is not obviously distorted by "
                      f"selection on this variable. Checked, rather than assumed."),
            ))
    return findings


def scan_gradient(
    df: pd.DataFrame,
    outcome: str,
    exposure: str,
    order: list | None = None,
    claim: str | None = None,
    alpha: float = 0.05,
) -> Finding:
    """Test for a monotone dose-response across an ordered exposure.

    A gradient is far more convincing than a difference: it is harder to
    produce by accident and it is what a clinician expects of a real
    mechanism. This runs a Cochran-Armitage trend test and reports the
    per-level rates.
    """
    data = df[[outcome, exposure]].dropna()
    claim = claim or f"{outcome} rises monotonically with {exposure}"
    if data.empty:
        return Finding(claim, Verdict.UNDERPOWERED, "gradient", note="no rows")

    y = data[outcome].astype(bool)
    levels = order or sorted(data[exposure].dropna().unique())
    sizes, succ = [], []
    for lv in levels:
        m = data[exposure] == lv
        sizes.append(int(m.sum()))
        succ.append(int(y[m].sum()))
    populated = [s for s in sizes if s > 0]
    if sum(sizes) == 0 or len(populated) < 2:
        return Finding(claim, Verdict.UNDERPOWERED, "gradient", n=sum(sizes),
                       note="fewer than two populated levels")

    if len(populated) == 2:
        # a two-level "gradient" is just a difference in proportions; the
        # trend test degenerates, so use the direct comparison
        d, pv, half = two_proportion(succ[-1], sizes[-1], succ[0], sizes[0])
        z = d / (half / 1.96) if half else 0.0
    else:
        z, pv = cochran_armitage(succ, sizes)
    rates = [s / n if n else float("nan") for s, n in zip(succ, sizes)]
    shown = ", ".join(f"{lv} {r:.1%} (n={n:,})" for lv, r, n in zip(levels, rates, sizes))
    monotone = all(np.diff([r for r in rates if np.isfinite(r)]) >= 0) or \
               all(np.diff([r for r in rates if np.isfinite(r)]) <= 0)

    if pv >= alpha:
        return Finding(claim, Verdict.NOISE, "gradient", effect=shown,
                       stat=z, p_value=pv, n=sum(sizes),
                       note=("No trend across ordered levels, so there is no "
                             "dose-response here to build on."))
    span = max(rates) - min(rates)
    return Finding(claim, Verdict.SIGNAL if monotone else Verdict.TRIVIAL, "gradient",
                   effect=shown, stat=z, p_value=pv, n=sum(sizes),
                   note=(f"{'Monotone' if monotone else 'Non-monotone'} trend, "
                         f"z={z:.1f}, spanning {span:.1%} from lowest to highest "
                         f"level. A gradient across an ordered exposure is the "
                         f"strongest observational evidence available here."))


def scan_simpson(
    df: pd.DataFrame,
    outcome: str,
    exposure: str,
    stratifier: str,
    min_stratum: int = 50,
) -> Finding:
    """Does the association reverse or vanish once stratified?

    Simpson's paradox is not exotic: it appears whenever the stratifier drives
    both the exposure and the outcome, which in health service data is most of
    the time. If the pooled difference and the within-stratum differences point
    opposite ways, the pooled number is an artefact of composition.
    """
    data = df[[outcome, exposure, stratifier]].dropna()
    claim = f"the {exposure} effect on {outcome} survives adjustment for {stratifier}"
    y = data[outcome].astype(bool)
    if data[exposure].nunique() != 2:
        return Finding(claim, Verdict.UNDERPOWERED, "simpson",
                       note=f"{exposure} must be binary to compare directly")

    a, b = sorted(data[exposure].unique())
    m = data[exposure] == b
    pooled, pooled_p, _ = two_proportion(int(y[m].sum()), int(m.sum()),
                                         int(y[~m].sum()), int((~m).sum()))

    diffs, weights = [], []
    for lv, chunk in data.groupby(stratifier, observed=True):
        if len(chunk) < min_stratum:
            continue
        yy = chunk[outcome].astype(bool)
        mm = chunk[exposure] == b
        if mm.sum() == 0 or (~mm).sum() == 0:
            continue
        d, _, _ = two_proportion(int(yy[mm].sum()), int(mm.sum()),
                                 int(yy[~mm].sum()), int((~mm).sum()))
        diffs.append(d)
        weights.append(len(chunk))
    if len(diffs) < 2:
        return Finding(claim, Verdict.UNDERPOWERED, "simpson", n=len(data),
                       note="too few usable strata")

    adjusted = float(np.average(diffs, weights=weights))
    reversed_sign = np.sign(adjusted) != np.sign(pooled) and abs(pooled) > 0.01
    note = (f"Pooled difference {pooled:+.1%}; weighted within-{stratifier} "
            f"difference {adjusted:+.1%} across {len(diffs)} strata.")
    if reversed_sign:
        return Finding(claim, Verdict.TRAP, "simpson",
                       effect=f"{pooled:+.1%} pooled vs {adjusted:+.1%} adjusted",
                       p_value=pooled_p, n=len(data),
                       note=note + (" The sign flips, so the pooled figure is an "
                                    "artefact of composition. Report the "
                                    "stratified result."))
    shrunk = abs(adjusted) < abs(pooled) * 0.5
    return Finding(claim, Verdict.TRIVIAL if shrunk else Verdict.SIGNAL, "simpson",
                   effect=f"{pooled:+.1%} pooled vs {adjusted:+.1%} adjusted",
                   p_value=pooled_p, n=len(data),
                   note=note + (" Most of the pooled effect is composition."
                                if shrunk else " The effect survives adjustment."))
