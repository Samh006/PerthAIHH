# Signal and noise audit: Strep A point-of-care dataset

| Verdict | Count | Meaning |
|---|---:|---|
| noise | 10 | indistinguishable from chance |
| signal | 9 | build on it |
| structural | 3 | a property of the encoding, not a finding |
| trap | 2 | will mislead |
| underpowered | 1 | too few observations to say |

## Build on this

Large, tested, and the comparison is fair.

| Claim | Verdict | Effect | p | n |
|---|---|---|---:|---:|
| RHD severity at diagnosis predicts valve surgery | signal | Mild 2.1% (n=3,354), Moderate 19.5% (n=2,428), Severe 87.1% (n=1,659) | 0 | 7,441 |
| the lab-paired subset is representative on positive | signal | True: 43.2% vs 42.4% | 0.579 | 5,922 |
| the lab-paired subset is representative on remoteness | signal | Very Remote: 68.7% vs 67.7% | 0.45 | 5,922 |
| the lab-paired subset is representative on result_turnaround_hours | signal | median 0.7 vs 0.7 | 0.953 | 5,922 |
| the point-of-care rollout shortened time to treatment (days, treated visits) | signal | -2.24 [-2.61, -1.67] |  | 5,653 |
| the point-of-care rollout raised same-day treatment (share of treated visits) | signal | +0.291 [+0.197, +0.362] |  | 5,653 |
| the design's false-positive rate is acceptable | signal | 0/3 placebos significant |  | 3 |
| the test_type effect on same_day_b survives adjustment for community_id | signal | +29.0% pooled vs +30.8% adjusted | 3.39e-106 | 5,356 |
| an untreated positive goes with more ARF in the next 6 weeks (register patients) | signal | Yes 18.7% (n=203), No 40.0% (n=25) | 0.0138 | 228 |

**RHD severity at diagnosis predicts valve surgery** — Monotone trend, z=60.8, spanning 85.0% from lowest to highest level. A gradient across an ordered exposure is the strongest observational evidence available here.

**the lab-paired subset is representative on positive** — No detectable difference in positive (True: 43.2% vs 42.4%), so a figure computed on the lab-paired subset is not obviously distorted by selection on this variable. Checked, rather than assumed.

**the lab-paired subset is representative on remoteness** — No detectable difference in remoteness (Very Remote: 68.7% vs 67.7%), so a figure computed on the lab-paired subset is not obviously distorted by selection on this variable. Checked, rather than assumed.

**the lab-paired subset is representative on result_turnaround_hours** — No detectable difference in result_turnaround_hours (median 0.7 vs 0.7), so a figure computed on the lab-paired subset is not obviously distorted by selection on this variable. Checked, rather than assumed.

**the point-of-care rollout shortened time to treatment (days, treated visits)** — 38 adopting units against 5 never-adopters (C003, C011, C012, C013, C034) over the same months; not-yet-adopted units are not used as controls. Treated 2.65 -> 0.366; controls 2.72 -> 2.68. Cell sizes [1853, 2866, 429, 505]. Interval from a two-stage bootstrap over units (community_id). Only 5 control units: the comparison rests on their trend, so name them when quoting this. The control group barely moves, which is what makes this credible.

**the point-of-care rollout raised same-day treatment (share of treated visits)** — 38 adopting units against 5 never-adopters (C003, C011, C012, C013, C034) over the same months; not-yet-adopted units are not used as controls. Treated 0.471 -> 0.762; controls 0.471 -> 0.471. Cell sizes [1853, 2866, 429, 505]. Interval from a two-stage bootstrap over units (community_id). Only 5 control units: the comparison rests on their trend, so name them when quoting this. The control group barely moves, which is what makes this credible.

**the design's false-positive rate is acceptable** — 0 of 3 testable untreated units returned a significant effect. One in twenty is the expected floor; materially more than that means the specification, not the intervention, is producing the result.

**the test_type effect on same_day_b survives adjustment for community_id** — Pooled difference +29.0%; weighted within-community_id difference +30.8% across 25 strata. The effect survives adjustment.

**an untreated positive goes with more ARF in the next 6 weeks (register patients)** — Treated vs untreated: Yes 18.7% (n=203), No 40.0% (n=25). Small numbers: 25 untreated positives and 10 ARF episodes, one of a handful of comparisons explored. A lead to confirm with more data, not a proof. Only register patients' ARF is visible.

## Traps and artefacts

These will actively mislead. Read before modelling anything.

| Claim | Verdict | Effect | p | n |
|---|---|---|---:|---:|
| current_priority predicts had_surgery | trap | 100.0% of events in 1 of 4 levels |  | 10,394 |
| given_date is 43% missing and needs imputing | structural | 43.1% blank |  | 568,433 |
| treatment_date is 53% missing and needs imputing | structural | 53.5% blank |  | 11,509 |
| days_to_treatment is 53% missing and needs imputing | structural | 53.5% blank |  | 11,509 |
| regions can be ranked by their ARF rate per 100,000 | trap | 159 of 320 groups too sparse |  | 7,702 |

**current_priority predicts had_surgery** — One-sided perfect separation: levels covering 79% of rows contain zero events, while 100% of all events sit in levels at or above a 50% rate. That is the signature of a field updated after the outcome, not of a risk factor. Cramer's V 0.93. Find the version of this field recorded before the outcome and use that instead.

**given_date is 43% missing and needs imputing** — Not missing data. Blankness is a deterministic function of 'status' (blank exactly when status is Missed), with no exceptions in 568,433 rows. The blank encodes the event's absence, so imputing it fabricates events and dropping those rows deletes the outcome. Analyse 'status' instead.

