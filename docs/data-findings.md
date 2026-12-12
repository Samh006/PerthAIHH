# Data findings

What we found going through `data/`, written so teammates and their AI assistants can trust it, and check it.

## How to verify
Every claim below has an ID (S1, D3, A2…). One script re-computes each claim from the raw files and prints `PASS` or `FAIL` beside the same ID:

```bash
pip install pandas tzdata          # tzdata only matters on Windows
python scripts/verify_findings.py  # from the repo root; takes about 5 seconds
```

- The script is read-only. Each check is a few lines of pandas you can read next to its ID.
- The numbers below are for the data as first committed (`52e3673`). If the data changes, the affected checks will `FAIL` and show the new values.
- Anything **not** checked by the script is marked *interpretation* or *open question*.

All data is synthetic (see the [README](../README.md)). The hackathon brief and rules are in [`hackathon.md`](hackathon.md).

**How this fits with the other docs.**
- This file is the checklist of data facts, each one machine-checked.
- [`FINDINGS.md`](FINDINGS.md) is the team's signal-vs-noise audit (permutation tests, the rollout DiD, the adherence results).
- [`DATA.md`](DATA.md) is the schema guide.

They agree. Where both give a number, the IDs here say which script reproduces it.

---

## TL;DR
- **The structure is clean.** Keys join, nothing is duplicated, dates are logical, summary tables add up, and the CSV matches the data dictionary. Don't spend time on basic cleaning (S1–S8).
- **The traps are analytical:**
  - 39 duplicate HL7 messages (D1).
  - A 2015 reporting change that looks like an ARF surge (D3).
  - An incomplete final month (D4).
  - Strong wet-season seasonality (D5).
  - Communities that go quiet (D6).
  - Analyser failures (D7).
  - UTC vs local dates (D9).
- **The trial and the register *can* be linked, partially** (L1, L2). The original README said they couldn't.
- **Positivity is flat across seasons, but volume isn't** (D5, D5b). A "sites going quiet" rule with an all-year baseline mostly flags the dry season. Compare like seasons and drop the partial final month (D16).
- **The headline:** against the 5 communities that never got PoCT, the rollout cut time to treatment by about 2.2 days. Same-day treatment rose from 47% to 76% of treated visits (A7).
- **Positivity stays flat** (A2): PoCT changes speed, not who tests positive.
- **Don't claim PoCT prevents ARF.** Only 49 ARF episodes link back to a trial visit (L2).

---

## The dataset at a glance
There are two populations, plus reference tables. Full column definitions are in `data/data_dictionary.csv`, and the HL7 format is in `data/README_POCT_HL7.md`.

| Cohort | Tables | Period | Key |
|---|---|---|---|
| **ARF/RHD register** | patients, arf_episodes, rhd_diagnoses, echocardiograms, surgery, prophylaxis_doses, adherence_summary | 2010-01 to 2025-12 | `patient_id` |
| **Strep A (GAS) trial** | gas_participants, gas_visits, gas_tests, gas_treatment, gas_outcomes, gas_poct_runs, gas_poct_hl7_messages.txt | 2023-01-01 to 2025-12-15 | `participant_id`, `visit_id` |
| **Reference / aggregate** | regions (20), communities (59), population, monthly_counts, age_bands, initiatives (6) | — | `region_id`, `community_id` |

How a trial visit fans out: **visit → one test → one treatment → one outcome**, and a PoCT test has 1–2 analyser runs.

| Join | Notes |
|---|---|
| `gas_visits.visit_id` → `gas_tests` / `gas_treatment` / `gas_outcomes` | Only for eligible visits (D11) |
| `gas_tests.test_id` → `gas_poct_runs.test_id` | PoCT tests only |
| `gas_poct_runs.message_control_id` ↔ HL7 `MSH-10` | `sample_id` `S003940` is visit `V003940` |
| `community_id` → `communities` → `region_id` → `regions` | Each community has one clinic and, if on PoCT, one analyser |
| `gas_participants.patient_id` → `patients` | Partial link (L1) |
| `arf_episodes.preceding_gas_visit_id` → `gas_visits` | Partial link (L2) |

