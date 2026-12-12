# Methods

How every number was produced, and how to re-run it. No dependencies: Python 3.9+, standard library only. `pandas` is not installed and not needed.

```bash
cd /path/to/this/repo
python3 -I analysis/01_poct_accuracy_turnaround.py data
```

The `-I` flag runs Python in isolated mode, so nothing is imported from the data directory or the current directory. Every script takes the data directory as its one argument.

## Which script produces which figure

| Script | Produces |
|---|---|
| `01_poct_accuracy_turnaround.py` | PoCT/culture 2×2 and concordance, selection check on the lab-paired subset, turnaround by test type, failure rates by device, operator, lot, software and run sequence |
| `02_run_quality_noise_tests.py` | Permutation tests on all five run-metadata groupings, corrected binomial for the worst device, expired-tube check, protocol-deviation effects, Ct distributions for concordant vs discordant positives |
| `03_adherence_bands_confounders.py` | Adherence bands against recurrence and surgery, the `given_date` missingness rule, the notification-change artefact |
| `04_register_structure.py` | Register-side χ² tests (priority, severity, carditis, remoteness), PoCT availability and coverage, cross-cohort link counts |
| `05_leakage_and_did.py` | The `current_priority` leakage proof, adherence diff-in-diff with bootstrap CIs and placebo regions, small-numbers rate ranking |
| `06_treatment_chain.py` | Days to treatment by test type, treatment rates among positives, follow-up completion, the untreated-positive and abandoned-test counts |
| `07_adherence_continuous.py` | Continuous time-ordered logistic regression of recurrence on adherence, days-late distributions, missingness by region and year |
| `08_rollout_did_quiet_sites.py` | Staggered rollout diff-in-diff, wet-season test, quiet-site flags, clinic-month reliability flags with correction |

## Statistical choices, and why

**Permutation tests rather than per-group eyeballing.** To ask whether failure rates differ by device, we shuffle the failure labels across all 6,200 runs while holding group sizes fixed, 400 times, and compare the observed χ² against that null distribution. This tests the *whole grouping*, which is the question being asked. Looking at the worst group and quoting its p-value answers a different, much weaker question — and in this dataset the two answers disagree: the worst device reaches p=0.010 alone and p=0.40 after Bonferroni correction across 38 devices.

**Bootstrap rather than parametric CIs for differences-in-differences.** Adherence percentages are bounded and skewed, and the panel is unbalanced across regions, so a normal-theory interval on the difference of two differences is not trustworthy. We resample within each of the four cells, 300–400 times, and take the 2.5th and 97.5th percentiles.

**Placebo regions.** A diff-in-diff that only ever looks at treated regions cannot tell you its own false-positive rate. We ran the same design on five regions with no adherence initiative at the same cut years. Four crossed zero. The fifth, R07, did not — and it sits inside the notification-change block, so its composition is contaminated. One significant result in five is roughly the expected floor, which is why both real initiative effects are reported with that caveat attached.

**Time-ordering the adherence model.** Adherence is a per-patient-year series and recurrences happen in specific years. Regressing a patient's lifetime mean adherence on whether they ever had a recurrence mixes years before and after the event, which invites reverse causation. The reported model uses adherence in year *Y* to predict a recurrence in year *Y+1*, restricted to patient-years with observed follow-up: 44,461 rows, 1,821 events. The same-year specification is also reported for comparison and gives OR 1.014 — the conclusion does not depend on the choice.

**Logistic regression by Newton–Raphson** with standard errors from the inverted Hessian, implemented in `07_adherence_continuous.py`. Checked against the published benchmark's reporting convention: adherence is scaled per 10 percentage points so the coefficient is directly comparable to de Dassel's OR 0.83.

**The staggered rollout design.** Communities received PoCT between 2023-07-01 and 2025-01-01, and 21 of 59 never received it. Each rollout community is compared against its own pre-rollout period, and the 21 never-treated communities supply the counterfactual trend over the *same calendar months* (pre n=429, post n=505). Without that restriction the control mean would be contaminated by months the treated group never contributed to.

**Multiple-comparison correction on the reliability flags.** 137 clinic-months had above-baseline analyser failures and n≥8. Each gets an exact one-sided binomial p against the 5.0% pooled rate, then Bonferroni across all 137. None survives. This is reported as a null result because the Silver brief asks for untrustworthy-data flags, and the honest answer is that failure clustering here is not distinguishable from chance — the defensible flag is testing *volume*, not failure rate.

## Definitions used

- **Effective test result**: `result_2_if_repeat` where present, otherwise `result_1`. Repeats exist precisely because the first run was invalid, indeterminate or aborted, so the repeat is the result that counts.
- **Run failure**: analyser `interpretation` in {Invalid, Indeterminate, Aborted}. Pooled rate 5.0% of 6,200 runs.
- **Concordance**: PoCT and lab culture agreeing on detected/not-detected, over paired samples where the PoCT result resolved. 1,746 of 1,803.
- **Same-day treatment**: `gas_treatment.days_to_treatment` equal to 0, following the event's own prompt pack.
- **Quiet community-month**: month volume at or below 40% of that community's median month, for communities with a median of at least 3 tests and at least 6 active months. Each community is compared only against itself.
- **Wet season**: November to April inclusive, against May to October.
- **Mean adherence band**: thresholds at 40% and 80%, matching the AIHW delivery bands, used only for comparability. The primary adherence analysis is continuous.

## Reproducibility

Random seeds are fixed in every script that resamples (`random.Random(5)`, `(7)`, `(11)`). Re-running produces the figures in [FINDINGS.md](FINDINGS.md) exactly. No script writes to `data/`; all are read-only.

## What we did not do, and why

- **No imputation anywhere.** The only large block of blank values is structurally determined (see FINDINGS §3) and imputing it would fabricate doses.
- **No sensitivity or specificity reported** for PoCT against culture. The reasoning is in FINDINGS §3; the 2×2 is still printed by script 01 so the decision is auditable rather than hidden.
- **No model trained on `current_priority`,** or on any field updated after the outcome it would predict.
- **No age-standardisation** of the regional rates, because we do not report regional rate comparisons at all: the case counts behind them run as low as 2 per year.
- **No recurrence prediction model.** The effect it would rest on is absent from this data.
