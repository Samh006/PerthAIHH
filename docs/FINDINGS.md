# Signal and noise audit

Every figure is computed from `data/` by the scripts in `analysis/`, except published figures we compare against, which are cited where they appear. Permutation tests use 400 draws; bootstrap confidence intervals use 300–400 resamples. Seeds are fixed, so re-running reproduces these numbers exactly.

The short version: about ten effects in this dataset are large and survive testing. A much wider surface of plausible-looking detail is chance. Knowing which is which is the whole task.

---

## 1. What holds

| Effect | Size | n | Why it survives |
|---|---|---|---|
| Turnaround, PoCT vs lab culture | **0.70 h vs 84.0 h** median | 11,509 | Whole population, no subsetting, no reference test needed |
| Days to treatment | **0 d vs 3 d** median | 5,356 | Operational measure, clinically coherent direction |
| Same-day treatment | **76.3% vs 47.3%** | 5,356 | Same chain, measured where treatment is indicated |
| Positives actually treated | **92.6% vs 86.6%** | 4,885 | Measured only on positives |
| **PoCT rollout, diff-in-diff** | **−2.24 days**, 95% CI [−2.58, −1.73] | 5,653 | Rollout communities before vs after their own start, against the **5 never-PoCT communities with data** (C003, C011, C012, C013, C034) over the same calendar months. Interval resamples whole communities |
| Same, as same-day share of treated visits | **47.1% → 76.2%**, controls flat at 47.9% | 5,653 | The control group barely moves, which is what makes this credible. Denominator is treated visits: 974 of 5,356 follow a negative or unresolved result |
| RHD severity at diagnosis → surgery | **2.1% / 19.5% / 87.1%** | 7,441 | Monotone, and measured *at diagnosis*, so pre-outcome |
| Outreach injection nurses (R05, 2020) | **+9.94 pp** 95% CI [+6.59, +13.14] | 4,344 pt-yrs | Diff-in-diff. About twice the largest of 5 placebo regions (−4.9 pp). One treated region, so the interval is too narrow: suggestive, see METHODS |
| Clinic recall upgrade (R16, 2017) | **+11.52 pp** 95% CI [+6.31, +17.02] | 1,383 pt-yrs | Same design and the same caveat |
| Notification-change artefact | **+106% vs +23%** elsewhere | 3,840 region-months | A recording artefact, not disease. Kills any naive trend claim |
| Communities gone quiet on testing | **88 community-months** in 26 communities | 43 communities with tests | Volume against each community's own median **for the same season**, partial final month excluded. 41 wet-season, 47 dry |
| **Positives left untreated, by pathway** | **13.4% lab vs 7.4% PoCT** | 4,885 positives | Rollout communities drop from 13.4% to 7.4% when the analyser arrives; never-PoCT communities stay at 13.2% over the same years (`analysis/10`) |
| **Untreated positive → ARF within 6 weeks** (register patients) | **40% (10/25) vs 18.7% (38/203)**, Fisher p=0.020 | 228 positives | Small numbers: 10 events, one of a handful of comparisons. A lead, not a proof. Only register patients' ARF is visible |
| Duplicate messages in the raw HL7 feed | **39** of 6,239 | 6,200 runs | Byte-identical resends, 14 of them positives. De-duplicate on `MSH-10`; every field then matches the CSV |
| Untreated positives | **503** | — | 55 referred, 36 followed up |
| Abandoned unresolved tests | **30** | — | 1 retested, 12 treated anyway |
| PoCT access gap | **48.5%** of eligible visits | 11,509 | No analyser available; falls back to the 84 h path |

**The care cascade is the finding that takes it further.** The analyser's value in this data isn't the two days it saves: among register patients, same-day and 1–7-day treatment are followed by ARF equally often (18.4% vs 19.0%). What goes with ARF is not being treated at all (40% vs 18.7%, small numbers), and the analyser nearly halves untreated positives (13.4% → 7.4%, flat at 13.2% where it never arrived). That's the case for closing the loop on every positive result.

The rollout diff-in-diff is the headline. It is the literal Silver ask, it has a never-treated control group, and the control group stays flat. Two caveats to say with it:
- The control group is **5 communities**. 21 never got PoCT, but 16 are outside the trial with no visits.
- The design compares against never-adopters only. It doesn't use not-yet-rolled-out communities as controls, so it is a pooled before/after DiD, not an event study.