**treatment_date is 53% missing and needs imputing** — Not missing data. Blankness is a deterministic function of 'treated_for_gas_skin_infection' (blank exactly when treated_for_gas_skin_infection is No), with no exceptions in 11,509 rows. The blank encodes the event's absence, so imputing it fabricates events and dropping those rows deletes the outcome. Analyse 'treated_for_gas_skin_infection' instead.

**days_to_treatment is 53% missing and needs imputing** — Not missing data. Blankness is a deterministic function of 'treated_for_gas_skin_infection' (blank exactly when treated_for_gas_skin_infection is No), with no exceptions in 11,509 rows. The blank encodes the event's absence, so imputing it fabricates events and dropping those rows deletes the outcome. Analyse 'treated_for_gas_skin_infection' instead.

**regions can be ranked by their ARF rate per 100,000** — Groups whose rate rests on too few events to rank: R09 2011 (1 events, CV 100%), R09 2013 (1 events, CV 100%), R15 2012 (1 events, CV 100%), R15 2014 (1 events, CV 100%). A further 35 group(s) have no events at all, so their rate is zero by absence rather than by performance. A Poisson CV above 30% means the ordering is dominated by chance, so publish counts with intervals instead of a league table.

## Tested and discarded

Each of these is a plausible claim that did not survive testing.

| Claim | Verdict | Effect | p | n |
|---|---|---|---:|---:|
| a faulty analyser can be identified | noise | spread 12.0% | 0.232 | 6,200 |
| an operator needs retraining | noise | spread 18.2% | 0.471 | 6,200 |
| clinics can be ranked on analyser reliability | noise | spread 12.0% | 0.233 | 6,200 |
| a bad assay tube lot can be identified | noise | spread 3.2% | 0.104 | 6,200 |
| the analyser software version affects reliability | noise | spread 1.7% | 0.362 | 6,200 |
| carditis at ARF onset predicts later RHD | noise | No 47.4% (n=3,868), Yes 46.2% (n=3,834) | 0.293 | 7,702 |
| placebo: community_id=C003 changed days_to_treatment at 2024-01-01 | noise | +0.214 [-0.759, +1.2] |  | 637 |
| placebo: community_id=C012 changed days_to_treatment at 2024-01-01 | noise | +0.407 [-0.655, +1.95] |  | 599 |
| placebo: community_id=C011 changed days_to_treatment at 2024-01-01 | noise | -0.00876 [-1.07, +1.34] |  | 624 |
| placebo: community_id=C034 changed days_to_treatment at 2024-01-01 | underpowered |  |  | 540 |
| treating the same day rather than within a week goes with less ARF (register patients) | noise | same day 18.4% (n=103), 1-7 days 19.0% (n=100) | 0.92 | 203 |

**a faulty analyser can be identified** — 38 groups, permutation test. Observed dispersion 42.8 against 36.9 expected by chance. Worst group 'M1-E-62517' reaches p=0.0104 alone but p=0.4 once corrected for looking at all 38.

**an operator needs retraining** — 75 groups, permutation test. Observed dispersion 73.9 against 74.0 expected by chance. Worst group 'c027_rn2' reaches p=0.0283 alone but p=1 once corrected for looking at all 75.

**clinics can be ranked on analyser reliability** — 38 groups, permutation test. Observed dispersion 42.8 against 36.9 expected by chance. Worst group 'Sandy Beach Health Centre' reaches p=0.0104 alone but p=0.4 once corrected for looking at all 38.

**a bad assay tube lot can be identified** — 10 groups, permutation test. Observed dispersion 14.5 against 9.0 expected by chance. Worst group '25071A' reaches p=0.031 alone but p=0.31 once corrected for looking at all 10.

**the analyser software version affects reliability** — 3 groups, permutation test. Observed dispersion 2.0 against 2.0 expected by chance. Worst group '3.5.0.1342' reaches p=0.365 alone but p=1 once corrected for looking at all 3.

**carditis at ARF onset predicts later RHD** — No trend across ordered levels, so there is no dose-response here to build on.

**placebo: community_id=C003 changed days_to_treatment at 2024-01-01** — 1 adopting units against 4 never-adopters (C011, C012, C013, C034) over the same months; not-yet-adopted units are not used as controls. Treated 2.39 -> 2.44; controls 2.96 -> 2.81. Cell sizes [101, 200, 104, 232]. Interval from a two-stage bootstrap over units (community_id). Only 4 control units: the comparison rests on their trend, so name them when quoting this. The interval crosses zero.

**placebo: community_id=C012 changed days_to_treatment at 2024-01-01** — 1 adopting units against 4 never-adopters (C003, C011, C013, C034) over the same months; not-yet-adopted units are not used as controls. Treated 2.85 -> 3.09; controls 2.76 -> 2.59. Cell sizes [33, 80, 148, 338]. Interval from a two-stage bootstrap over units (community_id). Only 4 control units: the comparison rests on their trend, so name them when quoting this. The interval crosses zero.

**placebo: community_id=C011 changed days_to_treatment at 2024-01-01** — 1 adopting units against 4 never-adopters (C003, C012, C013, C034) over the same months; not-yet-adopted units are not used as controls. Treated 2.83 -> 2.8; controls 2.64 -> 2.62. Cell sizes [35, 69, 165, 355]. Interval from a two-stage bootstrap over units (community_id). Only 4 control units: the comparison rests on their trend, so name them when quoting this. The interval crosses zero.

**placebo: community_id=C034 changed days_to_treatment at 2024-01-01** — cell sizes [19, 57, 125, 339] (treated pre/post, control pre/post); need at least 20 in each

**treating the same day rather than within a week goes with less ARF (register patients)** — No trend across ordered levels, so there is no dose-response here to build on.
