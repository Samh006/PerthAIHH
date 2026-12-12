"""Before-and-after, done honestly: staggered adoption with real controls.

A before-and-after comparison with no control group cannot separate the
intervention from whatever else happened that year -- a new recording system,
a reporting change, a seasonal shift. When units adopt at different times and
some never adopt, you can do much better: compare each adopting unit against
its own past, and take the counterfactual trend from the units that never
adopted, over the same calendar months.

Two limits to state whenever this is quoted:

* Controls are the never-adopters only. Not-yet-adopted units are not used as
  controls, so this is a pooled before/after difference in differences, not
  an event-study or stacked staggered design.
* Count the control *units*, not the rows. A design with thousands of control
  rows from five communities has five controls.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..core import Finding, Verdict
from ..stats import cluster_diff_in_diff, diff_in_diff


def scan_staggered_adoption(
    df: pd.DataFrame,
    outcome: str,
    unit: str,
    date: str,
    adoption: dict,
    claim: str | None = None,
    n_boot: int = 2_000,
    seed: int = 0,
    align_calendar: bool = True,
    cluster: bool = True,
) -> Finding:
    """Difference in differences where units adopt at different dates.

    `adoption` maps unit -> adoption date (string or Timestamp). Units absent
    from the mapping, or mapped to None, are treated as never-adopters and
    supply the counterfactual trend. Not-yet-adopted units are not used as
    controls.

    When `align_calendar` is set, never-adopter rows are restricted to the same
    calendar months the treated group actually contributes, so the control
    trend is not contaminated by periods the treated units never saw.

    When `cluster` is set (the default), the interval comes from a two-stage
    bootstrap over units, because adoption was assigned to units, not rows.
    """
    data = df[[outcome, unit, date]].dropna().copy()
    data[date] = pd.to_datetime(data[date], errors="coerce")
    data = data.dropna(subset=[date])
    claim = claim or f"adopting the intervention changed {outcome}"

    starts = {u: pd.to_datetime(d) for u, d in adoption.items() if d is not None
              and not pd.isna(d)}
    is_treated = data[unit].isin(starts)
    start_of = data[unit].map(starts)
    post = is_treated & (data[date] >= start_of)

    t_pre = data.loc[is_treated & ~post, outcome].to_numpy(float)
    t_post = data.loc[post, outcome].to_numpy(float)
    ctrl = data.loc[~is_treated].copy()

    if align_calendar:
        ym = data[date].dt.to_period("M")
        pre_months = set(ym[is_treated & ~post].unique())
        post_months = set(ym[post].unique())
        c_ym = ctrl[date].dt.to_period("M")
        c_pre_mask, c_post_mask = c_ym.isin(pre_months), c_ym.isin(post_months)
    else:
        mid = data.loc[post, date].min() if post.any() else data[date].median()
        c_pre_mask, c_post_mask = ctrl[date] < mid, ctrl[date] >= mid
    c_pre = ctrl.loc[c_pre_mask, outcome].to_numpy(float)
    c_post = ctrl.loc[c_post_mask, outcome].to_numpy(float)

    sizes = [t_pre.size, t_post.size, c_pre.size, c_post.size]
    if min(sizes) < 20:
        return Finding(claim, Verdict.UNDERPOWERED, "staggered_adoption",
                       n=int(sum(sizes)),
                       note=(f"cell sizes {sizes} (treated pre/post, control "
                             f"pre/post); need at least 20 in each"))

    n_treated_units = int(data.loc[is_treated, unit].nunique())
    control_units = sorted(ctrl[unit].unique().tolist(), key=str)
    if cluster:
        r = cluster_diff_in_diff(
            t_pre, t_post, c_pre, c_post,
            units=(data.loc[is_treated & ~post, unit].to_numpy(),
                   data.loc[post, unit].to_numpy(),
                   ctrl.loc[c_pre_mask, unit].to_numpy(),
                   ctrl.loc[c_post_mask, unit].to_numpy()),
            n_boot=n_boot, seed=seed)
        how = f"Interval from a two-stage bootstrap over units ({unit})."
    else:
        r = diff_in_diff(t_pre, t_post, c_pre, c_post, n_boot=n_boot, seed=seed)
        how = "Interval resamples rows, not units."
    shown = ", ".join(map(str, control_units[:8])) + (" ..." if len(control_units) > 8 else "")
    note = (f"{n_treated_units} adopting units against "
            f"{len(control_units)} never-adopters ({shown}) over the same months; "
            f"not-yet-adopted units are not used as controls. "
            f"Treated {r.treated_pre:.3g} -> {r.treated_post:.3g}; "
            f"controls {r.control_pre:.3g} -> {r.control_post:.3g}. "
            f"Cell sizes {sizes}. {how}")
    if len(control_units) < 10:
        note += (f" Only {len(control_units)} control units: the comparison "
                 f"rests on their trend, so name them when quoting this.")
    if not r.robust:
        return Finding(claim, Verdict.NOISE, "staggered_adoption",
                       effect=f"{r.estimate:+.3g} [{r.ci_low:+.3g}, {r.ci_high:+.3g}]",
                       n=int(sum(sizes)), note=note + " The interval crosses zero.")
    control_drift = abs(r.control_post - r.control_pre)
    treated_move = abs(r.treated_post - r.treated_pre)
    extra = (" The control group barely moves, which is what makes this credible."
             if control_drift < treated_move * 0.25 else
             " Note the control group also moves, so part of the raw change is "
             "a general trend.")
    return Finding(claim, Verdict.SIGNAL, "staggered_adoption",
                   effect=f"{r.estimate:+.3g} [{r.ci_low:+.3g}, {r.ci_high:+.3g}]",
                   n=int(sum(sizes)), note=note + extra,
                   detail={"result": r})


def scan_placebos(
    df: pd.DataFrame,
    outcome: str,
    unit: str,
    date: str,
    placebo_units: list,
    cut: str,
    exclude_units: set | None = None,
    n_boot: int = 1_000,
    seed: int = 0,
) -> list[Finding]:
    """Run the same design on units that had no intervention.

    A difference-in-differences that only ever looks at treated units cannot
    report its own false-positive rate. Running it on untreated units at the
    same cut date gives you that rate empirically. Expect roughly one in
    twenty to come back "significant"; if many more do, the design is wrong.

    `exclude_units` must list the genuinely treated units. Leave it out and
    they stay in the control arm, where the real intervention moves the
    control trend and every placebo comes back "significant" -- a mistake
    that looks exactly like a broken design.
    """
    pool = df if not exclude_units else df[~df[unit].isin(exclude_units)]
    out: list[Finding] = []
    for u in placebo_units:
        f = scan_staggered_adoption(
            pool, outcome, unit, date, {u: cut},
            claim=f"placebo: {unit}={u} changed {outcome} at {cut}",
            n_boot=n_boot, seed=seed, align_calendar=True,
        )
        if f.verdict is Verdict.SIGNAL:
            f.verdict = Verdict.TRAP
            f.note += (" This unit had no intervention, so this is a false "
                       "positive and a measure of the design's error rate.")
        out.append(f)
    tested = [f for f in out if f.verdict is not Verdict.UNDERPOWERED]
    hits = sum(1 for f in out if f.verdict is Verdict.TRAP)
    if tested:
        out.append(Finding(
            f"the design's false-positive rate is acceptable",
            Verdict.SIGNAL if hits <= max(1, len(tested) // 10) else Verdict.TRAP,
            "placebo",
            effect=f"{hits}/{len(tested)} placebos significant",
            n=len(tested),
            note=(f"{hits} of {len(tested)} testable untreated units returned a "
                  f"significant effect. One in twenty is the expected floor; "
                  f"materially more than that means the specification, not the "
                  f"intervention, is producing the result."),
        ))
    return out
