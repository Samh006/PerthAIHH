# Signal and noise audit

Every figure is computed from `data/` by the scripts in `analysis/`. Permutation tests use 400 draws; bootstrap confidence intervals use 300–400 resamples. Seeds are fixed, so re-running reproduces these numbers exactly.

The short version: about ten effects in this dataset are large and survive testing. A much wider surface of plausible-looking detail is chance. Knowing which is which is the whole task.

---

## 1. What holds

| Effect | Size | n | Why it survives |
|---|---|---|---|
| Turnaround, PoCT vs lab culture | **0.70 h vs 84.0 h** median | 11,509 | Whole population, no subsetting, no reference test needed |
| Days to treatment | **0 d vs 3 d** median | 5,356 | Operational measure, clinically coherent direction |
| Same-day treatment | **76.3% vs 47.3%** | 5,356 | Same chain, measured where treatment is indicated |
| Positives actually treated | **92.6% vs 86.6%** | 4,885 | Measured only on positives |
| **Staggered PoCT rollout, diff-in-diff** | **−2.24 days** 95% CI [−2.60, −1.83] | 4,719 | Communities compared against those not yet rolled out, same calendar months |
| Same, as same-day share | **47.1% → 76.2%**, controls flat at 47.9% | 4,719 | The control group barely moves, which is what makes this credible |
| RHD severity at diagnosis → surgery | **2.1% / 19.5% / 87.1%** | 7,441 | Monotone, and measured *at diagnosis*, so pre-outcome |
| Outreach injection nurses (R05, 2020) | **+9.94 pp** 95% CI [+6.59, +13.14] | 4,344 pt-yrs | Diff-in-diff, survives placebo regions |
| Clinic recall upgrade (R16, 2017) | **+11.52 pp** 95% CI [+6.31, +17.02] | 1,383 pt-yrs | Diff-in-diff, survives placebo regions |
| Notification-change artefact | **+106% vs +23%** elsewhere | 3,840 region-months | A recording artefact, not disease. Kills any naive trend claim |
| Communities gone quiet on testing | **123 community-months** | 59 communities | Volume against each community's own median |
| Untreated positives | **503** | — | 55 referred, 36 followed up |
| Abandoned unresolved tests | **30** | — | 1 retested, 12 treated anyway |
| PoCT access gap | **48.5%** of eligible visits | 11,509 | No analyser available; falls back to the 84 h path |

The rollout diff-in-diff is the headline. It is the literal Silver ask, it has a clean never-treated control group, and the control group stays flat.

## 2. What is chance

Each of these is a project worth building once and then throwing away. Permutation p-values test the whole grouping against a constant-rate null, which is the right test — not a per-group eyeball.

| Tempting claim | Test | Result | Verdict |
|---|---|---|---|
| "Device M1-E-62517 is faulty" (13.1% failures) | 38 devices, permutation | **p=0.247** | chance |
| "Operator c021_rn1 needs retraining" | 75 operators, permutation | **p=0.490** | chance |
| A clinic quality league table | 38 clinics, permutation | **p=0.247** | chance |
| "Tube lot 25071A is bad" | 10 lots, permutation | **p=0.145** | chance |
| "The analyser needs a software upgrade" | 3 versions, permutation | **p=0.328** | chance |
| That worst device, taken on its own | binomial, then corrected | **p=0.010 → 0.40** | multiplicity |
| "Clinics had untrustworthy months" | 137 clinic-months, n≥8 | **0 of 137 survive** correction | chance |
| "Triage by Ct value" | Ct, lab-confirmed vs discordant | **25.9 vs 25.8** | no signal |
| "Low adherence predicts recurrence" | bands, χ²=1.0 on 2 df | 19.3 / 20.3 / 20.3% | no signal |
| Same, continuous and time-ordered | 44,461 patient-years | **OR 1.021** [1.006, 1.036] | wrong direction |
| Same, below-80% binary | 44,461 patient-years | **OR 0.888** [0.808, 0.977] | wrong direction |
| "Carditis predicts RHD" | χ²=1.1 on 1 df | 47.4% vs 46.2% | absent |
| "Expired tubes cause failures" | run date vs tube expiry | **0 runs** on expired tubes | no cases |
| "Account for the wet season" | wet vs dry positivity | **+0.5 pp** [−1.3, +2.4] | no seasonality |
| "PoCT access is worse in Very Remote" | χ²=5.0 on 1 df, n=11,509 | 50.0% vs 47.8% | significant, trivial |
| Ranking regions by rate per 100,000 | case counts behind the rate | 2 cases/year in R17–R20 | Poisson noise |

### The adherence result is the one to say out loud

Published NT register data give **OR 0.83 per 10 percentage points** of adherence (95% CI 0.75–0.92) and **OR 4.00** below the 80% target. Modelled the same way on 44,461 patient-years here — continuous, with adherence in one year predicting recurrence in the next — this dataset returns **OR 1.021** and, for below-80%, **OR 0.888**. Both point the wrong way. Both are "significant" only because n is large.

The best-established effect in the field is **not encoded in this data**. A recurrence model trained on adherence here fits noise, whatever its AUC. (de Dassel et al., *J Am Heart Assoc* 2018;7(24):e010223.)

## 3. The traps

### `current_priority` is a post-outcome field

