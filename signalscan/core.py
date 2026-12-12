"""Findings, verdicts and the report container.

Everything a scanner produces is a Finding. A Finding is deliberately
opinionated: it carries a verdict, not just a p-value, because the whole
point of this package is to answer "should I build on this?" rather than
"what is the test statistic?".
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any, Optional


class Verdict(enum.Enum):
    """What to do about a finding."""

    SIGNAL = "signal"          # large, survives testing: build on it
    NOISE = "noise"            # indistinguishable from chance: discard
    TRIVIAL = "trivial"        # statistically real, practically meaningless
    TRAP = "trap"              # will actively mislead: leakage, artefact
    STRUCTURAL = "structural"  # not a finding, a property of the encoding
    UNDERPOWERED = "underpowered"  # too few observations to say

    @property
    def buildable(self) -> bool:
        return self is Verdict.SIGNAL

    @property
    def icon(self) -> str:
        return {
            "signal": "[+]", "noise": "[-]", "trivial": "[~]",
            "trap": "[!]", "structural": "[=]", "underpowered": "[?]",
        }[self.value]


@dataclass
class Finding:
    """One claim, tested.

    `claim` is phrased as the thing a person might want to assert, so that a
    NOISE verdict reads as a refusal: "Device X is faulty -> noise".
    """

    claim: str
    verdict: Verdict
    scanner: str = ""
    effect: Optional[str] = None     # human-readable effect size
    stat: Optional[float] = None
    p_value: Optional[float] = None
    p_adjusted: Optional[float] = None
    n: Optional[int] = None
    note: str = ""
    detail: dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        bits = [f"{self.verdict.icon} {self.claim}"]
        if self.effect:
            bits.append(f"effect={self.effect}")
        if self.p_value is not None:
            p = f"p={self.p_value:.3g}"
            if self.p_adjusted is not None and self.p_adjusted != self.p_value:
                p += f" (adj {self.p_adjusted:.3g})"
            bits.append(p)
        if self.n is not None:
            bits.append(f"n={self.n:,}")
        line = "  ".join(bits)
        return line + (f"\n      {self.note}" if self.note else "")


@dataclass
class Report:
    """A run of scanners over one dataset."""

    title: str = "Signal and noise audit"
    findings: list[Finding] = field(default_factory=list)

    def add(self, *findings: Finding) -> "Report":
        for f in findings:
            if f is not None:
                self.findings.append(f)
        return self

    def extend(self, findings) -> "Report":
        return self.add(*findings)

    def of(self, *verdicts: Verdict) -> list[Finding]:
        return [f for f in self.findings if f.verdict in verdicts]

    @property
    def signal(self) -> list[Finding]:
        return self.of(Verdict.SIGNAL)

    @property
    def discarded(self) -> list[Finding]:
        return self.of(Verdict.NOISE, Verdict.TRIVIAL, Verdict.UNDERPOWERED)

    @property
    def traps(self) -> list[Finding]:
        return self.of(Verdict.TRAP, Verdict.STRUCTURAL)

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for f in self.findings:
            out[f.verdict.value] = out.get(f.verdict.value, 0) + 1
        return out

    def __str__(self) -> str:
        lines = [self.title, "=" * len(self.title), ""]
        for group, items in (
            ("Build on this", self.signal),
            ("Traps and artefacts", self.traps),
            ("Tested and discarded", self.discarded),
        ):
            if not items:
                continue
            lines += [f"{group}  ({len(items)})", "-" * 60]
            lines += [str(f) for f in items]
            lines.append("")
        counts = ", ".join(f"{k}={v}" for k, v in sorted(self.counts().items()))
        lines.append(f"total {len(self.findings)} findings: {counts}")
        return "\n".join(lines)
