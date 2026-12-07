"""KPI definitions (versioned), achievement status, trends and safe aggregation.

SRS references: section 6 (KPI and performance management).

- A KPI definition is versioned; history stays traceable and old submissions keep the
  definition version they were measured under.
- Direction matters: for "lower is better" KPIs (e.g. churn) a smaller actual is better.
- Child KPIs are summed into a parent ONLY if definition, unit, direction and
  measurement period are compatible; otherwise aggregation is refused.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, datetime
from decimal import Decimal
from typing import Dict, List, Optional, Sequence

HIGHER, LOWER = "HIGHER_IS_BETTER", "LOWER_IS_BETTER"
FREQUENCIES = ("DAILY", "WEEKLY", "MONTHLY", "QUARTERLY", "ANNUAL")


class KpiError(ValueError):
    pass


@dataclass(frozen=True)
class KpiDefinition:
    kpi_id: str
    version: int
    name: str
    formula: str  # human/auditable text such as "collections / invoiced * 100"
    unit: str
    direction: str
    frequency: str
    owner: str
    entity: str
    effective_from: date

    def __post_init__(self):
        if self.direction not in (HIGHER, LOWER):
            raise KpiError("direction must be HIGHER_IS_BETTER or LOWER_IS_BETTER")
        if self.frequency not in FREQUENCIES:
            raise KpiError(f"unknown frequency {self.frequency}")
        if not self.owner or not self.formula:
            raise KpiError("KPI needs an owner and a formula")


def new_version(old: KpiDefinition, changed_by: str, effective_from: date, **changes) -> KpiDefinition:
    """Create the next version. The old version is never edited."""
    if not changed_by:
        raise KpiError("Who changed the definition must be recorded")
    if effective_from <= old.effective_from:
        raise KpiError("New version must take effect after the previous one")
    return replace(old, version=old.version + 1, effective_from=effective_from, **changes)


@dataclass(frozen=True)
class Submission:
    kpi_id: str
    period: str  # "2027-04"
    definition_version: int
    target: Decimal
    actual: Decimal
    submitted_by: str
    evidence: str = ""


def status(sub: Submission, direction: str, exceed_pct: Decimal = Decimal("10")) -> str:
    """ACHIEVED, EXCEEDED or MISSED against the target, respecting direction."""
    t, a = Decimal(sub.target), Decimal(sub.actual)
    better = a >= t if direction == HIGHER else a <= t
    if not better:
        return "MISSED"
    if t == 0:
        return "ACHIEVED"
    margin = (a - t) / abs(t) * 100 if direction == HIGHER else (t - a) / abs(t) * 100
    return "EXCEEDED" if margin >= exceed_pct else "ACHIEVED"


def missing_submissions(expected_periods: Sequence[str], submitted: Sequence[Submission]) -> List[str]:
    have = {s.period for s in submitted}
    return [p for p in expected_periods if p not in have]


def repeated_underperformance(history: Sequence[Submission], direction: str, run: int = 3) -> bool:
    """True if the most recent `run` periods were all MISSED."""
    ordered = sorted(history, key=lambda s: s.period)[-run:]
    return len(ordered) == run and all(status(s, direction) == "MISSED" for s in ordered)


def trend(history: Sequence[Submission], direction: str) -> str:
    """IMPROVING, WORSENING or FLAT, comparing the last two periods."""
    ordered = sorted(history, key=lambda s: s.period)
    if len(ordered) < 2:
        return "INSUFFICIENT_DATA"
    prev, last = ordered[-2].actual, ordered[-1].actual
    if prev == last:
        return "FLAT"
    up = last > prev
    return "IMPROVING" if up == (direction == HIGHER) else "WORSENING"


def can_aggregate(children: Sequence[KpiDefinition], child_periods: Sequence[str]) -> List[str]:
    """Return reasons aggregation is NOT allowed (empty list = allowed)."""
    if not children:
        return ["No child KPIs"]
    problems: List[str] = []
    first = children[0]
    for c in children[1:]:
        if c.unit != first.unit:
            problems.append(f"Unit mismatch: {first.unit} vs {c.unit}")
        if c.direction != first.direction:
            problems.append("Direction mismatch")
        if c.formula != first.formula:
            problems.append("Definition (formula) mismatch")
        if c.frequency != first.frequency:
            problems.append("Measurement frequency mismatch")
    if len(set(child_periods)) > 1:
        problems.append("Measurement periods differ")
    if first.unit in ("%", "ratio"):
        problems.append("Percentages and ratios cannot be summed; define a weighted formula instead")
    return problems


def aggregate_sum(children: Sequence[KpiDefinition], subs: Sequence[Submission]) -> Dict:
    problems = can_aggregate(children, [s.period for s in subs])
    if problems:
        raise KpiError("; ".join(problems))
    return {"target": sum((s.target for s in subs), Decimal("0")),
            "actual": sum((s.actual for s in subs), Decimal("0")), "label": "AGGREGATED_SYNTHETIC"}
