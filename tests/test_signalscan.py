"""Tests for signalscan.

The point of these is narrow and important: a scanner that cannot tell planted
signal from planted noise is worse than no scanner, because it launders
guesswork as statistics. Each test builds data with a known answer.

Run with:  .venv/bin/python -m pytest tests -q
       or: .venv/bin/python tests/test_signalscan.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from signalscan.core import Verdict
from signalscan.scanners import (
    scan_gradient, scan_group_variation, scan_leakage, scan_missingness,
    scan_selection, scan_simpson, scan_small_numbers, scan_staggered_adoption,
)
from signalscan.stats import (
    benjamini_hochberg, bonferroni, cochran_armitage, diff_in_diff,
    grouped_rate_test, poisson_cv,
)

RNG = np.random.default_rng(20261212)


# -- statistics ------------------------------------------------------------

def test_grouped_rate_test_accepts_null():
    """Constant underlying rate must not be reported as group variation."""
    g = RNG.integers(0, 40, 8000)
    y = RNG.random(8000) < 0.05
    r = grouped_rate_test(y, g, n_draws=4000, seed=1)
    assert r.p_value > 0.05, f"false positive on null data: p={r.p_value}"
    assert 0.5 < r.excess_dispersion < 2.0


def test_grouped_rate_test_finds_planted_effect():
    """One genuinely worse group must be detected."""
    g = RNG.integers(0, 40, 8000)
    y = RNG.random(8000) < 0.05
    y[g == 11] = RNG.random((g == 11).sum()) < 0.35
    r = grouped_rate_test(y, g, n_draws=4000, seed=1)
    assert r.p_value < 0.01
    assert r.worst_group == 11
    assert r.worst_p_adjusted < 0.05


def test_grouped_rate_test_null_pvalues_are_uniform():
    """The test must be calibrated, not merely conservative."""
    ps = []
    for s in range(40):
        rng = np.random.default_rng(s)
        g = rng.integers(0, 15, 1500)
        y = rng.random(1500) < 0.1
        ps.append(grouped_rate_test(y, g, n_draws=1500, seed=s).p_value)
    ps = np.array(ps)
    # a calibrated test rejects at 5% about 5% of the time, not 0% and not 40%
    assert (ps < 0.05).mean() <= 0.15, f"too many false positives: {(ps<0.05).mean()}"
    assert 0.3 < ps.mean() < 0.7, f"p-values not uniform: mean {ps.mean()}"


def test_corrections():
    assert bonferroni([0.01, 0.02])[0] == 0.02
    q = benjamini_hochberg([0.001, 0.01, 0.04, 0.2, 0.5])
    assert np.all(np.diff(np.sort(q)) >= 0)
    assert np.all(q <= 1.0)


def test_poisson_cv_and_trend():
    assert poisson_cv(2) > 0.5          # 2 events: unrankable
    assert poisson_cv(10000) < 0.02     # plenty: stable
    z, p = cochran_armitage([2, 20, 87], [100, 100, 100])
    assert z > 0 and p < 1e-6


def test_diff_in_diff_recovers_known_effect():
    pre = RNG.normal(10, 2, 800)
    post = RNG.normal(7, 2, 800)          # treated falls by 3
    cpre = RNG.normal(10, 2, 800)
    cpost = RNG.normal(9, 2, 800)         # control falls by 1 -> DiD = -2
    r = diff_in_diff(pre, post, cpre, cpost, n_boot=600, seed=2)
    assert -2.6 < r.estimate < -1.4, r.estimate
    assert r.robust


# -- scanners --------------------------------------------------------------

def test_group_variation_verdicts():
    n = 6000
    g = RNG.integers(0, 30, n)
    noise = pd.DataFrame({"g": g, "y": RNG.random(n) < 0.05})
    assert scan_group_variation(noise, "y", "g", n_draws=3000).verdict is Verdict.NOISE

    y = RNG.random(n) < 0.05
    y[g == 3] = RNG.random((g == 3).sum()) < 0.40
    real = pd.DataFrame({"g": g, "y": y})
    assert scan_group_variation(real, "y", "g", n_draws=3000).verdict is Verdict.SIGNAL


def test_group_variation_calls_tiny_real_effects_trivial():
    """Large n makes trivial differences significant. Say so."""
    n = 400_000
    g = RNG.integers(0, 2, n)
    y = RNG.random(n) < (0.200 + 0.004 * g)   # a 0.4pp difference
    df = pd.DataFrame({"g": g, "y": y})
    f = scan_group_variation(df, "y", "g", n_draws=2000, trivial_spread=0.05)
    assert f.verdict is Verdict.TRIVIAL, f
    assert f.p_value < 0.05


def test_leakage_detects_post_outcome_field_but_spares_a_gradient():
    leak = pd.DataFrame({
        "priority": ["1"] * 2000 + ["2"] * 1500 + ["3"] * 3500,
        "event": [True] * 1800 + [False] * 200 + [False] * 5000,
    })
    found = scan_leakage(leak, "event", candidates=["priority"])
    assert len(found) == 1 and found[0].verdict is Verdict.TRAP

    grad = pd.DataFrame({
        "sev": ["Mild"] * 3000 + ["Mod"] * 2000 + ["Sev"] * 1600,
        "event": ([True] * 60 + [False] * 2940 + [True] * 390 + [False] * 1610
                  + [True] * 1390 + [False] * 210),
    })
    assert scan_leakage(grad, "event", candidates=["sev"]) == []


def test_missingness_structural_vs_informative():
    structural = pd.DataFrame({
        "status": ["Missed"] * 400 + ["Given"] * 600,
        "given_date": [None] * 400 + ["2024-01-01"] * 600,
    })
    f = scan_missingness(structural, columns=["given_date"], explain_with=["status"])
    assert len(f) == 1 and f[0].verdict is Verdict.STRUCTURAL
    assert f[0].detail["explained_by"] == "status"

    # blankness unrelated to any column, but related to the outcome
    n = 4000
    blank = RNG.random(n) < 0.3
    out = np.where(blank, RNG.random(n) < 0.5, RNG.random(n) < 0.2)
    informative = pd.DataFrame({
        "value": np.where(blank, np.nan, 1.0),
        "outcome": out,
        "noise": RNG.integers(0, 7, n),
    })
    g = scan_missingness(informative, columns=["value"], explain_with=["noise"],
                         outcome="outcome")
    assert any(x.verdict is Verdict.TRAP for x in g), g


def test_selection_detects_a_skewed_subset():
    n = 4000
    val = RNG.normal(0, 1, n)
    biased = pd.Series(val > 0.5)           # subset selected on the variable
    df = pd.DataFrame({"val": val})
    f = scan_selection(df, biased, compare=["val"])
    assert f[0].verdict is Verdict.TRAP

    fair = pd.Series(RNG.random(n) < 0.3)   # subset chosen at random
    assert scan_selection(df, fair, compare=["val"])[0].verdict is Verdict.SIGNAL


def test_gradient_handles_two_and_three_levels():
    flat = pd.DataFrame({
        "x": ["No"] * 3000 + ["Yes"] * 3000,
        "y": [True] * 1420 + [False] * 1580 + [True] * 1390 + [False] * 1610,
    })
    assert scan_gradient(flat, "y", "x", order=["No", "Yes"]).verdict is Verdict.NOISE

    rising = pd.DataFrame({
        "x": ["a"] * 1000 + ["b"] * 1000 + ["c"] * 1000,
        "y": [True] * 50 + [False] * 950 + [True] * 300 + [False] * 700
             + [True] * 800 + [False] * 200,
    })
    assert scan_gradient(rising, "y", "x", order=["a", "b", "c"]).verdict is Verdict.SIGNAL


def test_simpson_detects_reversal():
    """Pooled effect positive, every stratum negative."""
    rows = []
    for stratum, base, share in (("A", 0.80, 0.9), ("B", 0.20, 0.1)):
        for exposed, n in ((True, int(600 * share)), (False, int(600 * (1 - share)))):
            # within a stratum, exposure LOWERS the rate
            rate = base - (0.10 if exposed else 0.0)
            k = int(round(n * rate))
            rows += [{"s": stratum, "e": exposed, "y": True}] * k
            rows += [{"s": stratum, "e": exposed, "y": False}] * (n - k)
    df = pd.DataFrame(rows)
    f = scan_simpson(df, "y", "e", "s", min_stratum=20)
    assert f.verdict is Verdict.TRAP, f


def test_staggered_adoption_recovers_effect_and_rejects_placebo():
    units = [f"U{i:02d}" for i in range(20)]
    adopters = {u: "2024-01-01" for u in units[:12]}
    rows = []
    for u in units:
        for month in pd.date_range("2023-01-01", "2024-12-01", freq="MS"):
            post = u in adopters and month >= pd.Timestamp("2024-01-01")
            for _ in range(12):
                rows.append({"u": u, "d": month,
                             "y": RNG.normal(3.0 - (2.0 if post else 0.0), 1.0)})
    df = pd.DataFrame(rows)
    f = scan_staggered_adoption(df, "y", "u", "d", adopters, n_boot=400, seed=3)
    assert f.verdict is Verdict.SIGNAL and "-2" in f.effect, f

    flat = df.assign(y=RNG.normal(3.0, 1.0, len(df)))
    g = scan_staggered_adoption(flat, "y", "u", "d", adopters, n_boot=400, seed=3)
    assert g.verdict is Verdict.NOISE, g


def test_cluster_bootstrap_respects_unit_level_noise():
    """No true effect, but each unit gets its own post-period shock, and the
    control arm has few units -- the shape of the real rollout (5 controls).
    Resampling rows treats every row as independent and calls the shocks an
    effect most of the time; resampling units must do far better.

    Measured over 40 such datasets: rows-resampled ~65% false positives,
    units-resampled ~15% (still above 5%, because 5 control units is few)."""
    rng = np.random.default_rng(11)
    units = [f"U{i:02d}" for i in range(15)]
    adopters = {u: "2024-01-01" for u in units[:10]}
    months = pd.date_range("2023-01-01", "2024-12-01", freq="MS")
    naive_hits = cluster_hits = 0
    reps = 30
    for rep in range(reps):
        shock = {u: rng.normal(0, 1.0) for u in units}
        rows = [{"u": u, "d": m,
                 "y": rng.normal(3.0 + (shock[u] if m >= months[12] else 0.0), 1.0)}
                for u in units for m in months for _ in range(5)]
        df = pd.DataFrame(rows)
        for clustered in (False, True):
            f = scan_staggered_adoption(df, "y", "u", "d", adopters, n_boot=300,
                                        seed=rep, cluster=clustered)
            hit = f.verdict is Verdict.SIGNAL
            if clustered:
                cluster_hits += hit
            else:
                naive_hits += hit
    assert naive_hits >= reps * 0.4, (naive_hits, cluster_hits)   # the mistake guarded against
    assert cluster_hits <= reps * 0.25, (naive_hits, cluster_hits)
    assert cluster_hits < naive_hits


def test_small_numbers_flags_sparse_groups():
    df = pd.DataFrame({"region": ["big"] * 50 + ["tiny"] * 3,
                       "cases": [40] * 50 + [1] * 3})
    f = scan_small_numbers(df, "cases", "region")
    assert f and f[0].verdict is Verdict.TRAP


def _run_all():
    fns = [v for k, v in sorted(globals().items())
           if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in fns:
        try:
            fn()
            print(f"  pass  {fn.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"  FAIL  {fn.__name__}: {exc}")
        except Exception as exc:  # pragma: no cover
            failed += 1
            print(f"  ERROR {fn.__name__}: {type(exc).__name__}: {exc}")
    print(f"\n{len(fns) - failed}/{len(fns)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(_run_all())
