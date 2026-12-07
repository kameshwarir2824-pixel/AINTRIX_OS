"""Compliance calendar per legal entity: obligations, reminders, escalation.

SRS references: section 17. The platform must NEVER decide that an entity has no filing
obligation. Applicability comes from a CA/CS/legal professional; until an obligation is
reviewed it is shown as UNVERIFIED and still tracked.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Dict, List, Optional, Sequence

REMINDER_OFFSETS_DAYS = (30, 14, 7, 1)
ESCALATE_AFTER_DAYS = (1, 7, 14)  # overdue days -> escalation steps


class ComplianceError(ValueError):
    pass


@dataclass
class Obligation:
    obligation_id: str
    entity: str
    name: str
    due: date
    owner: str
    required_documents: List[str] = field(default_factory=list)
    external_professional: str = ""
    reviewed_by: str = ""  # CA / CS / legal professional who confirmed applicability
    completed_on: Optional[date] = None
    evidence: str = ""
    reminders_sent: List[int] = field(default_factory=list)

    @property
    def verified(self) -> bool:
        return bool(self.reviewed_by)


def complete(ob: Obligation, on: date, evidence: str) -> None:
    if not evidence:
        raise ComplianceError("Completion evidence is required")
    ob.completed_on, ob.evidence = on, evidence


def status(ob: Obligation, today: date) -> str:
    if ob.completed_on is not None:
        return "COMPLETED"
    if ob.due < today:
        return "OVERDUE"
    return "DUE_SOON" if (ob.due - today).days <= 30 else "UPCOMING"


def reminders_due(obs: Sequence[Obligation], today: date) -> List[Dict]:
    """Reminders that should go out today and have not yet been sent."""
    out = []
    for ob in obs:
        if ob.completed_on is not None or ob.due < today:
            continue
        days = (ob.due - today).days
        # The tightest offset that already applies (smallest offset >= days left). Earlier,
        # looser offsets that were skipped are not sent late.
        applicable = [off for off in sorted(REMINDER_OFFSETS_DAYS) if days <= off]
        if applicable and applicable[0] not in ob.reminders_sent:
            out.append({"obligation_id": ob.obligation_id, "offset": applicable[0], "owner": ob.owner,
                        "days_left": days})
    return out


def escalation_steps(ob: Obligation, today: date) -> int:
    """0 if not overdue; otherwise number of escalation steps reached."""
    if ob.completed_on is not None or ob.due >= today:
        return 0
    late = (today - ob.due).days
    return sum(1 for d in ESCALATE_AFTER_DAYS if late >= d)


def unverified(obs: Sequence[Obligation]) -> List[str]:
    return [o.obligation_id for o in obs if not o.verified]


def entity_summary(obs: Sequence[Obligation], entity: str, today: date) -> Dict:
    mine = [o for o in obs if o.entity == entity]
    s = {"entity": entity, "total": len(mine), "overdue": 0, "due_soon": 0, "completed": 0, "unverified": 0}
    for o in mine:
        st = status(o, today)
        key = {"OVERDUE": "overdue", "DUE_SOON": "due_soon", "COMPLETED": "completed"}.get(st)
        if key:
            s[key] += 1
        if not o.verified:
            s["unverified"] += 1
    s["note"] = ("Applicability of every obligation must be confirmed by a CA/CS/legal professional; "
                 "an empty list does NOT mean no obligations.")
    return s
