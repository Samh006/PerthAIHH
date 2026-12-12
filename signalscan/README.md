# signalscan

Tell signal from noise before you build on it.

A small framework for auditing an observational dataset. It tests the claims people reach for first, and gives each one a **verdict** rather than a p-value.

```python
from signalscan import Dataset, audit, to_markdown

ds = Dataset("data")
report = audit(ds)
print(report)
open("AUDIT.md", "w").write(to_markdown(report))
```

Or from the command line:

```bash
python -m signalscan data                        # full sweep
python -m signalscan data --fast                 # fewer draws, quick look
python -m signalscan data --only noise           # just the discarded claims
python -m signalscan data --markdown AUDIT.md --refusals REFUSALS.md
```

## Why verdicts, not p-values

A p-value answers "how surprising is this under a null?" The question you actually have is "should I build on this?" Those come apart constantly: a 0.4 percentage-point difference across 400,000 rows is overwhelmingly significant and completely useless, and a 13% failure rate on one device out of 38 looks alarming and is chance.

So every finding carries one of six verdicts:

| Verdict | Meaning |
|---|---|
| `SIGNAL` | Large, survives testing, comparison is fair. Build on it. |
| `NOISE` | Indistinguishable from chance. Discard it. |
| `TRIVIAL` | Real but too small to act on. Significant because n is large. |
| `TRAP` | Will actively mislead: leakage, selection, an artefact. |
| `STRUCTURAL` | Not a finding — a property of how the data is encoded. |
| `UNDERPOWERED` | Too few observations to say either way. |

A `NOISE` verdict is not a dead end. It is the output: `report` renders a refusal list, which is usually the most defensible thing you can put in front of a reviewer.

## The common areas it covers

Each scanner is one well-documented way that noise comes to look like signal.

| Scanner | The mistake it catches |
|---|---|
| `scan_group_variation` | **The league table.** Group a failure rate by clinic, sort descending, present the top row. Tests the whole grouping by permutation, and reports what the worst group is worth after correcting for having looked at all of them. |
| `scan_leakage` | **Post-outcome fields.** A column updated after the event it appears to predict. Detected by one-sided perfect separation, which is the signature a genuine risk factor never has. |
| `scan_missingness` | **Blanks that are not gaps.** Distinguishes structural blanks (deterministic given another column — imputing them fabricates events) from informative ones (dropping them biases the result). |
| `scan_small_numbers` | **Unrankable rates.** A rate per 100,000 built on two events has a Poisson CV of 71%. Sorting those ranks noise. |
| `scan_selection` | **Partial verification.** Only some rows got a reference test. Checks whether that subset resembles the rest before you quote a number from it. |
| `scan_gradient` | **Finding real signal.** A monotone dose-response across an ordered exposure is the strongest observational evidence available, and far harder to produce by accident than a difference. |
| `scan_staggered_adoption` | **Before-and-after with no control.** Where units adopt at different times and some never adopt, compares each adopter against its own past *and* against the never-adopters over the same calendar months. It names the control units, because thousands of control rows from five communities are five controls. Not-yet-adopted units are not used as controls, so this is a pooled difference in differences, not an event study. |
| `scan_placebos` | **Unmeasured error rate.** Runs the same design on untreated units. About one in twenty should come back significant; many more means the specification is producing the result. |
| `scan_simpson` | **Reversal under strata.** Flags associations whose sign flips once you stratify, which means the pooled figure is composition. |

## How the statistics work

**Permutation, not eyeballing.** `grouped_rate_test` shuffles outcome labels against a constant-rate null and compares observed Pearson dispersion to that distribution. Because only group *sums* matter, the null is exactly multivariate hypergeometric, so it is sampled directly: cost is O(groups) per draw rather than O(rows), and a 38-group test over 6,200 rows with 20,000 draws runs in milliseconds.

**Both p-values, always.** Every grouped test reports the honest whole-grouping p-value *and* what the most extreme single group is worth once corrected. When those disagree, that disagreement is the finding.

**Bootstrap for differences of differences, by unit.** Bounded, skewed, unbalanced panels do not support normal-theory intervals on a difference of two differences. When the intervention was assigned to whole units (here, communities), `cluster_diff_in_diff` resamples units within each arm, keeping each unit's before and after rows together, then resamples rows within each unit. Resampling rows alone treats thousands of visits from a few communities as independent, and the interval comes out too narrow. `diff_in_diff` (rows resampled independently) remains for designs where rows really are the unit of assignment. In simulation with no true effect and 5 control units, the row bootstrap calls a "significant" effect about 65% of the time and the unit bootstrap about 15%. That's far better, but still above the nominal 5%, because five control units is few. Treat a borderline interval from a design like that as borderline.

**Calibration is tested, not assumed.** `tests/test_signalscan.py` checks that null data produces uniform p-values and at most a 15% rejection rate at α=0.05, that planted effects are recovered with the right sign and magnitude, that a genuine gradient is *not* flagged as leakage, and that a placebo design returns noise. A scanner that cannot tell planted signal from planted noise launders guesswork as statistics, which is worse than no scanner.

```bash
.venv/bin/python tests/test_signalscan.py     # 16/16
```

## Pointing it at other data

`signalscan.scanners` and `signalscan.stats` contain no domain knowledge. `signalscan/profiles/strep_a.py` contains no statistics — it only declares which questions are worth asking of this bundle. To audit a different dataset, write another profile.

```python
from signalscan import Report
from signalscan.scanners import scan_group_variation, scan_leakage

def audit(ds):
    rep = Report("my audit")
    rep.add(scan_group_variation(ds["events"], "failed", "site"))
    rep.extend(scan_leakage(ds["cases"], "outcome"))
    return rep
```

## Install

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
```

numpy, pandas and scipy only. The eight scripts in `analysis/` remain dependency-free standard-library Python, so they run anywhere even if this package cannot be installed.
