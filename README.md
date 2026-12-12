# Strep A: see it, trust it, act on it

**Hack for Hearts — the SToPPING ARF challenge.** Perth AI, Curtin University, Saturday 12 December 2026.

**Live demo: https://samh006.github.io/PerthAIHH/** (start at [Close the loop](https://samh006.github.io/PerthAIHH/loop/)). It's a static export of `web/`, built with `PAGES_BASE_PATH=/PerthAIHH` and served from the `gh-pages` branch.

> One line: **close the loop on every positive Strep A result. In this data, what goes with rheumatic fever isn't how fast people are treated; it's whether they're treated at all. The on-site analyser halves the number we lose.**

- **Who it is for:** a remote clinic nurse and clinic manager. Also a regional health service analyst, who wants to know whether point-of-care testing is reaching people and getting them treated.
- **What they would do with it:** open it on Monday and work through the positive results with no treatment recorded. They'd see which communities have gone quiet on testing against their own same-season history, and how many positives their pathway loses.
- **Where a person says yes:** every flag is a prompt for a phone call, never an action. A named clinic nurse decides. See [Human sign-off](#human-sign-off).

### Everyone says the analyser saves two days. That isn't what matters.
- **Speed doesn't move it.** Among people already on the register, rheumatic fever followed a positive result within six weeks after 18.4% of same-day treatments and 19.0% of treatments one to seven days later.
- **Not being treated does.** It followed **40% of untreated positives (10 of 25) against 18.7% of treated ones (38 of 203)**, Fisher p=0.02. These are small numbers, and we say so.
- **The analyser closes that gap.** Positives left untreated fall from **13.4% on the lab pathway to 7.4% with an analyser on site**, and stay at 13.2% in communities that never got one.
- **The people lost are people the service lost touch with.** Follow-up was completed for 7% of them, against 42% of treated positives.

So the tool we built closes the loop. **[`/loop`](web/app/loop/page.tsx)** on the site shows the cascade, the evidence and the nurse's list; **[`/forecast`](web/app/forecast/page.tsx)** carries what can and cannot be predicted, including the two tempting claims that fail. The live version would run on the analyser's own HL7 feed; see [Where we'd take it](#where-wed-take-it). Reproduce it with `python3 -I analysis/10_care_cascade.py data`. Checks C1–C5 in `scripts/verify_findings.py` re-derive every number. Nothing leaves that list unsigned: there is no copy or export until a named person checks it, the copy carries their name and the time, and changing the clinic or the rows voids the check.

All data in `data/` is synthetic. No real patients, clinics, devices or staff.

---

## The three numbers

| | Finding | Evidence |
|---|---|---|
| **1** | Point-of-care results come back in **0.70 h**; lab culture takes **84.0 h** | n=11,509 tests, whole population |
| **2** | Where PoCT arrived, same-day treatment went **47.1% → 76.2%** of treated visits. The **5 communities that never got PoCT** (C003, C011, C012, C013, C034) stayed flat at **47.9%** | diff-in-diff against those 5, same calendar months: **−2.24 days**, 95% CI about [−2.6, −1.7], resampling whole communities |
| **3** | **533** people tested positive or unresolved and were never treated or retested | 503 positives (55 referred), 30 abandoned invalid runs (1 retested) |
| **4** | Untreated positives: **13.4% (lab) → 7.4% (analyser)**; ARF after an untreated positive **40% vs 18.7%** treated; same-day vs later **18.4% vs 19.0%** | `analysis/10_care_cascade.py`; register patients only, small numbers |

Finding 2 is the answer to the Silver ask. Finding 4 is where we take it: the analyser matters because of the people it stops us losing, not the hours it saves.

**Claims an AI assistant will hand you (some came from a mentor), and what the data says** (`analysis/10` and `analysis/11`):
- *"Rain makes infection shoot up; build a weather model."* Rain changes how many people come in, not how many have Strep A: positivity is flat across seasons. Calendar month already explains 90% of testing volume, nearly identically every year. And the communities are invented, so real weather can't be joined to them.
- *"Identify the hotspots."* Community positivity runs from 34% to 52%, but that spread is 0.88× what chance produces. Remote and very remote are identical. There are no hotspots, only places that test more, and ranking communities is barred anyway.
- *"Predict the future."* **Workload yes, infection no.** A same-season forecast predicts each clinic's tests next month better than a flat average (error 2.3 vs 2.7). Positives barely beat a flat line. So the site forecasts tests and analyser cartridges for the coming season, not outbreaks.
- *"Fix overcrowding, water, showers."* These drive Strep A in real life, but this data has no measure of them. The modelled housing upgrade points the right way (19% fewer cases) but isn't distinguishable from chance. Infection doesn't recur in the same people beyond chance (43.3% vs 43.0%).
- *"Strep A positives predict rheumatic fever."* Raw r=+0.44, but it's testing volume. It falls to zero once volume is removed, and the raw link runs as strongly backwards in time as forwards.
- *"Build an outbreak alarm."* Community-month positivity varies exactly as chance predicts (dispersion ratio 0.99). There are no outbreaks to find, so every alert would be false.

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

**Thrown out of the raw feed:** 39 analyser messages that arrive twice in the HL7 file (byte-identical resends, 14 of them positives). Counting the raw feed without de-duplicating on the message ID double-counts them. A teammate counting the raw file separately got the same figures: 6,239 headers, 6,200 distinct message IDs. This is the one genuine data-integrity fault we found; failure clustering by device, clinic or month all tests as chance.

**The adherence one matters most.** Published data from the NT register, linked to NT hospital admissions, give OR 0.83 per 10 percentage points of adherence and OR 4.00 below the 80% target (case-control analysis, de Dassel et al., *J Am Heart Assoc* 2018). Modelled the same way here, this dataset returns **OR 1.021** and **OR 0.888** — both pointing the wrong way, both "significant" only because n is large. The best-established effect in the field is not encoded in this data, so we did not build a recurrence risk model on it.

Full audit, with every test and sample size: **[docs/FINDINGS.md](docs/FINDINGS.md)**.

## What we would not claim

1. No claim that **faster treatment prevents rheumatic fever** (same-day vs later: 18.4% vs 19.0%), or that **the analyser cuts rheumatic fever directly** (23.7% vs 18.2%, p=0.33). The link we see runs through being treated at all, and rests on 10 events.
1. No **rain model, hotspot map or outbreak forecast**. Season moves volume, not infection. Community differences are chance. Positives aren't forecastable.
1. No claim that **housing or prevention programmes worked**. Housing points the right way (0.81, 95% range 0.62–1.05), but none of the four survives correcting for four comparisons.
1. No PoCT **sensitivity or specificity** against culture. Culture is less sensitive than the molecular test it would be judging. We report **96.8% concordance** (1,746 of 1,803 paired samples) and the discordance breakdown instead.
2. No **Ct as bacterial load**. The manufacturer's label states the test is qualitative.
3. No **ranking of clinics, operators, devices or communities** — barred by the house rules, and unsupported by the data anyway.
4. No **recurrence prediction** from adherence.
5. No **imputing** the blank `given_date`. It is a deterministic encoding of a missed dose across all 568,433 rows.
6. No calling register records **"patient adherence"** — register data are documented to underestimate it. We say *register-recorded delivery*.
7. No **before-and-after claim spanning the notification-reporting change**. Those regions show +106% against +23% elsewhere for reasons of recording, not disease.
8. No **wet-season correction to positivity**, because we checked and there is none: +0.5 pp, 95% CI [−1.3, +2.4]. Testing **volume** is seasonal, though (wet months average 1.4× dry), so the quiet-site rule compares each community with its own same-season months.
9. No **claim about the last fortnight**. The data stop on 2025-12-15, so December 2025 is a half month and is left out of volume comparisons.

## What we heard from the specialist, and what we changed

We met a domain specialist at about 12:50 on the day. They pointed us to four things, and each one changed the work:

| What we heard | What the data said | What we changed |
|---|---|---|
| Infection shoots up when the rain comes; look at weather and temperature, and a predictive model | The wet season brings 1.4× the tests, nearly the same every year, but positivity doesn't move. Calendar month explains 90% of volume. | The site shows season as a driver of **workload**, and plans for it. We built no rain model, and say why. |
| Identify hotspots from the data you have | Community differences are 0.88× chance; remote and very remote are identical. | A "Find the hotspots" card on the Forecasting tab, under *Tempting, and false*. No hotspot map, which also keeps us clear of ranking communities. |
| Maybe predict the future | Each clinic's tests next month can be forecast from its own same-season months; positives can't. | The nurse's list now shows expected tests and analyser cartridges for next month. |
| Overcrowding, sub-standard housing, safe water, showers and utilities drive Group A Strep | The data has no household measures. The modelled housing upgrade points the right way but isn't provable. Infection doesn't recur in the same people beyond chance. | A "Conditions at home" section, and a design step: with real, community-governed data, a repeat positive in a household brings in environmental health. A fix, not a prediction. |

The biggest effect on the project: the specialist's emphasis on conditions at home moved us from asking *what can we predict about people* to *what can the service fix*.

**Still open, and for the community rather than for us:**
- For people already on the register, should an untreated positive also go to the register coordinator who manages their care?
- Who in a community should decide when environmental health is brought in?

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

Eight pages: the **map** (eight service measures, graduated circles or a density heatmap), **what it looks like** (presenting features, raw against adjusted), **did testing help** (the rollout against 5 never-PoCT communities, with placebo checks), **close the loop** (the care cascade, what goes with rheumatic fever afterwards, and the nurse's list, behind a sign-off), **forecasting** (what can and cannot be predicted: the backtest, the next six months of workload, and two tempting claims that fail), **every field** (all 167 columns themed, each with its verdict), and **signal & noise** (every claim tested, including the failures).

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
analysis/             eleven standalone scripts, stdlib only, no install needed
scripts/verify_findings.py  re-checks every claim in docs/data-findings.md (pandas)
tests/                17 tests: CLI argument checks and signal/noise calibration
docs/FINDINGS.md      signal vs noise audit: what holds, what is chance, the traps
docs/AUDIT.md         the same sweep, generated by signalscan
docs/REFUSALS.md      the discarded claims, phrased as refusals
docs/METHODS.md       how every number was computed, and how to re-run it
docs/DATA.md          tables, joins, and the three traps in the schema
docs/EXTERNAL-BENCHMARKS.md  published figures we compare against, and the ones that failed verification
docs/data-findings.md numbered data checks (S/D/L/A), each verified by scripts/verify_findings.py
docs/PRESENTING.md    how the day runs, the rubric, and the two-minute demo plan
docs/hackathon.md     the event brief, rules and hand-in, sourced to the site
docs/site-snapshot/   text of each event page as captured on the day
```

## Reproduce it

The `analysis/` scripts need **no dependencies at all** — Python 3.9+, standard library only, so they run on a bare macOS or Linux box:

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
uv venv .venv --python 3.12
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

## Where we'd take it

**Close the loop live, on the analyser's own feed.** The point-of-care result exists the moment the swab is run, and the analyser already sends it as an HL7 message. So the loop can start then, with no new data entry for anyone:

1. **The result arrives** on the feed. We parse it today (`analysis/09`), and de-duplicate it: the feed sends 39 messages twice.
2. **A positive with no treatment recorded after a set number of days** lands on the clinic nurse's list.
3. **A person says yes.** The nurse decides what happens. The community's Aboriginal Community Controlled Health Organisation decides what leaves the community, and in what form.
4. **Measure the loop, not the community.** The share of positives treated, compared only with that clinic's own past, is the number a health service can change.
5. **Plan the season.** Each clinic's expected tests next month, and the analyser cartridges that implies, come from its own same-season history (about 30% error, near the floor chance sets). A clinic that runs out of cartridges is back on the lab pathway, where nearly twice as many positives go untreated.
6. **Answer a repeat infection with a fix, not a prediction.** With real household data governed by the community, a second positive in the same household would trigger environmental health: working showers and taps, laundry, less crowding. This is the mentor's point about conditions at home, done as a service response. This dataset can't show it (no household measures, no recurrence beyond chance), so it's where real data comes in.

**What real data would need:**
- A governance agreement first.
- A reliable denominator per community.
- Treatment recorded in the same system as the result, so "untreated" means untreated and not "recorded elsewhere".
- Enough register-linked outcomes to confirm the 40% vs 18.7% finding, which rests on 10 events here.

**Who to partner with:** a remote clinic network already running point-of-care Strep A testing, alongside the regional RHD register team, and governed by the local ACCHO.

The rollout result is still worth carrying forward on its own: it is measurable from data a health service already holds, and it answers a question a service actually asks.

---

Built with the Heart Foundation, The University of Queensland (Poche Centre for Indigenous Health, which hosts the SToPPING ARF trial) and CSIRO. The problem space belongs to researchers, clinicians and Aboriginal Community Controlled Health Organisations.