Resampling visits instead of communities gave [−2.60, −1.83]. That was too narrow, because PoCT was assigned to whole communities. In simulation with 5 controls, the visit bootstrap finds a false effect about 65% of the time; the community bootstrap does about 15% (`tests/test_signalscan.py`). The real effect sits far outside either.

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
| "Faster treatment prevents ARF" | register patients, same-day vs 1–7 days | **18.4% vs 19.0%**, p=1.0 | no signal: what matters is being treated at all |
| "Strep A positives predict ARF" | region-months, region and month means removed | r=+0.44 raw, **−0.01** beyond test volume; as strong backwards in time | test volume, not early warning |
| "Build an outbreak alarm" | community-month positivity dispersion | ratio **0.99** | chance: every alert would be false |
| "Rain makes infection shoot up" | calendar month vs monthly tests; wet/dry by year | R²=**0.90**; 1.34× / 1.48× / 1.39× | season moves volume, not infection; no room for a rain model (`analysis/11`) |
| "Find the hotspots" | community positivity, 43 communities | **0.88×** chance; remote 42.6% vs very remote 42.5% | no hotspots, only places that test more |
| "Predict outbreaks" | 2025 backtest of positives per clinic-month | same-season 1.44 vs flat 1.57 | not forecastable. Workload is: tests 2.26 vs 2.66 |
| "Housing / prevention programmes cut ARF" | Poisson rate ratios vs comparable regions | housing **0.81 [0.62, 1.05]**; screening 0.97 running, 1.25 after; prevention 0.90 | not distinguishable from chance; housing points the right way |
| "Infection clusters in the same people / homes" | next visit after positive vs negative; person dispersion | 43.3% vs 43.0%; **1.01** | not encoded in this data |
| "Account for the wet season" (positivity) | wet vs dry positivity | **+0.5 pp** [−1.3, +2.4] | no seasonality in positivity |
| "Account for the wet season" (volume) | wet vs dry tests per month | **1.40×** | real, and it matters: an all-year quiet-site baseline flagged 82 dry months against 41 wet, so the rule now compares like seasons |
| "PoCT access is worse in Very Remote" | χ²=5.0 on 1 df, n=11,509 | 50.0% vs 47.8% | significant, trivial |
| Ranking regions by rate per 100,000 | case counts behind the rate | 2 cases/year in R17–R20 | Poisson noise |

### The adherence result is the one to say out loud

Published NT register data, linked to NT hospital admissions, give **OR 0.83 per 10 percentage points** of adherence (95% CI 0.75–0.92) and **OR 4.00** (95% CI 1.72–9.29) below the 80% target. Both come from that paper's case-control analysis (97 cases, 194 controls). Modelled the same way on 44,461 patient-years here — continuous, with adherence in one year predicting recurrence in the next — this dataset returns **OR 1.021** and, for below-80%, **OR 0.888**. Both point the wrong way. Both are "significant" only because n is large.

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

Against throat culture, molecular Strep A tests (Xpert Xpress Strep A, cobas Liat) report sensitivity of 98–100% but specificity of only 79–94%. In Australian studies, the share of molecular positives confirmed by culture was 49% (Ralph, 24 of 49) and 35% (Pickering, ID NOW in Kimberley schools, where sensitivity was also lower at 85%). Where discordant results were examined, they looked like real organisms below culture's threshold, not test error. Ralph found higher Ct values in them, and Taylor confirmed many with a second PCR. Computing specificity against culture partly measures the comparator.

**And this dataset lets us prove the point.** Real discordants sit at high Ct because they are low-burden true positives. Ralph et al. (Xpert Xpress Strep A at Royal Darwin Hospital, a desktop analyser the authors say is not a true point-of-care test) found a median Ct of **36.0** for the 25 Xpert-positive/culture-negative samples, against **26.6** for the 24 culture-positive. The 40 discordants here sit at **25.8**, against 25.9 for lab-confirmed positives, which is indistinguishable. So this dataset's discordance is injected misclassification, not the real imperfect-reference pattern.

That is a tested reason to report **96.8% concordance** (1,746 of 1,803) plus the discordance breakdown, and to decline the sensitivity and specificity the arithmetic would otherwise produce (97.8% / 96.1%).

