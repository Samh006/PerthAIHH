"""Rendering a Report as console text or Markdown."""
from __future__ import annotations

from .core import Finding, Report, Verdict

SECTIONS = [
    ("Build on this", (Verdict.SIGNAL,),
     "Large, tested, and the comparison is fair."),
    ("Traps and artefacts", (Verdict.TRAP, Verdict.STRUCTURAL),
     "These will actively mislead. Read before modelling anything."),
    ("Tested and discarded", (Verdict.NOISE, Verdict.TRIVIAL, Verdict.UNDERPOWERED),
     "Each of these is a plausible claim that did not survive testing."),
]


def to_markdown(report: Report, include_notes: bool = True) -> str:
    lines = [f"# {report.title}", ""]
    counts = report.counts()
    lines.append("| Verdict | Count | Meaning |")
    lines.append("|---|---:|---|")
    meaning = {
        "signal": "build on it", "noise": "indistinguishable from chance",
        "trivial": "real but too small to act on", "trap": "will mislead",
        "structural": "a property of the encoding, not a finding",
        "underpowered": "too few observations to say",
    }
    for v, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        lines.append(f"| {v} | {n} | {meaning.get(v, '')} |")
    lines.append("")

    for title, verdicts, blurb in SECTIONS:
        items = report.of(*verdicts)
        if not items:
            continue
        lines += [f"## {title}", "", blurb, ""]
        lines.append("| Claim | Verdict | Effect | p | n |")
        lines.append("|---|---|---|---:|---:|")
        for f in items:
            p = "" if f.p_value is None else (
                f"{f.p_value:.3g}" + (f" (adj {f.p_adjusted:.3g})"
                                      if f.p_adjusted is not None
                                      and f.p_adjusted != f.p_value else ""))
            n = "" if f.n is None else f"{f.n:,}"
            lines.append(f"| {f.claim} | {f.verdict.value} | {f.effect or ''} | {p} | {n} |")
        lines.append("")
        if include_notes:
            for f in items:
                if f.note:
                    lines += [f"**{f.claim}** — {f.note}", ""]
    return "\n".join(lines)


def to_console(report: Report) -> str:
    return str(report)


def refusal_list(report: Report) -> str:
    """The discarded claims, phrased as refusals.

    This is the artefact worth putting in front of a reviewer: it says what
    you would not claim, and why, with the number attached.
    """
    lines = ["# What we would not claim", ""]
    # placebo runs are validation of the design, not claims anyone wanted to
    # make, so they belong in the report rather than the refusal list
    items = [f for f in report.of(Verdict.NOISE, Verdict.TRIVIAL,
                                  Verdict.TRAP, Verdict.STRUCTURAL)
             if f.scanner != "placebo" and not f.claim.startswith("placebo:")]
    for i, f in enumerate(items, 1):
        why = (f.note.split(". ")[0] if f.note else f.verdict.value).rstrip(".")
        p = f" (p={f.p_value:.3g})" if f.p_value is not None else ""
        lines.append(f"{i}. **Not:** {f.claim}{p}. {why}.")
    return "\n".join(lines)
