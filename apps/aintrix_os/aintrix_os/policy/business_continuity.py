"""Business continuity: critical roles, process dependencies, plan versions, readiness.

SRS references: section 20. Incidents are recorded and escalated; continuity plans are
versioned and tested so the group can see which critical processes are unprotected.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, datetime
from typing import Dict, List, Optional, Sequence

INCIDENT_TYPES = ("CRITICAL_EMPLOYEE_DEPARTURE", "CLIENT_LOSS", "FINANCIAL_SHORTFALL", "CYBER_INCIDENT",
                  "DATA_LOSS", "VENDOR_FAILURE", "PRODUCT_OUTAGE", "LEGAL_DISPUTE", "OPERATIONAL_SHUTDOWN")
SEVERITIES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")


class ContinuityError(ValueError):
    pass


@dataclass
class CriticalProcess:
    process_id: str
    entity: str
    name: str
    primary_owner: str
    backup_owner: str = ""
    depends_on_vendors: List[str] = field(default_factory=list)
    depends_on_processes: List[str] = field(default_factory=list)
    recovery_time_hours: int = 24


@dataclass(frozen=True)
class Plan:
    process_id: str
    version: int
    steps: tuple
    approved_by: str
    approved_on: date
    last_tested_on: Optional[date] = None


def revise_plan(old: Plan, steps: Sequence[str], approved_by: str, on: date) -> Plan:
    if not approved_by:
        raise ContinuityError("A plan revision needs an approver")
    return replace(old, version=old.version + 1, steps=tuple(steps), approved_by=approved_by,
                   approved_on=on, last_tested_on=None)  # a changed plan must be tested again


def readiness(processes: Sequence[CriticalProcess], plans: Dict[str, Plan], today: date,
              test_every_days: int = 365) -> List[Dict]:
    """One row per critical process listing what is missing."""
    rows = []
    for p in processes:
        gaps: List[str] = []
        plan = plans.get(p.process_id)
        if not p.backup_owner:
            gaps.append("No backup owner")
        elif p.backup_owner == p.primary_owner:
            gaps.append("Backup owner is the same person as the primary owner")
        if plan is None:
            gaps.append("No continuity plan")
        else:
            if plan.last_tested_on is None:
                gaps.append("Plan has never been tested")
            elif (today - plan.last_tested_on).days > test_every_days:
                gaps.append("Plan test is out of date")
        rows.append({"process_id": p.process_id, "entity": p.entity, "ready": not gaps, "gaps": gaps})
    return rows


def single_points_of_failure(processes: Sequence[CriticalProcess]) -> Dict[str, List[str]]:
    """Vendors or people that more than one critical process depends on."""
    by_vendor: Dict[str, List[str]] = {}
    by_owner: Dict[str, List[str]] = {}
    for p in processes:
        for v in p.depends_on_vendors:
            by_vendor.setdefault(v, []).append(p.process_id)
        by_owner.setdefault(p.primary_owner, []).append(p.process_id)
    return {"vendors": sorted(v for v, ps in by_vendor.items() if len(ps) > 1),
            "people": sorted(o for o, ps in by_owner.items() if len(ps) > 1)}


def affected_by_failure(processes: Sequence[CriticalProcess], failed_process: str) -> List[str]:
    """All processes that (directly or indirectly) depend on a failed one."""
    deps = {p.process_id: p.depends_on_processes for p in processes}
    hit, frontier = set(), {failed_process}
    while frontier:
        nxt = {pid for pid, ds in deps.items() if frontier & set(ds)} - hit
        hit |= nxt
        frontier = nxt
    return sorted(hit)


@dataclass
class Incident:
    incident_id: str
    kind: str
    severity: str
    entity: str
    owner: str
    opened_at: datetime
    resolution_deadline: datetime
    closure_evidence: str = ""
    closed_at: Optional[datetime] = None

    def __post_init__(self):
        if self.kind not in INCIDENT_TYPES:
            raise ContinuityError(f"Unknown incident type {self.kind}")
        if self.severity not in SEVERITIES:
            raise ContinuityError(f"Unknown severity {self.severity}")

    def close(self, at: datetime, evidence: str) -> None:
        if not evidence:
            raise ContinuityError("Closure evidence is required")
        self.closed_at, self.closure_evidence = at, evidence

    def overdue(self, now: datetime) -> bool:
        return self.closed_at is None and now > self.resolution_deadline

    def escalate_to_group(self) -> bool:
        return self.closed_at is None and self.severity in ("HIGH", "CRITICAL")
