"""Precompute every JSON the site reads.

The browser gets aggregates, never the 568k-row dose table. Each figure that
could be mistaken for a finding carries the verdict signalscan gave it, so the
site cannot quietly overclaim.

    .venv/bin/python web/scripts/build_data.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from signalscan import Dataset                                  # noqa: E402
from signalscan.core import Verdict                             # noqa: E402
from signalscan.profiles import audit                            # noqa: E402
from signalscan.stats import (benjamini_hochberg, grouped_rate_test,  # noqa: E402
                              two_proportion)

OUT = ROOT / "web" / "public" / "data"
SYMPTOMS = ["Sore throat", "Fever", "Swelling", "Lethargy"]
# Northern Australian wet season. Testing volume is seasonal even though
# positivity is not, so any volume comparison has to be season-matched.
WET = {"11", "12", "01", "02", "03", "04"}


def j(obj, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.json"
    path.write_text(json.dumps(obj, separators=(",", ":"), default=_enc), encoding="utf-8")
    print(f"  {name}.json  {path.stat().st_size / 1024:6.1f} KB")


def _enc(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else round(float(o), 4)
    if isinstance(o, (pd.Timestamp,)):
        return o.strftime("%Y-%m-%d")
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if o is pd.NaT or (isinstance(o, float) and np.isnan(o)):
        return None
    raise TypeError(f"{type(o)} not serialisable")


def r(x, nd=1):
    """Round, turning NaN into None so JSON stays valid."""
    if x is None:
        return None
    x = float(x)
    return None if np.isnan(x) else round(x, nd)


# ---------------------------------------------------------------------------

def main() -> int:
    ds = Dataset(ROOT / "data")
    vt = ds.visit_tests
    runs = ds.runs
    comm = ds["communities"]
    print(f"loaded {len(ds.names)} tables")

    # -- headline -----------------------------------------------------------
    poct = vt[vt["test_type"] == "PoCT"]
    lab = vt[vt["test_type"] == "Laboratory culture"]
    treated = vt.dropna(subset=["days_to_treatment"])
    paired = poct[poct["lab_culture_result"].notna()]
    agree = int((paired["positive"] == paired["lab_culture_result"].eq("Strep A detected"))[
        paired["resolved"]].sum())
    n_paired = int(paired["resolved"].sum())
    untreated = vt[vt["positive"] & vt["treated_for_gas_skin_infection"].ne("Yes")]
    unresolved = vt[~vt["resolved"]]

    summary = {
        "generated": pd.Timestamp.now("UTC").strftime("%Y-%m-%d"),
        "tests": int(len(vt)),
        "visits": int(ds["gas_visits"].shape[0]),
        "participants": int(ds["gas_participants"].shape[0]),
        "communities": int(len(comm)),
        "communities_with_poct": int(comm["poct_start_date"].notna().sum()),
        "date_from": vt["visit_date"].min(),
        "date_to": vt["visit_date"].max(),
        "poct_turnaround_h": r(poct["result_turnaround_hours"].median(), 2),
        "lab_turnaround_h": r(lab["result_turnaround_hours"].median(), 2),
        "turnaround_ratio": r(lab["result_turnaround_hours"].median()
                              / poct["result_turnaround_hours"].median(), 0),
        "positivity": r(vt["positive"].mean() * 100),
        "poct_same_day": r(treated[treated.test_type == "PoCT"]["same_day"].mean() * 100),
        "lab_same_day": r(treated[treated.test_type == "Laboratory culture"]["same_day"].mean() * 100),
        "concordance": r(agree / n_paired * 100),
        "paired_n": n_paired,
        "discordant_n": n_paired - agree,
        "untreated_positives": int(len(untreated)),
        "untreated_referred": int(untreated["referred_for_follow_up"].eq("Yes").sum()),
        "unresolved_tests": int(len(unresolved)),
        "run_failure_pct": r(runs["failed"].mean() * 100, 1),
        "eligible_without_poct_pct": r(
            vt[vt["eligible_for_poct_trial"] == "Yes"]["poct_available"].ne("Yes").mean() * 100),
        "register_patients": int(ds["patients"].shape[0]),
        "arf_episodes": int(ds["arf_episodes"].shape[0]),
        "doses": int(ds["prophylaxis_doses"].shape[0]),
        "partial_month": str(vt["visit_date"].dt.to_period("M").max()),
    }
    j(summary, "summary")

    # -- communities: the map layer ----------------------------------------
    g = vt.groupby("community_id", observed=True)
    per = pd.DataFrame({
        "tests": g.size(),
        "positives": g["positive"].sum(),
        "poct_tests": g.apply(lambda d: int((d.test_type == "PoCT").sum()), include_groups=False),
        "median_turnaround": g["result_turnaround_hours"].median(),
        # of TREATED visits, as the map labels it and as the README's 47% -> 76%
        # is measured. Over all tests it counts every negative as "not same day".
        "same_day_pct": vt[vt["days_to_treatment"].notna()]
                          .groupby("community_id", observed=True)["same_day"].mean() * 100,
        "median_days_to_tx": g["days_to_treatment"].median(),
        "untreated_positives": g.apply(
            lambda d: int((d.positive & d.treated_for_gas_skin_infection.ne("Yes")).sum()),
            include_groups=False),
        "poct_available_pct": g.apply(
            lambda d: float(d.poct_available.eq("Yes").mean() * 100), include_groups=False),
    })

    # Testing activity against each community's own history -> "gone quiet".
    # Volume is seasonal (wet months average about 1.4x dry), so a single
    # all-year median flags dry months for being dry. Each month is compared
    # against that community's own months IN THE SAME SEASON. The final
    # partial month is excluded because it is half a month of data.
    vt2 = vt.copy()
    vt2["ym"] = vt2["visit_date"].dt.to_period("M").astype(str)
    partial = vt2["ym"].max()
    active = (vt2.groupby(["community_id", "ym"], observed=True)
              .size().rename("n").reset_index())
    # A month with no tests at all is the quietest month there is, but a
    # groupby only returns months that have rows. Fill every month between a
    # community's first and last active month with zeros, or the rule can
    # never see a silent month (C005 had none for four months running).
    all_months = sorted(m for m in vt2["ym"].unique() if m != partial)
    span_rows = []
    for cid, chunk in active.groupby("community_id", observed=True):
        lo, hi = chunk["ym"].min(), chunk["ym"].max()
        counts = dict(zip(chunk["ym"], chunk["n"]))
        span_rows += [(cid, m, int(counts.get(m, 0))) for m in all_months if lo <= m <= hi]
    cm = pd.DataFrame(span_rows, columns=["community_id", "ym", "n"])
    cm["season"] = np.where(cm["ym"].str[5:7].isin(WET), "wet", "dry")
    n_active = active.groupby("community_id", observed=True)["ym"].nunique()
    quiet: dict[str, int] = {}
    for cid, chunk in cm.groupby("community_id", observed=True):
        if n_active.get(cid, 0) < 6:
            continue
        hits = 0
        for _, sc in chunk.groupby("season", observed=True):
            if len(sc) < 3:
                continue
            med = sc["n"].median()
            if med < 3:
                continue
            hits += int((sc["n"] <= med * 0.4).sum())
        quiet[cid] = hits
    per["quiet_months"] = pd.Series(quiet)
    per["quiet_months"] = per["quiet_months"].fillna(0).astype(int)

    cjoin = comm.merge(per, left_on="community_id", right_index=True, how="left")
    for col in ["tests", "positives", "poct_tests", "untreated_positives",
                "quiet_months"]:
        cjoin[col] = cjoin[col].fillna(0)
    cjoin["positivity"] = np.where(cjoin["tests"] > 0,
                                   cjoin["positives"] / cjoin["tests"] * 100, np.nan)
    cjoin["tests_per_1k"] = cjoin["tests"] / cjoin["population"] * 1000
    communities = [{
        "id": row.community_id, "name": row.community_name, "clinic": row.clinic_name,
        "region": row.region_id, "remoteness": row.remoteness,
        "lat": r(row.lat, 4), "lon": r(row.lon, 4),
        "population": int(row.population),
        "inTrial": row.in_gas_trial == "Yes",
        "poctStart": row.poct_start_date if pd.notna(row.poct_start_date) else None,
        "tests": int(row.tests) if pd.notna(row.tests) else 0,
        "positives": int(row.positives) if pd.notna(row.positives) else 0,
        "positivity": r(row.positivity),
        "poctTests": int(row.poct_tests) if pd.notna(row.poct_tests) else 0,
        "medianTurnaround": r(row.median_turnaround, 2),
        "sameDayPct": r(row.same_day_pct),
        "medianDaysToTx": r(row.median_days_to_tx, 1),
        "untreatedPositives": int(row.untreated_positives) if pd.notna(row.untreated_positives) else 0,
        "poctAvailablePct": r(row.poct_available_pct),
        "quietMonths": int(row.quiet_months),
        "testsPer1k": r(row.tests_per_1k, 1),
    } for row in cjoin.itertuples()]
    j(communities, "communities")

    # -- regions -----------------------------------------------------------
    reg = ds["regions"]
    mc = ds["monthly_counts"]
    ragg = mc.groupby("region_id", observed=True).agg(
        arf_cases=("arf_cases", "sum"),
        arf_recurrent=("arf_recurrent", "sum"),
        arf_indigenous=("arf_cases_indigenous", "sum"),
        mean_rate=("rate_per_100k_indigenous", "mean"))
    cper = cjoin.groupby("region_id", observed=True).agg(
        tests=("tests", "sum"), positives=("positives", "sum"),
        communities=("community_id", "count"),
        with_poct=("poct_start_date", "count"))
    rj = reg.merge(ragg, left_on="region_id", right_index=True, how="left") \
            .merge(cper, left_on="region_id", right_index=True, how="left")
    regions = [{
        "id": x.region_id, "jurisdiction": x.jurisdiction, "name": x.health_region,
        "remoteness": x.remoteness, "lat": r(x.lat, 4), "lon": r(x.lon, 4),
        "popIndigenous": int(x.pop_indigenous), "popTotal": int(x.pop_total),
        "arfCases": int(x.arf_cases) if pd.notna(x.arf_cases) else 0,
        "arfRecurrent": int(x.arf_recurrent) if pd.notna(x.arf_recurrent) else 0,
        "meanRate": r(x.mean_rate, 2),
        "tests": int(x.tests) if pd.notna(x.tests) else 0,
        "positives": int(x.positives) if pd.notna(x.positives) else 0,
        "positivity": r((x.positives / x.tests * 100) if pd.notna(x.tests) and x.tests else np.nan),
        "communities": int(x.communities) if pd.notna(x.communities) else 0,
    } for x in rj.itertuples()]
    j(regions, "regions")

    # -- monthly series ----------------------------------------------------
    overall = vt2.groupby(["ym", "test_type"], observed=True).agg(
        tests=("positive", "size"), positives=("positive", "sum")).reset_index()
    monthly = {"byType": [{"ym": x.ym, "type": x.test_type, "tests": int(x.tests),
                           "positives": int(x.positives),
                           "positivity": r(x.positives / x.tests * 100)}
                          for x in overall.itertuples()],
               "byCommunity": [{"id": x.community_id, "ym": x.ym, "n": int(x.n)}
                               for x in cm.itertuples()]}
    arf_month = mc.groupby("year_month", observed=True)["arf_cases"].sum()
    monthly["arf"] = [{"ym": k, "cases": int(v)} for k, v in arf_month.items()]
    j(monthly, "monthly")

    # -- symptoms: what people presented with ------------------------------
    v = ds["gas_visits"]
    vis = v.merge(vt[["visit_id", "positive", "resolved"]], on="visit_id", how="inner")
    vis = vis[vis["resolved"]]
    rows = []
    for s in SYMPTOMS:
        has = vis["other_symptoms"].fillna("").str.contains(s, regex=False)
        k1, n1 = int(vis.loc[has, "positive"].sum()), int(has.sum())
        k2, n2 = int(vis.loc[~has, "positive"].sum()), int((~has).sum())
        diff, pv, half = two_proportion(k1, n1, k2, n2)
        rows.append({"name": s, "withN": n1, "withPos": k1,
                     "withPositivity": r(k1 / n1 * 100) if n1 else None,
                     "withoutPositivity": r(k2 / n2 * 100) if n2 else None,
                     "diff": r(diff * 100), "p": pv,
                     "shareOfPositives": r(
                         has[vis["positive"]].mean() * 100)})
    # structured presentation fields, same treatment
    for label, col, val in [("Skin sores present", "skin_sores_present", "Yes"),
                            ("Skin infection in last 14 days", "skin_infection_previous_14_days", "Yes"),
                            ("Antibiotics for impetigo in last 14 days", "abx_for_impetigo_previous_14_days", "Yes")]:
        has = vis[col].eq(val)
        k1, n1 = int(vis.loc[has, "positive"].sum()), int(has.sum())
        k2, n2 = int(vis.loc[~has, "positive"].sum()), int((~has).sum())
        diff, pv, half = two_proportion(k1, n1, k2, n2)
        rows.append({"name": label, "withN": n1, "withPos": k1,
                     "withPositivity": r(k1 / n1 * 100) if n1 else None,
                     "withoutPositivity": r(k2 / n2 * 100) if n2 else None,
                     "diff": r(diff * 100), "p": pv,
                     "shareOfPositives": r(has[vis["positive"]].mean() * 100)})
    # Stratify by presenting syndrome. Sore throat is present in 76% of
    # pharyngitis visits and 9% of impetigo visits, and the two syndromes have
    # very different positivity -- so the pooled figure for any symptom is
    # mostly a statement about which syndrome the person came in with.
    def stratified(mask: pd.Series) -> tuple[float, float]:
        diffs, weights = [], []
        for dx, chunk in vis.groupby("diagnosis", observed=True):
            if len(chunk) < 100:
                continue
            m = mask.loc[chunk.index]
            if m.sum() < 20 or (~m).sum() < 20:
                continue
            d, _, _ = two_proportion(int(chunk.loc[m, "positive"].sum()), int(m.sum()),
                                     int(chunk.loc[~m, "positive"].sum()), int((~m).sum()))
            diffs.append(d)
            weights.append(len(chunk))
        if not diffs:
            return float("nan"), float("nan")
        return float(np.average(diffs, weights=weights)), float(np.min(diffs))

    masks = {s: vis["other_symptoms"].fillna("").str.contains(s, regex=False)
             for s in SYMPTOMS}
    masks["Skin sores present"] = vis["skin_sores_present"].eq("Yes")
    masks["Skin infection in last 14 days"] = vis["skin_infection_previous_14_days"].eq("Yes")
    masks["Antibiotics for impetigo in last 14 days"] = vis["abx_for_impetigo_previous_14_days"].eq("Yes")

    qs = benjamini_hochberg([x["p"] for x in rows])
    for x, q in zip(rows, qs):
        x["q"] = float(q)
        x["p"] = float(x["p"])
        adj, _ = stratified(masks[x["name"]])
        x["adjDiff"] = r(adj * 100) if not np.isnan(adj) else None
        raw, a = x["diff"] or 0.0, (x["adjDiff"] or 0.0)
        # a sign flip or near-total shrinkage means the pooled number was
        # composition, not the symptom
        if q >= 0.05:
            x["verdict"] = "noise"
        elif np.sign(a) != np.sign(raw) and abs(raw) > 2:
            x["verdict"] = "confounded"
        elif abs(a) < abs(raw) * 0.5:
            x["verdict"] = "confounded"
        elif abs(a) >= 5:
            x["verdict"] = "signal"
        else:
            x["verdict"] = "trivial"

    # how often each symptom count occurs, and positivity by lesion count
    les = vis.dropna(subset=["number_of_lesions"]).copy()
    les["band"] = pd.cut(les["number_of_lesions"], [0, 1, 2, 4, 9, 100],
                         labels=["1", "2", "3-4", "5-9", "10+"])
    lesion = [{"band": str(b), "n": int(len(c)),
               "positivity": r(c["positive"].mean() * 100)}
              for b, c in les.groupby("band", observed=True)]
    bydx = [{"name": k, "n": int(len(c)), "positivity": r(c["positive"].mean() * 100)}
            for k, c in vis.groupby("diagnosis", observed=True)]
    bysrc = [{"name": k, "n": int(len(c)), "positivity": r(c["positive"].mean() * 100)}
             for k, c in vis.groupby("recruitment_source", observed=True)]
    # how often sore throat accompanies each syndrome: the confounder itself
    prox = pd.crosstab(vis["diagnosis"], masks["Sore throat"], normalize="index")
    proxy = [{"diagnosis": str(k), "withSoreThroat": r(float(v) * 100)}
             for k, v in prox[True].items()] if True in prox.columns else []

    j({"symptoms": rows, "lesions": lesion, "byDiagnosis": bydx,
       "byRecruitment": bysrc, "soreThroatBySyndrome": proxy,
       "note": ("Positivity among people who were tested, not among the population. "
                "Everyone here already presented to a clinic, so these are "
                "presentation patterns, not screening performance."),
       "warning": ("Every pooled figure here is confounded by which syndrome the "
                   "person presented with. Impetigo visits test positive far more "
                   "often than pharyngitis visits, and sore throat is largely a "
                   "marker of pharyngitis, so the pooled sore-throat figure points "
                   "the wrong way. Read the adjusted column.")},
      "symptoms")

    # -- audit: the verdict attached to every claim ------------------------
    rep = audit(ds)
    j({"findings": [{
        "claim": f.claim, "verdict": f.verdict.value, "scanner": f.scanner,
        "effect": f.effect, "p": r(f.p_value, 4) if f.p_value is not None else None,
        "n": f.n, "note": f.note} for f in rep.findings],
       "counts": rep.counts()}, "audit")

    # -- external benchmarks -----------------------------------------------
    # Our communities are invented, so nothing real can be JOINED to them. What
    # can be compared is the finding itself, against published values. Every
    # figure here survived adversarial verification; the ones that did not are
    # listed under notCompared, because a benchmark you cannot source is worse
    # than no benchmark. Full provenance: docs/EXTERNAL-BENCHMARKS.md
    linked = int(ds["arf_episodes"]["preceding_gas_visit_id"].notna().sum())
    n_arf = int(ds["arf_episodes"].shape[0])
    # the joined view's missing rate: a test with no treatment row recorded
    blank_tx = float(vt["days_to_treatment"].isna().mean() * 100)

    benchmarks = {
        "comparisons": [
            {
                "question": "Does lower prophylaxis adherence predict recurrence?",
                "oursLabel": "This dataset, time-ordered",
                "ours": "OR 1.021 [1.006, 1.036] per +10pp; "
                        "OR 0.888 [0.808, 0.977] below 80%",
                "published": "OR 0.83 per +10pp; OR 4.00 below 80%",
                "source": "de Dassel et al., J Am Heart Assoc 2018;7(24):e010223",
                "what": "NT RHD register linked to NT hospital admissions, case-control",
                "agreement": "opposes",
                "reading": "Both of ours point the opposite way to the best-established "
                           "effect in the field, and are 'significant' only because n is "
                           "large. That is why we did not build a recurrence model.",
            },
            {
                "question": "Does the point-of-care test agree with culture?",
                "oursLabel": "This dataset, paired swabs",
                "ours": f"{r(agree / n_paired * 100)}% concordance "
                        f"({agree:,} of {n_paired:,})",
                "published": "85.0% sensitivity / 81.0% specificity (remote school "
                             "surveillance); 97.5% / 95.1% pooled clinical",
                "source": "Pickering et al., CMI Communications 2026 (Kimberley WA, "
                          "n=183); Dubois et al., Clin Microbiol Infect 2021 meta-analysis",
                "what": "Molecular GAS point-of-care testing against culture",
                "agreement": "consistent",
                "reading": "Ours sits between the two, which is what you would expect. "
                           "Pickering's lower figures come from culture swabs that "
                           "travelled days at 4-8C in a low-prevalence school population "
                           "- a degraded reference standard, not a worse test.",
            },
            {
                "question": "Is a register's treatment field the same as adherence?",
                "oursLabel": "This dataset",
                "ours": f"{r(blank_tx)}% of tests have no treatment recorded",
                "published": "Under-reported in all jurisdictions; NSW covers only "
                             "consenting patients (44%, later 72%); 2021-22 follow-up "
                             "incomplete",
                "source": "AIHW ARF and RHD report; de Dassel et al., PLoS One 2017 (NT)",
                "what": "What national RHD registers actually capture",
                "agreement": "supports",
                "reading": "The external evidence says a register records delivery, not "
                           "adherence, and under-counts it. That is exactly why we say "
                           "'register-recorded delivery' and refuse to impute the blanks.",
            },
            {
                "question": "How much of the Strep A to ARF pathway can we see?",
                "oursLabel": "This dataset",
                "ours": f"{linked} of {n_arf:,} ARF episodes "
                        f"({r(linked / n_arf * 100)}%) link to a Strep A visit",
                "published": "Registers miss about 25% of Indigenous hospitalised ARF "
                             "and roughly 55% of hospitalised RHD; 52.9% of "
                             "screen-detected definite RHD had no prior diagnosis",
                "source": "Agenson et al., Int J Environ Res Public Health 2020;17(15):5505; "
                          "Roberts et al., Circulation 2014;129(19):1953-61",
                "what": "Completeness of Australian ARF/RHD registers",
                "agreement": "context",
                "reading": "Weak linkage is what register-shaped data looks like in the "
                           "real world too. It is a reason not to model the pathway here, "
                           "not evidence that this dataset is broken.",
            },
            {
                "question": "Can regions be ranked on ARF rate per 100,000?",
                "oursLabel": "This dataset",
                "ours": "Trap: the apparent ranking is a notification-reporting artefact",
                "published": "No verified national rate survived checking; AIHW publishes "
                             "no national trend series at all",
                "source": "AIHW ARF and RHD report, notes",
                "what": "Whether a comparable national rate exists",
                "agreement": "supports",
                "reading": "Registers commenced between 1997 and 2023 with different "
                           "inclusion rules, so there is no valid national rate to rank "
                           "against. Our own ranking fails for a different reason, and "
                           "both say the same thing: do not rank.",
            },
        ],
        "notCompared": [
            {"what": "A national ARF/RHD trend line",
             "why": "None exists. Registers started at different dates (NT 1997, Qld and "
                    "WA 2009, SA 2012, NSW 2016, Victoria 2023) with different inclusion "
                    "rules, and AIHW declines to publish a national series."},
            {"what": "ARF incidence per 100,000 by Indigenous status",
             "why": "Every candidate figure, including the often-quoted NT rate, failed "
                    "verification. It would have to be re-sourced from the current "
                    "edition first."},
            {"what": "A national secondary-prophylaxis adherence percentage",
             "why": "Every candidate statistic failed verification. Only the measurement "
                    "limits survived, and those are in the table above."},
            {"what": "Any real geography overlaid on the map",
             "why": "Our communities and coordinates are invented, so a real boundary "
                    "under them would imply a real place. AIHW register geography is "
                    "jurisdiction-defined 'region of management' and is not a national "
                    "layer in any case."},
            {"what": "Real patient, community or trial data of any kind",
             "why": "Nothing real goes into this tool. The dataset is synthetic by "
                    "design, and community data belongs to communities."},
        ],
    }
    j(benchmarks, "benchmarks")

    # -- categorise every column ------------------------------------------
    THEMES = {
        "Where": ["region", "community", "clinic", "lat", "lon", "remoteness",
                  "jurisdiction", "population", "pop_"],
        "Who": ["sex", "birth", "age", "indigenous", "participant_id", "patient_id",
                "consent", "death"],
        "Presentation": ["symptom", "sores", "lesion", "diagnosis", "skin_infection",
                         "abx_", "carditis", "polyarthritis", "chorea"],
        "Testing": ["test_", "sample_", "collected", "protocol", "turnaround",
                    "assay", "poct", "eligible", "lab_culture", "result"],
        "Analyser": ["device", "operator", "approver", "tube", "software", "run_",
                     "ct_value", "interpretation", "abort", "message", "observation",
                     "regulatory", "analysis_datetime"],
        "Treatment": ["treat", "days_to_treatment", "referred", "dose", "scheduled",
                      "given", "interval", "adherence", "delivery_band", "met_80"],
        "Outcome": ["follow_up", "adverse", "outcome", "surgery", "procedure",
                    "echo", "severity", "priority", "rhd", "arf", "episode", "onset",
                    "recurrent", "certainty"],
        "Programme": ["initiative", "effect_on", "start_date", "end_date",
                      "recruitment", "in_gas_trial", "register_entry"],
    }
    VERDICTS = {
        ("gas_poct_runs", "device_serial"): "noise",
        ("gas_poct_runs", "operator"): "noise",
        ("gas_poct_runs", "tube_lot"): "noise",
        ("gas_poct_runs", "software_version"): "noise",
        ("gas_poct_runs", "tube_expiry"): "noise",
        ("gas_poct_runs", "ct_value"): "noise",
        ("patients", "current_priority"): "trap",
        ("prophylaxis_doses", "given_date"): "structural",
        ("gas_treatment", "treatment_date"): "structural",
        ("gas_treatment", "days_to_treatment"): "structural",
        ("arf_episodes", "carditis"): "noise",
        ("adherence_summary", "adherence_pct"): "noise",
        ("adherence_summary", "delivery_band"): "noise",
        ("adherence_summary", "met_80pct_target"): "noise",
        ("monthly_counts", "rate_per_100k_indigenous"): "trap",
        ("arf_episodes", "preceding_gas_visit_id"): "underpowered",
        ("gas_participants", "patient_id"): "underpowered",
        ("communities", "poct_start_date"): "signal",
        ("gas_tests", "result_turnaround_hours"): "signal",
        ("gas_treatment", "days_to_treatment_signal"): "signal",
        ("rhd_diagnoses", "severity_at_diagnosis"): "signal",
        ("gas_tests", "test_type"): "signal",
    }

    def theme_of(col: str, table: str) -> str:
        for name, keys in THEMES.items():
            if any(k in col for k in keys):
                return name
        return "Other"

    d = ds.dictionary.copy()
    d["table_name"] = d["table"].str.replace(".csv", "", regex=False)
    cats = []
    for x in d.itertuples():
        t, c = x.table_name, x.column
        cats.append({
            "table": t, "column": c, "type": x.type,
            "description": x.description,
            "allowed": None if pd.isna(x.allowed_values) else str(x.allowed_values),
            "blankPct": r(x.blank_pct),
            "theme": theme_of(c, t),
            "verdict": VERDICTS.get((t, c)),
        })
    j({"columns": cats,
       "themes": sorted({c["theme"] for c in cats}),
       "tables": sorted({c["table"] for c in cats})}, "categories")

    # -- analyser reliability, so the site can show the null result --------
    rel = []
    for col in ["device_serial", "operator", "clinic_name", "tube_lot", "software_version"]:
        g = grouped_rate_test(runs["failed"], runs[col], n_draws=6000, seed=7)
        rel.append({"field": col, "groups": int(g.n_groups), "p": r(g.p_value, 3),
                    "dispersion": r(g.statistic, 1), "expected": r(g.null_mean, 1),
                    "worst": str(g.worst_group), "worstPraw": r(g.worst_p_raw, 4),
                    "worstPadj": r(g.worst_p_adjusted, 3),
                    "verdict": "noise" if g.p_value > 0.05 else "signal"})
    j({"baseRate": r(runs["failed"].mean() * 100, 1),
       "byInterpretation": [{"name": k, "n": int(v)} for k, v in
                            runs["interpretation"].value_counts().items()],
       "tests": rel}, "reliability")

    # -- close the loop: the care cascade (mirrors analysis/10) -------------
    j(care_cascade(ds, vt, comm), "cascade")

    print("done")
    return 0


def care_cascade(ds: Dataset, vt: pd.DataFrame, comm: pd.DataFrame) -> dict:
    """Where positives fall out of care, and what that goes with.

    Every number here is also produced by analysis/10_care_cascade.py and
    checked by scripts/verify_findings.py (IDs C1-C5).
    """
    from scipy.stats import fisher_exact

    out = ds["gas_outcomes"][["visit_id", "follow_up_completed"]]
    x = vt.merge(out, on="visit_id", how="left")
    x["treated"] = x["treated_for_gas_skin_infection"].eq("Yes")
    x["followed"] = x["follow_up_completed"].eq("Yes")
    start = pd.to_datetime(x["poct_start_date"])
    x["group"] = np.where(start.isna(), "never",
                          np.where(x["visit_date"] >= start, "after", "before"))

    # 1. the cascade by pathway
    steps = []
    for path, label in [("PoCT", "On-site analyser"), ("Laboratory culture", "Sent to a lab")]:
        d = x[x["test_type"] == path]
        pos = d[d["positive"]]
        steps.append({"path": label, "tested": int(len(d)), "resolved": int(d["resolved"].sum()),
                      "positive": int(len(pos)), "treated": int(pos["treated"].sum()),
                      "followedUp": int((pos["treated"] & pos["followed"]).sum()),
                      "untreatedPct": r((~pos["treated"]).mean() * 100)})
    P = x[x["positive"]]
    by_group = [{"group": g, "label": lab, "untreated": int((~d["treated"]).sum()), "n": int(len(d)),
                 "pct": r((~d["treated"]).mean() * 100)}
                for g, lab in [("before", "Before their analyser"), ("after", "After their analyser"),
                               ("never", "Never had one")]
                for d in [P[P["group"] == g]]]
    follow = {"untreated": [int(P.loc[~P.treated, "followed"].sum()), int((~P.treated).sum())],
              "treated": [int(P.loc[P.treated, "followed"].sum()), int(P.treated.sum())]}

    # 2. what goes with ARF afterwards (register patients only: the only ARF we can see)
    after = set(ds["arf_episodes"]["preceding_gas_visit_id"].dropna())
    parts = ds["gas_participants"][["participant_id", "patient_id"]]
    R = P.merge(parts, on="participant_id", how="left").dropna(subset=["patient_id"])
    R = R.assign(arf=R["visit_id"].isin(after))

    def compare(mask_a, label_a, mask_b, label_b):
        a, b = R[mask_a], R[mask_b]
        ka, kb = int(a["arf"].sum()), int(b["arf"].sum())
        _, p = fisher_exact([[ka, len(a) - ka], [kb, len(b) - kb]])
        return {"a": {"label": label_a, "k": ka, "n": int(len(a)), "pct": r(ka / len(a) * 100)},
                "b": {"label": label_b, "k": kb, "n": int(len(b)), "pct": r(kb / len(b) * 100)},
                "p": r(p, 3), "verdict": "signal" if p < 0.05 else "noise"}

    treat = compare(~R.treated, "Not treated", R.treated, "Treated")
    speed = compare(R.treated & R.same_day, "Treated the same day",
                    R.treated & ~R.same_day, "Treated 1-7 days later")
    rs = pd.to_datetime(R["poct_start_date"])
    on_site = R["visit_date"] >= rs
    analyser = compare(on_site, "Analyser on site", ~on_site, "Lab pathway")

    # 3. tempting claim: "positives predict ARF" -- region-months, region and
    #    calendar-month means removed, then test volume removed
    full = x[x["visit_date"] < "2025-12-01"].assign(ym=lambda d: d["visit_date"].dt.strftime("%Y-%m"))
    rm = (full.groupby(["region_id", "ym"]).agg(pos=("positive", "sum"), tests=("positive", "size"))
          .reset_index())
    mc = ds["monthly_counts"].rename(columns={"year_month": "ym"})[["region_id", "ym", "arf_cases"]]
    rm = rm.merge(mc, on=["region_id", "ym"]).sort_values(["region_id", "ym"]).reset_index(drop=True)

    def tw(s, d):
        s = s - s.groupby(d["region_id"]).transform("mean")
        return s - s.groupby(d["ym"]).transform("mean")

    lags = []
    for lag in (-2, -1, 0, 1, 2, 3):
        d = rm.assign(arf=rm.groupby("region_id")["arf_cases"].shift(-lag)).dropna(subset=["arf"])
        P0, T0, A0 = tw(d["pos"].astype(float), d), tw(d["tests"].astype(float), d), tw(d["arf"].astype(float), d)
        beyond = P0 - (P0 * T0).sum() / (T0 * T0).sum() * T0
        lags.append({"lag": lag, "raw": r(np.corrcoef(P0, A0)[0, 1], 2),
                     "beyondVolume": r(np.corrcoef(beyond, A0)[0, 1], 2)})

    # 4. tempting claim: "an outbreak alarm" -- is there excess variation at all?
    cells = (full.groupby(["community_id", "ym"])["positive"].agg(["sum", "size"]))
    cells = cells[cells["size"] >= 5]
    p0 = cells["sum"].sum() / cells["size"].sum()
    disp = float((((cells["sum"] - cells["size"] * p0) ** 2) / (cells["size"] * p0 * (1 - p0))).sum()
                 / (len(cells) - 1))

    # 5. the nurse's list: every positive with no treatment recorded. Sorted
    #    by community name then date -- never by any measure.
    U = P[~P["treated"]].sort_values(["community_name", "visit_date"])
    open_loops = [{"visit": v.visit_id, "date": v.visit_date, "community": v.community_name,
                   "clinic": v.clinic_name, "path": "Analyser" if v.test_type == "PoCT" else "Lab",
                   "referred": v.referred_for_follow_up == "Yes", "followedUp": bool(v.followed)}
                  for v in U.itertuples()]

    # 6. loop closure over time: share of positives treated, by quarter and pathway
    q = P.assign(q=P["visit_date"].dt.to_period("Q").astype(str))
    q = q[q["visit_date"] < "2025-12-01"]
    closure = [{"q": k[0], "path": "Analyser" if k[1] == "PoCT" else "Lab",
                "treatedPct": r(d["treated"].mean() * 100), "n": int(len(d))}
               for k, d in q.groupby(["q", "test_type"])]

    return {"steps": steps, "byGroup": by_group, "followUp": follow,
            "arf": {"treat": treat, "speed": speed, "analyser": analyser,
                    "registerPositives": int(len(R))},
            "predictsArf": lags, "dispersion": r(disp, 2), "dispersionCells": int(len(cells)),
            "openLoops": open_loops, "closure": closure,
            **mentor_questions(ds, full)}


def mentor_questions(ds: Dataset, full: pd.DataFrame) -> dict:
    """Rain, hotspots, forecasting and conditions at home (mirrors analysis/11;
    checked by scripts/verify_findings.py, IDs M1-M5). `full` is visit_tests
    without the partial final month, with a `ym` column."""
    from scipy import stats as sps

    wet_m = lambda m: m[5:7] in WET

    # rain / season: how much of monthly volume does the calendar explain?
    mon = full.groupby("ym").size()
    fit = mon.groupby(mon.index.str[5:7]).transform("mean")
    r2 = 1 - ((mon - fit) ** 2).sum() / ((mon - mon.mean()) ** 2).sum()

    # hotspots: is the spread between communities more than chance?
    cg = full.groupby("community_id")["positive"].agg(["sum", "size"])
    p0 = cg["sum"].sum() / cg["size"].sum()
    hdisp = float((((cg["sum"] - cg["size"] * p0) ** 2) / (cg["size"] * p0 * (1 - p0))).sum()
                  / (len(cg) - 1))
    rem = full.groupby("remoteness")["positive"].mean() * 100

    # forecast: backtest 2025, then each clinic's expected tests next month
    cm = full.groupby(["community_id", "ym"]).size().unstack(fill_value=0)
    cp = full.groupby(["community_id", "ym"])["positive"].sum().unstack(fill_value=0)
    cols = list(cm.columns)
    e = {"flat": [], "season": [], "lastyr": [], "pflat": [], "pseason": [], "srel": []}
    expected = {}
    names = full.drop_duplicates("community_id").set_index("community_id")["community_name"]
    runs_per_test = len(ds.runs) / int((full["test_type"] == "PoCT").sum() or 1)
    for cid, row in cm.iterrows():
        first = next(m for m in cols if row[m] > 0)
        span = [m for m in cols if m >= first]
        for m in [m for m in span if m.startswith("2025")]:
            prior = [x for x in span if x < m]
            if len(prior) < 12:
                continue
            ss = [x for x in prior if wet_m(x) == wet_m(m)]
            e["flat"].append(abs(row[prior].mean() - row[m]))
            e["season"].append(abs(row[ss].median() - row[m]))
            # the method a clinic manager would reach for first, and the worst
            ly = f"{int(m[:4]) - 1}{m[4:]}"
            e["lastyr"].append(abs(row[ly] - row[m]) if ly in prior else np.nan)
            e["pflat"].append(abs(cp.loc[cid, prior].mean() - cp.loc[cid, m]))
            e["pseason"].append(abs(cp.loc[cid, ss].median() - cp.loc[cid, m]))
            # the same error as a share of that clinic's own month, so a single
            # clinic's range is set by a single clinic's accuracy
            if row[m] > 0:
                e["srel"].append(abs(row[ss].median() - row[m]) / row[m])
        wet_hist = [x for x in span if wet_m(x)]
        if len(span) >= 6 and len(wet_hist) >= 3:
            exp_tests = float(row[wet_hist].median())
            has_poct = bool((full.loc[full["community_id"] == cid, "test_type"] == "PoCT").any())
            expected[names[cid]] = {"tests": r(exp_tests, 0), "_raw": exp_tests,
                                    "cartridges": int(np.ceil(exp_tests * runs_per_test)) if has_poct else None}


    # ---- season-ahead projection -------------------------------------------
    # What IS forecastable is workload, so project it and say how wide the
    # uncertainty is. `full` already stops before 2025-12, which is only
    # part-recorded, so every month here is a complete one and none is dropped.
    tot = full.groupby("ym").size().sort_index()
    complete = list(tot.index)
    years = sorted({k[:4] for k in complete})

    def seasonal_index(hist):
        """Each calendar month against its own year's mean, median across years."""
        by = {}
        for y in years:
            ym = [k for k in hist if k.startswith(y)]
            if len(ym) < 6:
                continue
            mean = float(np.mean([tot[k] for k in ym]))
            for k in ym:
                by.setdefault(k[5:7], []).append(tot[k] / mean)
        return {mo: float(np.median(v)) for mo, v in by.items() if v}

    # backtest the projection itself, so the band is measured and not assumed
    perr = []
    for k in [k for k in complete if k.startswith("2025")]:
        hist = [h for h in complete if h < k]
        if len(hist) < 24:
            continue
        pred = float(np.mean([tot[h] for h in hist[-12:]])) * seasonal_index(hist).get(k[5:7], 1.0)
        perr.append(abs(pred - tot[k]) / tot[k])
    band = float(np.percentile(perr, 80)) if perr else 0.2

    ix = seasonal_index(complete)
    level = float(np.mean([tot[k] for k in complete[-12:]]))
    ly, lm = int(complete[-1][:4]), int(complete[-1][5:7])
    proj = []
    for i in range(1, 7):
        mm = lm + i
        yy, mm = ly + (mm - 1) // 12, (mm - 1) % 12 + 1
        key = f"{yy}-{mm:02d}"
        pt = level * ix[f"{mm:02d}"]
        proj.append({"ym": key, "tests": r(pt, 0), "lo": r(pt * (1 - band), 0),
                     "hi": r(pt * (1 + band), 0), "wet": wet_m(key)})

    history = [{"ym": k, "tests": int(tot[k])} for k in complete]

    # One clinic is not the programme: the programme-wide band (about a tenth)
    # would be far too tight for a single clinic averaging 7.5 tests a month.
    # This band comes from the clinic-level backtest instead.
    cband = float(np.percentile(e["srel"], 80)) if e["srel"] else 0.4
    for v in expected.values():
        raw = v.pop("_raw")
        v["lo"] = r(raw * (1 - cband), 0)
        v["hi"] = r(raw * (1 + cband), 0)
        # order to the top of the range: running out puts a clinic back on the
        # lab pathway, where nearly twice as many positives go untreated
        if v["cartridges"] is not None:
            v["cartridges"] = int(np.ceil(raw * (1 + cband) * runs_per_test))

    # conditions at home: the modelled programmes, against comparable regions
    mc = ds["monthly_counts"].assign(yr=lambda d: d["year_month"].str[:4].astype(int))
    cases = mc.groupby(["region_id", "yr"])["arf_cases_indigenous"].sum()
    pop = ds["population"]
    ipop = pop[pop["indigenous_status"] == "Indigenous"].groupby(["region_id", "year"])["population"].sum()
    ctrl = ["R03", "R04", "R13", "R14", "R15", "R17", "R18", "R19", "R20"]

    def rate_ratio(t, c, pre, post):
        s = lambda regs, yrs: (sum(cases.get((g, y), 0) for g in regs for y in yrs),
                               sum(ipop.get((g, y), 0) for g in regs for y in yrs))
        (a, A), (b, B), (e_, E), (f, F) = s(t, pre), s(t, post), s(c, pre), s(c, post)
        rr = (b / B) / (a / A) / ((f / F) / (e_ / E))
        se = np.sqrt(1 / a + 1 / b + 1 / e_ + 1 / f)
        lo, hi = rr * np.exp(-1.96 * se), rr * np.exp(1.96 * se)
        p = float(2 * sps.norm.sf(abs(np.log(rr)) / se))
        return {"rr": r(rr, 2), "lo": r(lo, 2), "hi": r(hi, 2), "p": r(p, 3)}

    programmes = [
        {"name": "Remote housing upgrade", "where": "R06 from 2019, against R07 to R10",
         **rate_ratio(["R06"], ["R07", "R08", "R09", "R10"], range(2015, 2019), range(2020, 2026))},
        {"name": "Skin sore screening, while it ran", "where": "R01 and R02, 2018 to 2021",
         **rate_ratio(["R01", "R02"], ctrl, range(2014, 2018), range(2019, 2021))},
        {"name": "Skin sore screening, after it stopped", "where": "R01 and R02, from mid-2021",
         **rate_ratio(["R01", "R02"], ctrl, range(2019, 2021), range(2022, 2026))},
        {"name": "Community prevention program", "where": "R11 and R12 from 2021",
         **rate_ratio(["R11", "R12"], ctrl, range(2017, 2021), range(2022, 2026))},
    ]
    # four looks at the same question, so correct for having made four
    for pg in programmes:
        pg["pAdj"] = r(min(1.0, pg["p"] * len(programmes)), 3)
        pg["verdict"] = "signal" if pg["pAdj"] < 0.05 else "noise"

    # does infection recur in the same person? (a home signal would show here)
    vt = ds.visit_tests
    rs = vt[vt["resolved"]].sort_values(["participant_id", "visit_date", "visit_id"])
    rs = rs.assign(nxt=rs.groupby("participant_id")["positive"].shift(-1),
                   gap=(rs.groupby("participant_id")["visit_date"].shift(-1) - rs["visit_date"]).dt.days)
    pr = rs[rs["nxt"].notna() & rs["recruitment_source"].ne("Follow up visit") & (rs["gap"] >= 30)]
    after_pos, after_neg = pr[pr["positive"]], pr[~pr["positive"]]

    return {
        "season": {"r2": r(r2, 2)},
        "hotspots": {"dispersion": r(hdisp, 2), "min": r(cg["sum"].div(cg["size"]).min() * 100),
                     "max": r(cg["sum"].div(cg["size"]).max() * 100), "communities": int(len(cg)),
                     "remote": r(rem.get("Remote")), "veryRemote": r(rem.get("Very Remote"))},
        "projection": {"history": history, "months": proj, "band": r(band * 100, 0),
                       "backtestMeanErr": r(float(np.mean(perr)) * 100, 1), "backtestN": len(perr),
                       "level": r(level, 0)},
        "forecast": {"testsFlat": r(np.mean(e["flat"]), 2), "testsSeason": r(np.mean(e["season"]), 2),
                     "testsLastYear": r(np.nanmean(e["lastyr"]), 2),
                     "posFlat": r(np.mean(e["pflat"]), 2), "posSeason": r(np.mean(e["pseason"]), 2),
                     "n": int(len(e["flat"])),
                     "meanPositives": r(cp[[m for m in cols if m.startswith("2025")]].values.mean(), 1),
                     "band": r(band * 100, 0), "clinicBand": r(cband * 100, 0),
                     "meanTests": r(cm[[m for m in cols if m.startswith("2025")]].values.mean(), 1),
                     "expected": expected},
        "programmes": programmes,
        "recurrence": {"afterPos": r(after_pos["nxt"].mean() * 100),
                       "afterNeg": r(after_neg["nxt"].mean() * 100)},
    }


if __name__ == "__main__":
    raise SystemExit(main())