All **1,987** surgeries belong to priority-1 patients. Priorities 2, 3 and 4 have a surgery rate of **0.0%**. Train on it and you get roughly 99% accuracy from a model that has learned nothing, because the field is updated *after* the event it appears to predict.

The honest substitute is `severity_at_diagnosis`, recorded at diagnosis: **2.1% → 19.5% → 87.1%** across mild, moderate and severe. Still large, and legitimate.

### The 43% blank `given_date` is not missing data

Across all **568,433** dose records, **zero** disagree with the rule *blank date if and only if status is Missed*. The blank is the encoding of "no dose was given". Imputing it manufactures injections that never happened; dropping those rows deletes the outcome.

Its spread across regions — **33.1% to 62.0%** — is therefore the delivery-failure signal itself, not a documentation artefact. The same pattern holds in `gas_treatment`, where 53.5% blank means "not treated".

Days-late is computable on 100% of non-missed doses: `Given` runs 0–7 days (median 3), `Given Late` runs 8–27 (median 16). But there is no published head-to-head showing days-late beats doses-missed, so treat timing as exploratory.

### Culture is not a gold standard for a molecular test

Molecular Strep A PoCT reports sensitivity at or near 100% against culture but specificity of only 79–96%, with PPV as low as 35–49% in remote or low-prevalence settings. Adjudication in those studies attributes most PoCT-positive/culture-negative discordance to burden below the culture threshold, non-viable organisms or transport delay — not to test error. Computing specificity against culture measures the comparator.

**And this dataset lets us prove the point.** Real discordants sit at high Ct because they are low-burden true positives: Ralph found median Ct **36.0** for PoCT-positive/culture-negative against **26.6** for culture-positive. The 40 discordants here sit at **25.8**, against 25.9 for lab-confirmed positives — indistinguishable. So this dataset's discordance is injected misclassification, not the real imperfect-reference pattern.

That is a tested reason to report **96.8% concordance** (1,746 of 1,803) plus the discordance breakdown, and to decline the sensitivity and specificity the arithmetic would otherwise produce (97.8% / 96.1%).

Sources: Ralph 2019 *OFID* 100%/79.3% n=145 · Ferrieri 2021 100%/83.5% n=375 · Taylor 2021 *JCM* 100%/90.4%, composite reference lifts it to 95.8% · Roche cobas Strep A package insert 98.3%/94.2% n=570 · Pickering 2026 *CMI Comms* 85.0%/81.0% in Kimberley schools · Reitsma 2009 *J Clin Epidemiol* 62(8):797–806 on imperfect and partially-applied reference standards.

### Three smaller ones

- The cross-cohort link is **49 ARF episodes** (0.6%) and 349 linked participants (4.3%). Narrative only, never a model.
- A cross-sectional mean adherence per patient mixes years before and after the outcome, inviting reverse causation. Time-order it or drop it.
- Remoteness and adherence are strongly associated (χ²=237) but run **opposite** to the real world: Very Remote best at 36.5% in the top band, Major City worst at 15.4%. Real inside this synthetic data, not generalisable, and not a deficit finding about remote communities.

## 4. The AIHW bands are a reporting convention, not biology

The 80% target is a programme-level convention that the one study designed to test it retrospectively supports but explicitly declines to establish as optimal. The 40% boundary is weaker: the fractional-polynomial curve that produced it was **not statistically better than a straight line** (P=0.604), and the companion design implied a threshold nearer 25%.

Report the bands for comparability with national figures. Do not treat them as strata. And because register data are documented to **underestimate** true adherence, the honest label is **register-recorded delivery**, not patient adherence or patient behaviour. (de Dassel 2017, PMID 28562621.)

## 5. Rules we designed around

The house rules bar "diagnosing or triaging patients" and "scoring or ranking of communities".

- **No league tables.** Barred by rule, and unsupported by the data: clinic, device, operator and lot differences all test as chance.
- **Quiet-site flags are operational, not evaluative.** A flag says testing volume fell against that community's own history. It means "worth a phone call", not "this community is failing". The comparison is always a community against itself.
- **The follow-up list is care coordination, not triage.** It surfaces test results already in the record, for a named nurse to act on. It makes no prediction, assigns no score, and ranks nobody. Nothing in it reaches a patient without that nurse saying yes.
- **Strengths framing.** Where a comparison would read as a deficit statement about a community, we report the service measure instead — time to treatment, analyser availability, testing volume — because those are what a health service can change.

## 6. Open gaps

- Of five research angles pursued, only Strep A PoCT accuracy and BPG adherence verified against primary sources. ARF latency and progression, the epidemiological traps, and Indigenous data governance returned no verified citations — so the trap findings here rest on our own tests of this data, which for a judged claim is the stronger footing anyway.
- An attempt to source Aboriginal clinical governance requirements to the implementation literature did not verify. Cite the CARE principles, Maiam nayri Wingara and the AIATSIS Code directly, and state governance as a design commitment in the team's own voice.
- The Roche insert's reported 1.2–1.4% invalid rate should be quoted as the insert's figure, not as an expected baseline for synthetic data. This dataset runs at 5.0%.
- One of five placebo regions in the adherence diff-in-diff showed a significant effect (−4.88 pp). It sits inside the notification-change block, so its composition is contaminated. One in five is roughly the false-positive floor, and saying so beats hiding it.
