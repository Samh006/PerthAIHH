# Strep A: see it, trust it, act on it

**Hack for Hearts — the SToPPING ARF challenge.** Perth AI, Curtin University, Saturday 12 December 2026.

> One line: **a clinic-facing read of Strep A testing that shows what the point-of-care rollout actually changed, and refuses the claims the data cannot support.**

- **Who it is for:** a remote clinic manager or regional PHU analyst who wants to know whether point-of-care testing is reaching people and shortening time to treatment.
- **What they would do with it:** open it on Monday, see which communities have gone quiet on testing, and see the size of the treatment-delay gain in their own region.
- **Where a person says yes:** every flag is a prompt for a phone call, never an action. A named clinic nurse decides. See [Human sign-off](#human-sign-off).

All data in `data/` is synthetic. No real patients, clinics, devices or staff.

---

## The three numbers

| | Finding | Evidence |
|---|---|---|
| **1** | Point-of-care results come back in **0.70 h**; lab culture takes **84.0 h** | n=11,509 tests, whole population |
| **2** | Where PoCT arrived, same-day treatment went **47.1% → 76.2%** of treated visits. The **5 communities that never got PoCT** (C003, C011, C012, C013, C034) stayed flat at **47.9%** | diff-in-diff against those 5, same calendar months: **−2.24 days**, 95% CI about [−2.6, −1.7], resampling whole communities |
| **3** | **533** people tested positive or unresolved and were never treated or retested | 503 positives (55 referred), 30 abandoned invalid runs (1 retested) |

Finding 2 is the answer to the Silver ask, and it is the strongest effect in the dataset.

## What we trust, what we threw out, what we would not claim

The dataset rewards scepticism. Roughly ten effects are large and survive testing; a much wider surface of plausible detail is chance. We tested the tempting analyses and discarded most of them.

**Discarded after testing** (permutation tests, 400 draws):

| Tempting claim | Test | Result |
|---|---|---|
| "This device is faulty" | 38 devices | p=0.247 |
| "This operator needs retraining" | 75 operators | p=0.490 |
| A clinic quality league table | 38 clinics | p=0.247 |
| "This tube lot is bad" | 10 lots | p=0.145 |
| "Triage by Ct value" | Ct, confirmed vs discordant | 25.9 vs 25.8 |
| "Low adherence predicts recurrence" | 44,461 patient-years, time-ordered | OR 1.021, wrong direction |
| "Clinics had untrustworthy months" | 137 clinic-months | 0 survive correction |
| "Testing dropped every dry season" | quiet-site flags against an all-year baseline | 82 dry vs 41 wet: the rule was reading the season. Fixed by comparing each month with the same season |

**Thrown out of the raw feed:** 39 analyser messages that arrive twice in the HL7 file (byte-identical resends, 14 of them positives). Counting the raw feed without de-duplicating on the message ID double-counts them. This is the one genuine data-integrity fault we found; failure clustering by device, clinic or month all tests as chance.

**The adherence one matters most.** Published data from the NT register, linked to NT hospital admissions, give OR 0.83 per 10 percentage points of adherence and OR 4.00 below the 80% target (case-control analysis, de Dassel et al., *J Am Heart Assoc* 2018). Modelled the same way here, this dataset returns **OR 1.021** and **OR 0.888** — both pointing the wrong way, both "significant" only because n is large. The best-established effect in the field is not encoded in this data, so we did not build a recurrence risk model on it.

Full audit, with every test and sample size: **[docs/FINDINGS.md](docs/FINDINGS.md)**.

## What we would not claim

1. No PoCT **sensitivity or specificity** against culture. Culture is less sensitive than the molecular test it would be judging. We report **96.8% concordance** (1,746 of 1,803 paired samples) and the discordance breakdown instead.
2. No **Ct as bacterial load**. The manufacturer's label states the test is qualitative.
3. No **ranking of clinics, operators, devices or communities** — barred by the house rules, and unsupported by the data anyway.
4. No **recurrence prediction** from adherence.
5. No **imputing** the blank `given_date`. It is a deterministic encoding of a missed dose across all 568,433 rows.
6. No calling register records **"patient adherence"** — register data are documented to underestimate it. We say *register-recorded delivery*.
7. No **before-and-after claim spanning the notification-reporting change**. Those regions show +106% against +23% elsewhere for reasons of recording, not disease.
8. No **wet-season correction to positivity**, because we checked and there is none: +0.5 pp, 95% CI [−1.3, +2.4]. Testing **volume** is seasonal, though (wet months average 1.4× dry), so the quiet-site rule compares each community with its own same-season months.
9. No **claim about the last fortnight**. The data stop on 2025-12-15, so December 2025 is a half month and is left out of volume comparisons.

## Human sign-off

| Output | Who says yes | When |
|---|---|---|
| A community flagged as quiet on testing | Regional coordinator | Before anyone is contacted. The flag means "worth a phone call", not "this community is failing" |
| An untreated positive result | Named clinic nurse | Before any recall. The list reports results already in the record; it predicts nothing and scores nobody |
| Any negative PoCT with persisting symptoms | Clinician | The device label requires follow-up culture here, and during an ARF outbreak |
| Any community-level output leaving the team | Local ACCHO and data governance | Before publication, per Indigenous Data Sovereignty and the CARE principles |

We treat the follow-up list as care coordination, not triage: it surfaces recorded results for a human to act on, and makes no prediction or judgement about any person. See [docs/FINDINGS.md](docs/FINDINGS.md#rules-we-designed-around).

## The site

A map-first read of the data lives in [`web/`](web/README.md) — Next.js, static export, Leaflet on OpenStreetMap tiles bounded to Australia.

```bash
cd web && npm install && npm run dev
```

Five pages: the **map** (eight service measures, graduated circles or a density heatmap), **what it looks like** (presenting features, raw against adjusted), **did testing help** (the staggered rollout with placebo checks), **every field** (all 167 columns themed, each with its verdict), and **signal & noise** (every claim tested, including the failures).

No figure appears without its verdict attached. The site does not diagnose, triage, or rank communities.

## signalscan: the audit, as a tool

Everything above came out of a framework we built rather than a pile of one-off scripts. [`signalscan`](signalscan/README.md) tests the claims people reach for first and gives each one a **verdict** instead of a p-value — because "is this significant?" and "should I build on this?" come apart constantly.

```bash
python -m signalscan data                                     # full sweep, 3.6s
python -m signalscan data --only noise                        # just the discarded claims
python -m signalscan data --markdown docs/AUDIT.md --refusals docs/REFUSALS.md
```

Nine scanners, one per common way noise comes to look like signal: the clinic league table, post-outcome leakage, blanks that encode an event, rates too sparse to rank, subsets that are not like the rest, ordered-exposure gradients, staggered before-and-after against never-adopters (resampling whole communities, not visits), placebo runs to measure the design's own error rate, and reversal under stratification.

It found everything in this README independently, and it caught a bug in our own placebo test: the control pool still contained the treated communities, so the real rollout was moving the "controls" and every placebo came back significant. That is the class of mistake the tool exists to catch.

`signalscan/scanners/` holds no domain knowledge and `signalscan/profiles/strep_a.py` holds no statistics, so pointing it at another dataset means writing another profile.

Generated output: **[docs/AUDIT.md](docs/AUDIT.md)** and **[docs/REFUSALS.md](docs/REFUSALS.md)**.

## Repo map

```
data/                 the synthetic dataset, unchanged, plus its data dictionary
web/                  the Strep A Atlas site: Next.js, Leaflet, static export
  scripts/build_data.py  turns the CSVs into ~135 KB of aggregates
signalscan/           the audit framework: scanners, statistics, CLI
  scanners/           one module per class of mistake (no domain knowledge)
  stats.py            permutation, bootstrap, corrections, trend tests
  profiles/strep_a.py which questions to ask of this dataset (no statistics)
analysis/             nine standalone scripts, stdlib only, no install needed
scripts/verify_findings.py  re-checks every claim in docs/data-findings.md (pandas)
tests/                16 tests: planted signal found, planted noise rejected
docs/FINDINGS.md      signal vs noise audit: what holds, what is chance, the traps
docs/AUDIT.md         the same sweep, generated by signalscan
docs/REFUSALS.md      the discarded claims, phrased as refusals
docs/METHODS.md       how every number was computed, and how to re-run it
docs/DATA.md          tables, joins, and the three traps in the schema
docs/data-findings.md numbered data checks (S/D/L/A), each verified by scripts/verify_findings.py
docs/PRESENTING.md    how the day runs, the rubric, and the two-minute demo plan
docs/hackathon.md     the event brief, rules and hand-in, sourced to the site
docs/site-snapshot/   text of each event page as captured on the day
```

## Reproduce it

The nine `analysis/` scripts need **no dependencies at all** — Python 3.9+, standard library only:

```bash
python3 -I analysis/01_poct_accuracy_turnaround.py data
python3 -I analysis/08_rollout_did_quiet_sites.py data
python3 -I analysis/09_hl7_feed_integrity.py data
```

`scripts/verify_findings.py` re-checks every numbered claim in [docs/data-findings.md](docs/data-findings.md) and prints PASS or FAIL beside each ID (needs pandas):

```bash
python3 scripts/verify_findings.py
```

`signalscan` needs numpy, pandas and scipy:

```bash
uv venv .venv --python 3.9
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -m signalscan data
.venv/bin/python tests/test_signalscan.py        # 16/16
```

Every number in this README comes from those, except the published figures we compare against (OR 0.83 and OR 4.00, de Dassel et al. 2018), which are cited where they appear. See [docs/METHODS.md](docs/METHODS.md) for which script produces which figure.

## Honest limits

- The adherence-to-recurrence effect is absent from this synthetic data, so nothing here speaks to secondary prophylaxis.
- `carditis` does not predict later RHD here (47.4% vs 46.2%), which is clinically wrong and tells you the generator did not encode the mechanism.
- Remoteness and adherence are strongly associated but run **opposite** to the real world. Real inside this dataset, not generalisable outside it, and not a deficit finding about remote communities.
- One of five placebo regions in the diff-in-diff showed a significant effect. It sits inside the notification-change block, so its composition is contaminated. One in five is roughly the false-positive floor.
- The cross-cohort link between the trial and the register is 49 ARF episodes. Narrative only, never a model.
- The rollout comparison rests on **5 control communities**. 21 never got PoCT, but 16 of those are outside the trial and have no visits. The interval resamples whole communities. In simulation, a design with 5 controls still shows a false effect about 15% of the time, against the nominal 5%. The observed effect is far outside that range, but name the 5 when you quote it. It is a pooled before/after against never-adopters, not an event study: not-yet-rolled-out communities are not used as controls.

## Next step

The rollout result is the part worth carrying forward: it is measurable from data a health service already holds, and it answers a question a service actually asks. What real data would need is a governance agreement first, a reliable denominator per community, and a recording system where a missed dose and an unrecorded dose are distinguishable — which in this dataset they are not.

---

Built with the Heart Foundation, The University of Queensland (Poche Centre for Indigenous Health, which hosts the SToPPING ARF trial) and CSIRO. The problem space belongs to researchers, clinicians and Aboriginal Community Controlled Health Organisations.
