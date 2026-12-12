# External sources: what we can compare against, and what we cannot

Our data is synthetic. Community names and coordinates are invented. That rules
out the obvious kind of "overlap" — you cannot join real population, housing or
notification data to a place that does not exist, and a map that puts a real
boundary under an invented point is claiming something false.

What *can* overlap is **evidence**: published values placed beside our measured
ones, compared at the level of the finding rather than the record. No join
required, and it is the comparison that actually tests whether a result is
plausible.

This file is the audited list. Figures that failed verification are recorded as
failures, because a benchmark you cannot source is worse than no benchmark.

---

## 1. The national ARF/RHD picture — AIHW

**AIHW National Rheumatic Heart Disease Data Collection (NRHDDC)** is the
authoritative national collection, but it is **a collation of jurisdictional
clinical registers, not a national dataset**. Every figure must travel with the
jurisdictions it covers.

| Verified figure | Scope | Date |
|---|---|---|
| 6,954 people recorded with RHD on registers | **Qld, WA, SA, NT only** | 31 Dec 2022 |
| 78% (5,424) First Nations; 66% female; median age 37; 29% under 25 | Same 4 jurisdictions | 31 Dec 2022 |
| 10,349 people living with ARF and/or RHD, 82% (8,448) First Nations | **5 jurisdictions** | 31 Dec 2022 |
| 272 of 344 new RHD diagnoses among First Nations people | Qld/WA/SA/NT | 2022 |
| 12,236 people with RHD and/or ARF history | NSW/Qld/WA/SA/NT + Vic notifications | 31 Dec 2025 |
| 7,876 living with RHD, 74 per 100,000 | **Qld/WA/SA/NT only** | 31 Dec 2025 |

Source: AIHW Cat. no. CVD 100; AIHW *ARF and RHD* report, summary and notes pages.

**Traps.**
- The 6,954 figure is four jurisdictions; the 10,349 is five. Do not mix them.
- The jurisdiction set **changes between editions** (Victorian notifications were
  added later), so year-over-year comparison of any "all jurisdictions" total is
  invalid.
- NSW is reported separately and is **not comparable** — RHD is notifiable there
  only under age 35, which is why its median age is 24 against 37 elsewhere.
- ACT and Tasmania collect no ARF/RHD diagnosis data at all.
- AIHW warns numbers "may not match those in previous reports" — figures are
  retrospectively revised.

> **Refuted — do not use.** ARF incidence per 100,000 by Indigenous status, and
> the NT "1,109 per 100,000" figure, did **not** survive verification (0–3 and
> 1–2 votes). Any per-100,000 rate must be re-sourced from the current edition
> before it goes anywhere near a slide.

### There is no national register time series

Registers commenced at different times — NT 1997, Qld and WA 2009, SA 2012,
NSW 2016, Victoria notifiable from 31 July 2023 — with different inclusion
rules (NSW under 35; SA under 50 unless high-risk; Qld RHD notifiable only from
1 Sep 2018; Victoria counts new *and* existing cases). AIHW itself refuses to
publish a national series: its trend chapter is scoped to Qld/WA/SA/NT and
starts at 2016, not 1997.

**Consequence for us:** our 2023–2025 window cannot be set against a national
trend line, because no valid one exists.

---

## 2. Registers under-count, and by a known amount

This is the most useful external finding for our purposes, because it tells us
what a register-shaped dataset systematically misses.

- **ERASE linkage** (NT/SA/Qld/WA, ages 3–59, Jul 2001 – Jun 2017): registers
  were missing **26% of Indigenous hospitalised ARF/RHD cases** overall (17–40%
  by jurisdiction) and 10% of non-Indigenous cases.
- Capture is far worse for RHD than ARF: **36% of hospitalised RHD cases** were
  notified to registers, against **70% of ARF cases**. A register-only RHD:ARF
  ratio is therefore structurally distorted.
- **62%** of people with an ARF/RHD diagnosis in the expanded ERASE cohort
  (n=9,012) were not on any jurisdictional register.
