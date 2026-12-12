"""signalscan — tell signal from noise before you build on it.

A small framework for auditing an observational dataset. It tests the claims
people reach for first, and gives each one a verdict rather than a p-value:
build on it, discard it, or do not touch it.

    from signalscan import Dataset, audit, to_markdown

    ds = Dataset("data")
    report = audit(ds)
    print(report)                 # console summary
    open("AUDIT.md", "w").write(to_markdown(report))

The scanners cover the common areas where noise comes to look like signal:

  group variation   league tables over clinics, devices, operators, batches
  leakage           fields updated after the outcome they appear to predict
  missingness       blanks that encode an event rather than a gap
  small numbers     rates built on too few events to rank
  selection         subsets that are not like the rest of the data
  gradient          ordered exposures, where a dose-response is believable
  staggered design  before-and-after with units that never adopted as controls
  placebo           the same design on untreated units, to measure its error rate
  simpson           associations that reverse once you stratify
"""
from .core import Finding, Report, Verdict
from .dataset import Dataset
from .report import refusal_list, to_console, to_markdown
from .profiles import audit

__version__ = "0.1.0"
__all__ = [
    "Dataset", "Finding", "Report", "Verdict",
    "audit", "to_markdown", "to_console", "refusal_list",
]
