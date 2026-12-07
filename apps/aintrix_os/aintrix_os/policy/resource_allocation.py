"""Group resource allocation: capital requests vs utilisation, and person capacity calendars.

SRS references: section 23. This module NEVER moves funds between legal entities; it only
records requests, decisions and results. Every transfer still needs the legal, accounting
and approval workflow.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Sequence

REQUEST_FIELDS = ("requesting_entity", "amount", "justification", "expected_return", "risk", "review_date",
                  "measurable_outcome")


class AllocationError(ValueError):
    pass


@dataclass
class CapitalRequest:
    request_id: str
    requesting_entity: str
    amount: Decimal
    justification: str
    expected_return: str
    risk: str
    review_date: Optional[date]
    measurable_outcome: str
    allocated: Decimal = Decimal("0")
    utilised: Decimal = Decimal("0")
    result_achieved: str = ""
    transferred_by_this_module: bool = False  # always False; documents the boundary

    def validate(self) -> List[str]:
        return [f"Missing {f}" for f in REQUEST_FIELDS if not getattr(self, f)]


def allocate(req: CapitalRequest, amount: Decimal, approved_by: str) -> None:
    """Record an allocation DECISION. Does not move money."""
    problems = req.validate()
    if problems:
        raise AllocationError("; ".join(problems))
    if not approved_by:
        raise AllocationError("An allocation needs an approver")
    if amount <= 0 or amount > req.amount:
        raise AllocationError("Allocated amount must be positive and not more than requested")
    req.allocated = amount


def utilisation_report(reqs: Sequence[CapitalRequest]) -> List[Dict]:
    rows = []
    for r in reqs:
        unused = r.allocated - r.utilised
        rows.append({"request_id": r.request_id, "entity": r.requesting_entity, "allocated": r.allocated,
                     "utilised": r.utilised, "unused": unused,
                     "utilisation_pct": round(float(r.utilised * 100 / r.allocated), 1) if r.allocated else None,
                     "over_utilised": r.utilised > r.allocated, "has_result": bool(r.result_achieved)})
    return rows


def surplus_vs_need(cash_by_entity: Dict[str, Decimal], requests: Sequence[CapitalRequest],
                    reserve: Dict[str, Decimal] = None) -> List[Dict]:
    """Show which entities have spare cash beyond a reserve while another asks for support.

    Output is information for Group Authority only; nothing is transferred.
    """
    reserve = reserve or {}
    spare = {e: c - reserve.get(e, Decimal("0")) for e, c in cash_by_entity.items()}
    out = []
    for r in requests:
        donors = sorted(((e, s) for e, s in spare.items() if e != r.requesting_entity and s >= r.amount),
                        key=lambda x: -x[1])
        out.append({"request_id": r.request_id, "needs": r.amount,
                    "possible_sources": [d[0] for d in donors],
                    "note": "Information only. Transfers need legal, accounting and approval processes."})
    return out


@dataclass
class WorkingCalendar:
    name: str
    weekdays: tuple = (0, 1, 2, 3, 4)  # Monday-Friday
    holidays: frozenset = frozenset()
    hours_per_day: Decimal = Decimal("8")

    def is_working(self, d: date) -> bool:
        return d.weekday() in self.weekdays and d not in self.holidays

    def working_days(self, start: date, end: date) -> int:
        if end < start:
            return 0
        n, d = 0, start
        while d <= end:
            n += self.is_working(d)
            d += timedelta(days=1)
        return n

    def capacity_hours(self, start: date, end: date, allocation_pct: Decimal = Decimal("100")) -> Decimal:
        return self.working_days(start, end) * self.hours_per_day * allocation_pct / Decimal(100)


def person_load(capacity_hours: Optional[Decimal], planned_hours: Decimal) -> Dict:
    """Unknown capacity is not zero capacity."""
    if capacity_hours is None:
        return {"status": "UNKNOWN_CAPACITY", "load_pct": None}
    if capacity_hours == 0:
        return {"status": "NO_CAPACITY", "load_pct": None if planned_hours == 0 else float("inf")}
    pct = round(float(planned_hours * 100 / capacity_hours), 1)
    return {"status": "OVERLOADED" if pct > 100 else "OK", "load_pct": pct}