---

## S: structure and integrity (all clean)

| ID | Claim |
|---|---|
| S1 | Row counts match the README for all 19 CSVs, e.g. 12,567 visits, 11,509 tests, 6,200 PoCT runs, 10,394 register patients and 568,433 prophylaxis doses. |
| S2 | No duplicate primary keys and no duplicate rows in any table. |
| S3 | All 22 foreign keys checked resolve, with zero orphans. |
| S4 | Every column matches `data_dictionary.csv`: blank % within 0.5 points, all values inside the allowed lists, and no missing or undocumented columns. |
| S5 | No impossible dates. No events before birth or after death, no visits before consent, no treatment before its visit. Sample date always equals visit date, `days_to_treatment` always equals the date difference, and `episode_type` First/Recurrent always matches date order. |
| S6 | The summary tables are exact recomputes of the raw rows: `adherence_summary` from `prophylaxis_doses`, `monthly_counts` from `arf_episodes`, and `rate_per_100k_indigenous` from `population`. |
| S7 | PoCT runs are fully consistent with tests. Every PoCT test has a run and no lab test does. Run results match `gas_tests.result_1`/`result_2`. No PoCT happens before a community's `poct_start_date`. There is exactly one analyser per clinic, no expired tubes, and a Ct value on every Detected run and no other. |
| S8 | 5,644 PoCT tests have one run and 278 needed a repeat (two runs). |

**So what:** you can trust `adherence_summary` and `monthly_counts` as shortcuts, and you can trust the parsed `gas_poct_runs.csv` instead of parsing HL7, once D1 is dealt with.

---

## D: things that can mislead an analysis
These are the "data that cannot be trusted" and "communities going quiet" material for Silver, and the caveats any Bronze chart needs.