- Capture-recapture (Thandrayen et al., *Aust Health Review* 2024, Qld/SA/WA,
  2011–2016): of an estimated 3,480 cases, **894 (25.7%) appeared in neither
  register nor hospital data**.

**Scoping that must travel with these numbers.** The gap is concentrated in the
*non*-Indigenous population, which is not who this dashboard is about. The
defensible Indigenous-specific figures are roughly **25% missing for hospitalised
ARF and ~55% for hospitalised RHD** (NT 43%, SA 21%, Qld 51%, WA 46% capture).
Applying the headline 62% or 36% to Indigenous remote data would be a misuse.

Registers also hold ~1,675 cases absent from hospital data (primary-care
notified), so **neither source is a subset of the other**.

Sources: Agenson et al., *Int J Environ Res Public Health* 2020;17(15):5505;
Katzenellenbogen et al., *Clin Epidemiol* 2019;11:997–1010.

**ERASE is a citable benchmark only — it is not publicly downloadable and can
never be a join target.**

### Screening prevalence is not register prevalence

Roberts K, Maguire G, Brown A, et al. *Circulation* 2014;129(19):1953–61
(PMID 24622384): 3,946 high-risk Indigenous children aged 5–15 in remote
northern Australia, 34 met WHF definite criteria (8.6 per 1,000), of which
**18 (52.9%) had no previous RHD diagnosis recorded**.

Cite Roberts 2014 as primary, not ERASE. Limits that must travel with it:
children 5–15, remote high-risk northern communities, fieldwork pre-2014, and
the **2012 WHF criteria** — the 2023 WHF guideline replaced definite/borderline
with stages A–D, so the figure is criteria-version-specific.

---

## 3. Point-of-care testing

**The only verified real-world remote-Australian benchmark is a school
surveillance study, and it must not be reused as a clinic rollout benchmark.**

Pickering et al., *CMI Communications* (ESCMID), ~2 June 2026. Kimberley WA, two
schools, Apr 2021 – Sep 2022, part of the Missing Piece Surveillance Study. 183
point-of-care tests, matched culture for 181 (98.9%):

| | Value |
|---|---|
| Sensitivity | 85.0% |
| Specificity | 81.0% |
| PPV | 35.4% |
| NPV | 97.7% |

**The low PPV is not evidence that PoCT over-calls.** The reference swabs
travelled several days at 4–8 °C (culture turnaround up to ~7 days), degrading
viability, in an asymptomatic/low-symptom school population. The study's own
conclusion is that PoCT **increased** detection. The trap is an imperfect,
delayed culture reference standard at low prevalence — not an unreliable test.

Pooled clinical literature for contrast: Dubois et al., *Clin Microbiol Infect*
2021 meta-analysis, sensitivity 97.5% / specificity 95.1%; Lean et al.,
*Pediatrics* 2014, pooled 0.86 / 0.96.

**How this bears on our 96.8% PoCT/culture concordance:** it is the reason that
figure is reassuring rather than suspicious. Where the reference standard is
degraded, apparent PoCT "errors" are partly reference-standard errors.

> No verified Australian evaluation of a **staggered or stepped-wedge PoCT
> rollout in remote primary care** was found. Our rollout analysis has no
> published counterpart to be checked against — which is a reason to be careful
> with it, and arguably a reason it is worth doing.

---

## 4. Secondary prophylaxis — a negative result

**Every candidate national adherence statistic failed adversarial verification.**

- "35% of 5,585 First Nations people received ≥80% of doses, 11% received none" — refuted (1–2).
- "28% of 4,957 eligible in Qld/WA/SA/NT in 2022, down from 39% in 2019" — refuted (0–3).

**Do not quote a national adherence percentage.** It must be re-extracted from
the current AIHW secondary-prophylaxis chapter first.

What *did* survive (3–0) is the set of measurement limits, and these are the
genuinely useful part:

- AIHW: "It is likely that ARF diagnoses are under-reported to RHD registers in
  all jurisdictions."
