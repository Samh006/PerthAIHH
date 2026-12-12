# The data

20 CSV files (19 tables plus the data dictionary) and one raw HL7 message file in `data/`, all synthetic. `data/data_dictionary.csv` documents every column, its type, allowed values and blank rate — read it first. `data/README_POCT_HL7.md` covers the analyser message format.

> Every record is made up by a script. There are no real people, clinics, devices or staff in it.

## Two cohorts that do not join

This is the first thing to understand. The dataset holds **two separate populations**:

| | Register cohort | GAS trial cohort |
|---|---|---|
| Key | `patient_id` | `participant_id`, `visit_id` |
| Period | 2010–2025 | 2023–2025 |
| What it is | ARF/RHD register: episodes, diagnoses, echoes, surgery, prophylaxis | Strep A testing programme: visits, tests, treatment, outcomes, analyser runs |

They are linked only by `gas_participants.patient_id`, present on **349 of 8,133** participants (4.3%), and by `arf_episodes.preceding_gas_visit_id`, present on **49 of 7,702** episodes (0.6%). That is enough to tell a story and nowhere near enough to fit a model.

## Register cohort

| File | Rows | What it is |
|---|---:|---|
| `patients.csv` | 10,394 | Demographics, region, community, current priority |
| `arf_episodes.csv` | 7,702 | ARF episodes: onset, certainty, carditis, first or recurrent |
| `rhd_diagnoses.csv` | 7,441 | RHD diagnoses: date, severity and priority *at diagnosis* |
| `echocardiograms.csv` | 58,148 | Echo results over time |
| `surgery.csv` | 1,987 | Valve procedures |
| `prophylaxis_doses.csv` | 568,433 | Scheduled benzathine penicillin doses, with given / given late / missed |
| `adherence_summary.csv` | 52,461 | Per-patient, per-year rollup with AIHW delivery bands |

## GAS trial cohort

| File | Rows | What it is |
|---|---:|---|
| `gas_participants.csv` | 8,133 | Participants and their communities |
| `gas_visits.csv` | 12,567 | Visits: clinic, date, diagnosis, eligibility, whether PoCT was available |
| `gas_tests.csv` | 11,509 | One row per test: type, results, turnaround, protocol deviations |
| `gas_poct_runs.csv` | 6,200 | One row per analyser run: interpretation, Ct, device, operator, lot, software |
| `gas_poct_hl7_messages.txt` | — | The same runs as raw HL7 v2.5 messages |
| `gas_treatment.csv` | 11,509 | Treatment per visit, and days to treatment |
| `gas_outcomes.csv` | 11,509 | Follow-up, repeat testing, adverse events |

## Reference and aggregate

| File | Rows | What it is |
|---|---:|---|
| `regions.csv` | 20 | Health regions, remoteness, population |
| `communities.csv` | 59 | Communities, clinics, and **`poct_start_date`** |
| `population.csv` | 3,840 | Denominators by region, year, age band, Indigenous status |
| `monthly_counts.csv` | 3,840 | Monthly ARF counts and rates by region |
| `age_bands.csv` | 6 | Age band definitions |
| `initiatives.csv` | 6 | Six modelled programmes, with regions and date ranges |
| `data_dictionary.csv` | 167 | Column-level documentation for everything above |

## How to join

```
gas_tests.visit_id        → gas_visits.visit_id
gas_visits.participant_id → gas_participants.participant_id
gas_visits.community_id   → communities.community_id
communities.region_id     → regions.region_id
gas_poct_runs.test_id     → gas_tests.test_id
gas_poct_runs.sample_id   ↔ HL7 PID-3   (S003940 is visit V003940)
gas_poct_runs.message_control_id ↔ HL7 MSH-10
```

Each clinic has exactly one analyser, so `device_serial` or `device_mac` identifies the clinic. Repeated tests share a `sample_id` and are separated by `run_sequence`.

## The three fields that will mislead you

### `communities.poct_start_date` — the most valuable column in the dataset

Blank for **21 of 59** communities, meaning lab testing only. The other 38 start between **2023-07-01 and 2025-01-01**. That staggered rollout is what makes a credible comparison possible, and it is what the Silver level asks for.

**Count the controls carefully.** Of the 21 never-PoCT communities, 16 are not in the trial (`in_gas_trial = No`) and have **no visits at all**. Only **5** contribute data as controls: C003, C011, C012, C013 and C034. Say "5 control communities", never "21", and resample communities rather than visits when putting an interval on the comparison.

### `patients.current_priority` — post-outcome, do not model on it

All 1,987 surgeries belong to priority-1 patients; priorities 2, 3 and 4 are at 0.0%. The field is updated after the events it appears to predict. Use `rhd_diagnoses.severity_at_diagnosis` instead (2.1% / 19.5% / 87.1% surgery rates), which is recorded at diagnosis.

### `prophylaxis_doses.given_date` — 43% blank, and none of it is missing

Blank exactly when `status` is `Missed`, with zero exceptions across 568,433 rows. It encodes "no dose given". Do not impute it; do not drop those rows. The same holds for `gas_treatment.treatment_date` and `days_to_treatment`, where 53.5% blank means "not treated".

Several other high blank rates are also structural rather than lost data: `protocol_deviation_detail` (94.4% blank = no deviation), `result_2_if_repeat` (97.6% = no repeat needed), `ct_value` (59.3% = result not Detected), `abort_reason` (99.0% = not aborted), `death_date` (97.2% = alive).

## Known quirks

- **Positivity is not seasonal; volume is.** Positivity is flat across the year: wet season 42.7%, dry 42.1%, difference +0.5 pp with CI [−1.3, +2.4]. But wet-season months average **1.4×** the tests of dry-season months (about 408 tests in an average February against about 240 in an average August), and ARF onsets in the register peak December to March. So any rule built on testing *volume*, such as "sites going quiet", must compare a month with the same season, or it flags the dry season.
- **The last month is partial.** Visits stop on **2025-12-15**, so December 2025 has 202 visits against 427 and 374 in the two previous Decembers. Leave it out of monthly volume comparisons, or label it.
- **The raw HL7 feed has 39 duplicate messages.** 6,239 messages for 6,200 runs: 39 message IDs (`MSH-10`) arrive twice, byte-identical. De-duplicate on `MSH-10` before counting. `gas_poct_runs.csv` is already de-duplicated and matches the feed field for field. See `analysis/09_hl7_feed_integrity.py`.
- **Analyser times are UTC; clinic dates are local.** Grouped by UTC date, 716 of 6,200 runs (12%) land on a different day from their sample. Use the test's `sample_collection_date`, or convert to local time first.
- **`carditis` does not predict RHD** (47.4% vs 46.2%). Clinically that is wrong — carditis is the mechanism — so the generator did not encode it.
- **Adherence does not predict recurrence**, and what little signal exists points the wrong way. See [FINDINGS.md](FINDINGS.md#the-adherence-result-is-the-one-to-say-out-loud).
- **No runs on expired tubes.** Zero of 6,200, so the expiry columns carry no signal.
- **Analyser failure rate is 5.0%**, against the Roche insert's reported invalid rate (1.2% overall, 1.4% at CLIA-waived sites). Quote the insert figure as the insert's, not as an expected baseline.