| ID | Finding | What to do about it |
|---|---|---|
| **D1** | **The HL7 file has 6,239 messages but only 6,200 unique message IDs.** 39 messages were sent twice, and each pair is byte-identical. | If you parse HL7, de-duplicate on `MSH-10` or you'll double-count 39 runs. `gas_poct_runs.csv` is already de-duplicated. A live feed would do this too, so it's a good "data you can't trust" talking point. |
| D2 | After de-duplication, the HL7 and the CSV agree on every field: sample, operator, device, software, tube, MAC, result, Ct, times, approver and abort reason. | Use whichever is easier. |
| D2b | HL7 approver (`OBR-32`), de-duplicated: 1,856 runs were released by a named person, 4,185 show `N/A` (auto-released) and 159 show `System`. Both `N/A` and `System` are blank in the CSV. | Useful for "where a person says yes": about 30% of results had a human release. |
| **D3** | **ARF cases in regions R06–R10 jump from 42 (2014) to 91 (2015)** and stay high (97 in 2016). Initiative **I03 "Reporting change (notification starts)"** began in those regions on 2015-01-01. | Treat this as a **counting artefact, not more disease**. Don't draw a trend line across 2015 in R06–R10 without annotating it. |
| **D4** | **The data ends on 2025-12-15.** Dec 2025 has 202 visits, against 427 in Dec 2023 and 374 in Dec 2024. | Drop or clearly mark Dec 2025 as partial, or it'll look like testing collapsed. |
| **D5** | **Strong wet-season pattern in volume.** Visits average 443 a month in Jan–Feb but 270 in Jul–Sep (full months only). The four busiest months for ARF onset are Dec, Jan, Feb and Mar. | Any before/after comparison must compare the same calendar months. Any volume rule must compare like seasons (D16). The prompt pack explicitly asks for this. |
| D5b | **But positivity is not seasonal:** 42.7% wet (Nov–Apr) against 42.1% dry (May–Oct). | Don't "adjust positivity for the wet season"; there's nothing to adjust. The season matters for counts, not rates. |
| **D6** | **14 communities have months with zero visits** after their first visit. The clearest is **C005, with nothing at all from 2024-11 to 2025-02** (D6b). C048 has 6 empty months and C055 has 5. The full list is in the script output. | This is the raw material for "communities going quiet". Note: (a) some zeros are in Dec 2025 (D4); (b) small communities hit zero by chance, so judge each against its own history and population. **Flag, don't rank** (ground rule). |
| **D7** | **308 of 6,200 analyser runs (5.0%) failed**: invalid, indeterminate or aborted. Sandy Beach Health Centre had 8 failures in 61 runs (13%). Across tube lots the failure rate only ranges from 3.5% to 6.7%. | Always show counts beside rates: 8 of 61 is small. *Interpretation:* we found no strong lot or software-version effect. |
| D8 | **495 visits whose first result was positive were not treated, and 945 whose first result was negative were treated.** | Don't assume these are errors; clinicians may treat on symptoms. "Positive but untreated" is still a fair thing to surface to a clinic. *Open question for the domain specialist.* |
| **D9** | **Time zones.** HL7 and run times are UTC, while visit and sample dates are clinic local time. Converted to local time, all 6,200 runs fall on their sample date. Using the UTC date, only 5,484 do, so **716 runs (12%) would land on the wrong day**. | Convert to local time (WA +8, NT/SA +9:30, QLD +10, NSW +10/+11) before grouping by day or week. |
| D10 | 4 visits on or after their community's PoCT start date are flagged `poct_available = No`. No visit before the start is flagged Yes. | Minor. Use `poct_start_date` as the source of truth, or treat these as genuine outages. |
| D11 | 1,058 visits were not eligible for a test, and none of them has a test, treatment or outcome row. | Count these as visits, not tests. Don't treat them as missing data. |
| D12 | 9 of the 7,417 register patients with an echo priority have a `current_priority` that differs from their latest echo. | Minor. Mention it if you use priority. |
| D13 | 468 trial participants are "currently staying" away from their home community, yet every visit is recorded against the home community. | *Interpretation:* visit-level community means home community, so mobility is invisible in community counts. |
| D14 | 649 tests (5.6%) were not collected to protocol (insufficient sample, dry lesion, delay, and so on). | Can feed a "data quality this week" flag alongside D7. |
| **D16** | **A quiet-site rule needs a same-season baseline.** Flagging months at or below 40% of a community's all-year median gives 123 flags. Only 41 of them are wet-season, and 8 fall in the half-month of December 2025. Comparing each month with the same community's same-season median, without December 2025, gives 88 flags: 41 wet and 47 dry. | Use the same-season rule. It is now the rule in `analysis/08_rollout_did_quiet_sites.py`. D6's raw list of empty months is the starting point; D16 is the rule. |
| D15 | In the register, people who answered **"Prefer not to say"** were coded `indigenous_status = Indigenous` (137) or `Non-Indigenous` (14). | Indigenous-specific rates include some people who didn't say. Use `indigenous_status_detail` to exclude them if it matters. |

---

## L: links between the trial and the register
The original README said *"there is no key linking patient_id to participant_id"*. That was wrong, though the link is partial; the current README and DATA.md have it right.

| ID | Finding |
|---|---|
| L1 | 349 of 8,133 trial participants have a register `patient_id`. Sex and date of birth match the register for all 349. |
| L2 | 49 ARF episodes have a `preceding_gas_visit_id`: a trial visit 16–42 days before onset (median 31). By year: 10 in 2023, 17 in 2024, 22 in 2025. |

**So what:** Silver's "through to ARF" has to rest on these 49 episodes, which is too few for a strong claim (see A, below).

---

## A: early descriptive results (not causal)
Groups are set by the visit's community: **after PoCT start**, **before PoCT start** (communities that got PoCT later, before they got it) and **never PoCT** (5 trial communities). A positive means the first or repeat result was "Strep A detected".