Sources, each checked against the primary paper or insert on 12 Dec 2026 (sensitivity/specificity against culture):
- Ralph AP et al., *OFID* 2019;6(4):ofz097. Xpert Xpress Strep A, Royal Darwin Hospital, n=145, 100%/79.3%.
- Ferrieri P et al., *Curr Microbiol* 2021;78(8):2956–60. Xpert Xpress Strep A, US laboratory study, n=375, 100%/83.5% (abstract checked).
- Taylor A et al., *J Clin Microbiol* 2021;59(12):e0097821. Xpert Xpress Strep A, Middlemore Hospital NZ, n=205, 100%/90.4%. The 95.8% specificity uses a composite reference (culture, or both Xpert and a second PCR positive) that includes the test being evaluated, so it favours that test.
- Roche cobas Strep A package insert, rev. 07806124190-04EN. All-site n=570, 98.3%/94.2%. Invalid rate 1.2% overall and 1.4% at CLIA-waived sites.
- Pickering J et al., *CMI Communications* 2026;3(2):105192. Molecular PoCT (ID NOW) in symptomatic children at two Kimberley schools, 85.0%/81.0%, PPV 35.4%. Figures seen in the abstract only; confirm against the full text before quoting.
- Reitsma JB et al., "A review of solutions for diagnostic accuracy studies with an imperfect or missing reference standard", *J Clin Epidemiol* 2009;62(8):797–806.

### Three smaller ones

- The cross-cohort link is **49 ARF episodes** (0.6%) and 349 linked participants (4.3%). Narrative only, never a model.
- A cross-sectional mean adherence per patient mixes years before and after the outcome, inviting reverse causation. Time-order it or drop it.
- Remoteness and adherence are strongly associated (χ²=237) but run **opposite** to the real world: Very Remote best at 36.5% in the top band, Major City worst at 15.4%. Real inside this synthetic data, not generalisable, and not a deficit finding about remote communities.

## 4. The AIHW bands are a reporting convention, not biology

The 80% target is a programme-level convention. The one study designed to test it retrospectively supports it but explicitly declines to establish it as optimal. The 40% boundary is weaker. In that study's case-control analysis, the fractional-polynomial curve that suggested it was **not statistically better than a straight line** (P=0.604). The same paper's case-crossover analysis suggested a threshold nearer 25%, and that curve was not better than a straight line either (P=0.220). The authors present both as needing confirmation. (de Dassel et al., *J Am Heart Assoc* 2018;7(24):e010223.)

Report the bands for comparability with national figures, but don't treat them as strata. Register data are documented to **underestimate** true adherence: after data cleaning, mean adherence rose from 63.5% to 67.3% (de Dassel et al., *PLoS ONE* 2017;12(5):e0178264, PMID 28562621). So the honest label is **register-recorded delivery**, not patient adherence or patient behaviour.

## 5. Rules we designed around

The house rules bar "diagnosing or triaging patients" and "scoring or ranking of communities".

- **No league tables.** Barred by rule, and unsupported by the data: clinic, device, operator and lot differences all test as chance.
- **Quiet-site flags are operational, not evaluative.** A flag says testing volume fell against that community's own history. It means "worth a phone call", not "this community is failing". The comparison is always a community against itself.
- **The follow-up list is care coordination, not triage.** It surfaces test results already in the record, for a named nurse to act on. It makes no prediction, assigns no score, and ranks nobody. Nothing in it reaches a patient without that nurse saying yes.
- **Strengths framing.** Where a comparison would read as a deficit statement about a community, we report the service measure instead — time to treatment, analyser availability, testing volume — because those are what a health service can change.

## 6. Open gaps

- Of five research angles pursued, only Strep A PoCT accuracy and BPG adherence verified against primary sources. ARF latency and progression, the epidemiological traps, and Indigenous data governance returned no verified citations — so the trap findings here rest on our own tests of this data, which for a judged claim is the stronger footing anyway.
- An attempt to source Aboriginal clinical governance requirements to the implementation literature did not verify. Cite the CARE principles, Maiam nayri Wingara and the AIATSIS Code directly, and state governance as a design commitment in the team's own voice.
- The Roche insert's invalid rate (1.2% across all sites, 1.4% at CLIA-waived sites) should be quoted as the insert's figure, not as an expected baseline for synthetic data. This dataset runs at 5.0%.
- One of five placebo regions in the adherence diff-in-diff showed a significant effect (−4.88 pp). It sits inside the notification-change block, so its composition is contaminated. One in five is roughly the false-positive floor, and saying so beats hiding it.
