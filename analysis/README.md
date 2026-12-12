# Analysis scripts

Eleven read-only scripts, one per question. Standard library only — no `pip install`, no `pandas`. Run each with the data directory as its single argument:

```bash
python3 -I analysis/01_poct_accuracy_turnaround.py data
```

`-I` is isolated mode: Python will not import anything from the data directory or the working directory. Worth keeping, since the data directory is full of files whose names could shadow a module.

| # | Script | Question it answers |
|---|---|---|
| 01 | `01_poct_accuracy_turnaround.py` | How do point-of-care and lab results compare, and how long does each take? |
| 02 | `02_run_quality_noise_tests.py` | Do analyser failures cluster by device, operator, lot or software — really? |
| 03 | `03_adherence_bands_confounders.py` | Does adherence band predict outcomes? What does the notification change do to the trend? |
| 04 | `04_register_structure.py` | Does the register side carry any real structure, and who can reach a PoCT? |
| 05 | `05_leakage_and_did.py` | Which fields leak the outcome, and did the two adherence programmes work? |
| 06 | `06_treatment_chain.py` | Does a faster test actually lead to faster treatment, and who fell through? |
| 07 | `07_adherence_continuous.py` | Modelled the way the literature says, is there an adherence effect at all? |
| 08 | `08_rollout_did_quiet_sites.py` | What did the PoCT rollout change, against the 5 communities that never got it? Which sites have gone quiet, compared with their own same-season months? |
| 09 | `09_hl7_feed_integrity.py` | Does the raw analyser feed match the parsed table? (39 messages arrive twice) |
| 10 | `10_care_cascade.py` | Where do positives fall out of care, and does being treated at all, or being treated fast, go with less ARF? Plus two tempting claims that fail. |
| 11 | `11_mentor_questions.py` | A mentor's questions: does rain drive infection, are there hotspots, what can be forecast, and do the housing and prevention programmes show up? |

Each script prints a numbered section with its sample sizes and test statistics. Nothing writes to `data/`.

Start with **08** for the headline result and **02** for the reason most of this dataset's apparent findings are not findings. [docs/METHODS.md](../docs/METHODS.md) explains the statistical choices; [docs/FINDINGS.md](../docs/FINDINGS.md) collects the results.
