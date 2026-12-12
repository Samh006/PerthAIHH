# PerthAIHH

Working repo for the Perth AI hackathon: the provided dataset plus whatever we build on top of it.

> **All data in `data/` is synthetic.** No real patients, clinics, devices, staff or trial results.
> Rates, regions and programs are invented and must not be read as real-world figures.

## Domain

Acute rheumatic fever (ARF) and rheumatic heart disease (RHD) care, plus a Group A
Streptococcus (GAS) point-of-care testing (PoCT) study: a patient register with ARF
episodes, RHD diagnoses, echocardiograms, surgery and secondary-prophylaxis dosing,
alongside a separate cohort of GAS testing visits with lab and PoCT results.

## Layout

```
data/   synthetic CSVs + raw HL7 message file
```

### Register cohort (`patient_id`)

| File | Rows | What it is |
|---|---:|---|
| `patients.csv` | 10,394 | Patient register: demographics, region, community, priority |
| `arf_episodes.csv` | 7,702 | ARF episodes: onset, certainty, carditis, recurrence |
| `rhd_diagnoses.csv` | 7,441 | RHD diagnoses: date, severity, priority |
| `echocardiograms.csv` | 58,148 | Echo results over time |
| `surgery.csv` | 1,987 | Valve procedures |
| `prophylaxis_doses.csv` | 568,433 | Scheduled vs given secondary-prophylaxis doses |
| `adherence_summary.csv` | 52,461 | Per-patient, per-year adherence rollup |

### GAS PoCT cohort (`participant_id` / `visit_id`)

| File | Rows | What it is |
|---|---:|---|
| `gas_participants.csv` | 8,133 | Study participants |
| `gas_visits.csv` | 12,567 | Visits: clinic, date, recruitment source |
| `gas_tests.csv` | 11,509 | Tests per visit (lab culture or PoCT) |
| `gas_poct_runs.csv` | 6,200 | One row per PoCT analyser run, parsed |
| `gas_poct_hl7_messages.txt` | — | The same runs as raw HL7 v2.5 messages |
| `gas_treatment.csv` | 11,509 | Treatment given per visit |
| `gas_outcomes.csv` | 11,509 | Follow-up and adverse events |

### Reference / aggregate

| File | Rows | What it is |
|---|---:|---|
| `regions.csv` | 20 | Health regions, remoteness, population |
| `communities.csv` | 59 | Communities and their clinics |
| `population.csv` | 3,840 | Population by region, year, age band, Indigenous status |
| `monthly_counts.csv` | 3,840 | Monthly ARF counts and rates by region |
| `age_bands.csv` | 6 | Age band definitions |
| `initiatives.csv` | 6 | Invented health initiatives and their date ranges |
| `data_dictionary.csv` | 167 | Column-level descriptions, allowed values, blank rates |

## Joining the data

- The two cohorts are separate populations — there is no key linking `patient_id` to `participant_id`.
- `region_id` → `regions.csv`; `community_id` → `communities.csv` (each community has one clinic).
- `gas_poct_runs.sample_id` ↔ HL7 `PID-3`, `message_control_id` ↔ HL7 `MSH-10`.
  `S003940` is visit `V003940`. Repeated tests share a `sample_id`, split by `run_sequence`.
- See [`data/README_POCT_HL7.md`](data/README_POCT_HL7.md) for the HL7 message format,
  and `data/data_dictionary.csv` for every column.

## Getting started

```bash
git clone https://github.com/Samh006/PerthAIHH.git
cd PerthAIHH
python -c "import pandas as pd; print(pd.read_csv('data/patients.csv').head())"
```
