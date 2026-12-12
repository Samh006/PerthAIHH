"""The Strep A / ARF-RHD profile: the generic scanners pointed at this bundle.

This module contains no statistics. It only declares which questions are worth
asking of this dataset. Everything it concludes comes from signalscan.scanners,
so the same sweep can be pointed at a different dataset by writing a different
profile.
"""
from __future__ import annotations

import pandas as pd

from ..core import Report, Verdict
from ..dataset import Dataset
from ..scanners import (
    scan_gradient, scan_group_variation, scan_leakage, scan_missingness,
    scan_placebos, scan_selection, scan_simpson, scan_small_numbers,
    scan_staggered_adoption,
)

SEVERITY = ["Mild", "Moderate", "Severe"]
RUN_GROUPINGS = [
    ("device_serial", "a faulty analyser can be identified"),
    ("operator", "an operator needs retraining"),
    ("clinic_name", "clinics can be ranked on analyser reliability"),
    ("tube_lot", "a bad assay tube lot can be identified"),
    ("software_version", "the analyser software version affects reliability"),
]


def audit(ds: Dataset, fast: bool = False) -> Report:
    """Run the full sweep. `fast` cuts resampling for a quick look."""
    draws = 4_000 if fast else 20_000
    boots = 400 if fast else 2_000
    rep = Report("Signal and noise audit: Strep A point-of-care dataset")

    # 1. The league-table family. Every one of these is a project someone
    #    builds before lunch.
    runs = ds.runs
    for col, claim in RUN_GROUPINGS:
        rep.add(scan_group_variation(runs, "failed", col, claim=claim,
                                     n_draws=draws, seed=7))

    # 2. Schema traps. Run leakage against the register, where the outcome
    #    (surgery) is recorded separately from the fields that describe it.
    pts = ds["patients"]
    rhd = ds["rhd_diagnoses"]
    surg = set(ds["surgery"]["patient_id"])
    reg = pts.assign(had_surgery=pts["patient_id"].isin(surg))
    rep.extend(scan_leakage(reg, "had_surgery",
                            candidates=["current_priority", "sex",
                                        "indigenous_status", "region_id"]))
    rhd_j = rhd.assign(had_surgery=rhd["patient_id"].isin(surg))
    rep.extend(scan_leakage(rhd_j, "had_surgery",
                            candidates=["severity_at_diagnosis",
                                        "priority_at_diagnosis", "previous_arf"]))

    # 3. Missingness: structural or informative?
    doses = ds["prophylaxis_doses"]
    rep.extend(scan_missingness(doses, columns=["given_date"],
                                explain_with=["status"]))
    treat = ds["gas_treatment"]
    rep.extend(scan_missingness(treat,
                                columns=["treatment_date", "days_to_treatment"],
                                explain_with=["treated_for_gas_skin_infection"]))

    # 4. The one register-side gradient that is real, and the one that is not.
    rep.add(scan_gradient(rhd_j, "had_surgery", "severity_at_diagnosis",
                          order=SEVERITY,
                          claim="RHD severity at diagnosis predicts valve surgery"))
    arf = ds["arf_episodes"]
    arf_j = arf.assign(has_rhd=arf["patient_id"].isin(set(rhd["patient_id"])))
    rep.add(scan_gradient(arf_j, "has_rhd", "carditis", order=["No", "Yes"],
                          claim="carditis at ARF onset predicts later RHD"))

    # 5. Is the lab-paired subset safe to quote a number from?
    vt = ds.visit_tests
    poct = vt[vt["test_type"] == "PoCT"]
    paired = poct["lab_culture_result"].notna()
    rep.extend(scan_selection(poct, paired,
                              compare=["positive", "remoteness",
                                       "result_turnaround_hours"],
                              subset_name="lab-paired subset"))

    # 6. The staggered rollout: the question the brief actually asks.
    #    Unit of analysis is a treated visit (days_to_treatment is blank when
    #    nobody was treated), whatever the result: 974 of the 5,356 follow a
    #    negative or unresolved test. Controls are the never-PoCT communities,
    #    and only 5 of the 21 have any visits -- the note names them.
    comm = ds["communities"]
    adoption = {r.community_id: r.poct_start_date for r in comm.itertuples()
                if pd.notna(r.poct_start_date)}
    treated_vt = vt.dropna(subset=["days_to_treatment"])
    rep.add(scan_staggered_adoption(
        treated_vt, "days_to_treatment", "community_id", "visit_date",
        adoption, n_boot=boots, seed=5,
        claim="the point-of-care rollout shortened time to treatment "
              "(days, treated visits)"))
    rep.add(scan_staggered_adoption(
        treated_vt.assign(same_day=treated_vt["same_day"].astype(float)),
        "same_day", "community_id", "visit_date", adoption,
        n_boot=boots, seed=5,
        claim="the point-of-care rollout raised same-day treatment "
              "(share of treated visits)"))

    # 7. Placebos on communities that never adopted, to measure the design's
    #    own error rate. The adopters must be excluded from the control pool,
    #    or the real rollout moves the controls and every placebo "works".
    counts = treated_vt["community_id"].value_counts()
    never = [c for c in counts.index if c not in adoption and counts[c] >= 60]
    if never:
        rep.extend(scan_placebos(
            treated_vt, "days_to_treatment", "community_id", "visit_date",
            never[:6], cut="2024-01-01", exclude_units=set(adoption),
            n_boot=max(300, boots // 4), seed=5))

    # 8. Rates built on too few events to rank. Granularity matters: the
    #    published rate is monthly, so test it at the resolution it is used.
    mc = ds["monthly_counts"].copy()
    mc["region_year"] = mc["region_id"] + " " + mc["year_month"].str[:4]
    rep.extend(scan_small_numbers(
        mc, "arf_cases", "region_year", rate="rate_per_100k_indigenous",
        claim="regions can be ranked by their ARF rate per 100,000"))

    # 9. Is the point-of-care treatment advantage real, or is it that the
    #    communities with analysers were already faster?
    paired_vt = vt.dropna(subset=["days_to_treatment"]).copy()
    paired_vt["same_day_b"] = paired_vt["same_day"].astype(bool)
    if paired_vt["test_type"].nunique() == 2:
        rep.add(scan_simpson(paired_vt, "same_day_b", "test_type",
                             "community_id", min_stratum=60))

    # 10. The care cascade. Does being treated at all -- or being treated
    #     fast -- go with less ARF afterwards? ARF is only visible for people
    #     already on the register, so this uses their positive results, and
    #     "ARF after" means an episode 2-6 weeks after the visit.
    parts = ds["gas_participants"][["participant_id", "patient_id"]]
    after = set(ds["arf_episodes"]["preceding_gas_visit_id"].dropna())
    reg_pos = (vt[vt["positive"]].merge(parts, on="participant_id", how="left")
               .dropna(subset=["patient_id"]))
    reg_pos = reg_pos.assign(arf_after=reg_pos["visit_id"].isin(after))
    f = scan_gradient(reg_pos, "arf_after", "treated_for_gas_skin_infection",
                      order=["Yes", "No"],
                      claim="an untreated positive goes with more ARF in the next "
                            "6 weeks (register patients)")
    untreated = reg_pos[reg_pos["treated_for_gas_skin_infection"] == "No"]
    if f.verdict is Verdict.SIGNAL:
        f.note = (f"Treated vs untreated: {f.effect}. Small numbers: "
                  f"{len(untreated)} untreated positives and "
                  f"{int(untreated['arf_after'].sum())} ARF episodes, one of a "
                  f"handful of comparisons explored. A lead to confirm with "
                  f"more data, not a proof. Only register patients' ARF is "
                  f"visible.")
    rep.add(f)
    tx = reg_pos[reg_pos["treated_for_gas_skin_infection"] == "Yes"]
    tx = tx.assign(speed=tx["same_day"].map({True: "same day", False: "1-7 days"}))
    rep.add(scan_gradient(tx, "arf_after", "speed", order=["same day", "1-7 days"],
                          claim="treating the same day rather than within a week "
                                "goes with less ARF (register patients)"))

    return rep