- NSW 2022 prophylaxis data covered only the **44% (37 people)** of First Nations
  patients who consented; by the current edition consent is 72% with 25%
  (12 people) receiving ≥80% of doses — **tiny denominators**.
- "Due to the COVID-19 pandemic, New South Wales … could not consistently follow
  up with all providers of secondary prophylaxis in 2021 and 2022, so adherence
  in those years may be under-reported."
- NT evidence (*PLoS ONE* 2017) shows the register **underestimates** adherence
  while leaving the ≥80% KPI broadly intact.

**This is the strongest external support for a claim we already make:** register
records are a *delivery record*, not patient adherence. We say
"register-recorded delivery" for exactly this reason.

The separate, earlier-verified de Dassel et al., *J Am Heart Assoc*
2018;7(24):e010223 finding — **OR 0.83** per 10 percentage points of adherence
and **OR 4.00** below 80% — remains the sharpest comparator we hold, because
this dataset returns **OR 1.021** and **OR 0.888**, both pointing the wrong way.

---

## 5. Geography — unanswered, and one negative

**Negative (3–0):** AIHW register geography is "region of management", and "the
regional health boundaries are defined by each jurisdiction… for some
jurisdictions the regions align with other standard geographic classifications
such as remoteness categories but for other jurisdictions the regions are
state-specific areas." It is **not a consistent national geography layer** and
cannot be used as a map context layer. Granularity also differs between chapters
of the same report — the ARF chapter allocates by place of *diagnosis*, the
management chapter by region of *management*.

**Unanswered:** the question of whether ARIA+/ASGS remoteness, Indigenous
Regions/IAREs or PHN boundaries could legitimately provide map context for
synthetic points, and under what licence, **produced no surviving verified
claims**. That sub-question is open, not settled. Until it is settled, the map
stays as it is: an OpenStreetMap basemap with invented points and an explicit
notice that nothing maps to a real place.

---

## 6. Indigenous Data Sovereignty — not sourceable by research

Two separate research passes have now returned **no verified citations** on
Indigenous Data Sovereignty requirements for combining community-level health
data with external datasets.

That is not evidence the requirements are weak. It means this is **not a
literature question** and must not be answered by us from a web search. The
governance commitments — CARE Principles, Maiam nayri Wingara, the AIATSIS Code
of Ethics, NHMRC guidelines — are cited directly as the design commitments they
are, and the question of what governance a real deployment would need is one to
put to a mentor or the Heart Foundation crew, not to a search engine.

Practically, for this project: no external linkage, no real community data, and
no ranking of communities. The constraint is already in the build.

---

## Where this lives in the site

These comparisons are rendered on the **Signal & noise** page as "Measured here,
published elsewhere", with the refused comparisons beneath them. The data is
emitted by `web/scripts/build_data.py` into `web/public/data/benchmarks.json`;
our side of each comparison is computed from the dataset rather than typed in,
so it cannot drift.

## What this means for the site

The overlap worth shipping is a **"measured here / published elsewhere" column**
on the Signal & noise page. Candidates that survived verification:

| Our finding | External comparator | Verdict |
|---|---|---|
| Adherence → recurrence OR 1.021, and 0.888 below 80% | de Dassel 2018: **OR 0.83** and **OR 4.00** | Opposite direction — do not model |
| 96.8% PoCT/culture concordance | Pickering 2026 (85.0/81.0, degraded reference); Dubois 2021 (97.5/95.1) | Plausible; reference standard matters |
| Register-recorded delivery, 53.5% blank | AIHW: under-reported in all jurisdictions; NSW consent-filtered | Supports our refusal to call it adherence |
| Cross-cohort link, 49 ARF episodes (0.6%) | Registers miss ~25% of Indigenous hospitalised ARF | Under-linkage is expected, not a data fault |

And a companion list of what we deliberately **do not** compare against: no
national trend line (none exists), no per-100,000 rate (refuted), no national
adherence percentage (refuted), no geography overlay (inconsistent, and the
licensing question is unresolved).