| ID | Finding |
|---|---|
| A1 | Same-day treatment of treated **positives** is 71.2% after PoCT against 35.4% before and 36.6% never. Mean days to treatment is 0.43 against 3.23 and 3.22 (n = 2,339 / 1,519 / 524). The README's 47% → 76% (A7) counts all treated visits instead. Both are right; say which denominator you quote. |
| A2 | **Positivity is flat**: 42.6% after, 41.8% before, 43.5% never. PoCT changes how fast people are treated, not who tests positive. |
| A3 | Positives left untreated: 7.4% after, against 13.4% before and 13.2% never. |
| A4 | PoCT against lab culture: 1,833 PoCT samples also have a culture result. 30 were still invalid after a repeat, and of the 1,803 that resolved, **1,746 agree: 96.8% concordance** (751 both positive, 995 both negative, 17 PoCT-negative/culture-positive, 40 PoCT-positive/culture-negative). We report concordance, **not** sensitivity/specificity. Culture is a weaker reference than the molecular test it would be judging; see [FINDINGS.md §3](FINDINGS.md#culture-is-not-a-gold-standard-for-a-molecular-test). |
| A5 | **Staggered rollout:** communities starting PoCT per quarter: 2023Q3 9, Q4 6, 2024Q1 5, Q2 3, Q3 4, Q4 8, 2025Q1 3. |
| A6 | Of 59 communities, 38 are in the trial with PoCT, 5 are in the trial but never got PoCT, and 16 are not in the trial (and have no trial visits). |
| **A7** | **The README headline, reproduced.** Unit is a treated visit, whatever the result: 974 of 5,356 follow a non-positive result. The controls are the 5 never-PoCT communities with data (C003, C011, C012, C013, C034), restricted to the same calendar months. **DiD −2.24 days.** Same-day treatment is 47.1% before, 76.2% after and 47.9% in controls. The interval (about −2.6 to −1.7) comes from resampling whole communities, in `analysis/08` and `signalscan`. |

**Caveats, before anyone puts A1 on a slide:**
- A1 is a raw comparison: "before" is earlier calendar time than "after", so seasonality (D5) and trends can leak in. A7 fixes that by matching the controls on calendar month. It still uses only never-PoCT communities as controls, not the not-yet-rolled-out ones, so it is a pooled DiD, not an event study.
- "Never PoCT" is only 5 communities. Always say 5, not 21.
- A4 only covers samples sent to the lab. signalscan checks that subset against the rest on positivity, remoteness and turnaround and finds no difference, but it's still not a random sample.
- The ARF outcome rests on 49 linked episodes (L2), so we would **not** claim PoCT reduces ARF from this data.

---

## C: the care cascade: completion, not speed
From `analysis/10_care_cascade.py`; each ID is re-checked by `scripts/verify_findings.py`.

| ID | Finding |
|---|---|
| **C1** | **Positives left untreated: 13.4% on the lab pathway (316/2,361) against 7.4% with an analyser (187/2,524).** By community and period: rollout communities 13.4% before their analyser and 7.4% after. Communities that never got one stay at 13.2% over the same years. So the drop goes with the analyser, not with time. |
| C2 | Untreated positives are mostly people the service lost touch with: follow-up was completed for 7.2% of them (36/503), against 41.7% of treated positives (1,828/4,382). |
| **C3** | **Among register patients, ARF followed an untreated positive within 6 weeks in 40% (10/25), against 18.7% (38/203) after a treated one.** Fisher exact p=0.020, OR 2.9; signalscan's two-proportion test gives p=0.014. **Small numbers:** 10 events, one of a handful of comparisons. A lead to confirm, not a proof. Only register patients' ARF is visible, so this is about people who have had ARF or RHD before. |
| **C4** | **Speed doesn't move it:** same-day treatment 18.4% (19/103) against 1–7 days 19.0% (19/100), p=1.0. |
| C5 | **Two tempting claims that fail.** (a) Region-month positives correlate with ARF (r=+0.44), but once test volume is removed it's r=−0.01. It stays at zero from two months before to two months after, and the raw link runs as strongly backwards in time as forwards. One blip, +0.11 at three months, is one look in six and falls outside the 2–6 week window in which Strep A triggers ARF. (b) Community-month positivity varies exactly as chance predicts (dispersion ratio 0.99), so an outbreak alarm would only raise false alerts. |

**So what:** the analyser's value in this data is not the two days. It's the people who would otherwise never be treated, and not being treated is what goes with ARF. That's what "Close the loop" is built on.

---

## M: a mentor's questions (rain, hotspots, prediction, conditions at home)
From `analysis/11_mentor_questions.py`; re-checked by `scripts/verify_findings.py`.

| ID | Question | Finding |
|---|---|---|
| M1 | "When the rain comes, infection shoots up" | Calendar month alone explains **R²=0.90** of monthly test volume. Wet-season months run 1.34×, 1.48× and 1.39× dry-season months in 2023–25, nearly the same every year. Positivity doesn't move (D5b). **Rain changes how many people come in, not how many have Strep A**, and there's at most ~10% of volume left for rainfall to explain. The communities are invented, so joining real rainfall would test the data generator, not the world. |
| M2 | "Identify the hotspots" | Community positivity ranges 33.7–52.1%, but that spread is **0.88× chance**. Remote 42.6% vs very remote 42.5%. Positives per head track tests per head (r=0.61). **There are no hotspots, only places that test more.** A hotspot map also ranks communities, which the ground rules bar. |
| **M3** | "Predict the future" | **Workload yes, infection no.** Backtesting every clinic's 2025 months from its own history, a same-season median forecasts tests with error 2.26 (vs 2.66 flat, 3.00 same-month-last-year; mean 7.5 a month, near the floor chance sets). Positives: 1.44 vs 1.57, barely better than flat. **So forecast analyser cartridges and staff for the season, not outbreaks.** |
| M4 | "Overcrowding, housing, water, showers" | The data has no household measures, only modelled programmes. Rate ratios against comparable regions: remote housing upgrade **0.81 [0.62, 1.05]** (R06 vs R07–R10, which share its reporting change), pointing the right way but not distinguishable from chance. Skin-sore screening 0.97 [0.79, 1.20] while running, 1.25 [1.02, 1.55] after it stopped, an on/off pattern too weak to claim across four comparisons. Community prevention 0.90 [0.69, 1.17]. |
| M5 | (is there a home/environment signal at all?) | Infection doesn't recur in the same person beyond chance: next visit positive 43.3% after a positive vs 43.0% after a negative; person-level dispersion 1.01. **Whatever drives Strep A at home isn't in this data**; it's a gap for real, community-governed data. |

---

## What we would not claim (draft for the hand-in)
- That PoCT prevents ARF or RHD directly. Among register patients, ARF after a positive is 23.7% with an analyser against 18.2% without (p=0.33). The link we see runs through treatment (C3), not speed (C4).
- That faster treatment prevents ARF (C4).
- That Strep A positives predict ARF, or that the data has outbreaks to detect (C5).
- That rain drives infection (M1), that there are hotspots (M2), or that infection can be forecast (M3).
- That housing or prevention programmes worked (M4). The housing result points the right way but isn't distinguishable from chance.
- A sensitivity or specificity for PoCT against culture (A4). Culture is the weaker test.
- That a community "went quiet" because of a dry-season dip (D16).
- That the 2015 rise in R06–R10 is real (D3).
- Anything about a single small community from one month's numbers (D6, D7).
- That any community is "worse" than another. The ground rules forbid ranking.

## Open questions
- **For the domain specialist:**
  - Is treating negatives or not treating positives expected clinical practice (D8)?
  - What counts as a meaningful drop in testing for a remote clinic (D6)?
- **Analysed elsewhere:** the two adherence programmes, I04 outreach nurses (R05) and I06 recall upgrade (R16), are in [FINDINGS.md](FINDINGS.md). Each is about +10 pp, but each covers a single region, so treat them as suggestive (see METHODS).
- **Not yet analysed:**
  - The incidence programmes I01 skin sore screening (R01–R02), I02 housing (R06) and I05 community prevention (R11–R12).
  - Testing rates per head of population (`communities.population`) rather than raw counts.

## Reproducing the exploration
`scripts/verify_findings.py` re-checks the claims above. If you find something new, add it as a new ID in this doc **and** a matching `check(...)` in the script, so the next person can verify it too.
