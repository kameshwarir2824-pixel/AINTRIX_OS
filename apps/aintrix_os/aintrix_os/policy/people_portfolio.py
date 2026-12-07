"""HR (recruitment, onboarding, reviews, sensitive-data policy) and product portfolio comparison.

SRS references: sections 15 and 16. Sensitive HR fields are restricted by role; the exact
policy is an open owner decision, so the defaults below are PROVISIONAL and deny by default.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Sequence

HIRING_STAGES = ("APPLIED", "SCREENED", "INTERVIEW", "OFFER", "ACCEPTED", "JOINED", "REJECTED", "WITHDRAWN")
_FORWARD = {"APPLIED": {"SCREENED", "REJECTED", "WITHDRAWN"}, "SCREENED": {"INTERVIEW", "REJECTED", "WITHDRAWN"},
            "INTERVIEW": {"OFFER", "REJECTED", "WITHDRAWN"}, "OFFER": {"ACCEPTED", "REJECTED", "WITHDRAWN"},
            "ACCEPTED": {"JOINED", "WITHDRAWN"}, "JOINED": set(), "REJECTED": set(), "WITHDRAWN": set()}
ONBOARDING = ("Signed offer letter", "Identity verified", "Bank details collected", "Equipment issued",
              "Accounts created", "Policies acknowledged", "Manager introduction")

SENSITIVE_FIELDS = {"compensation": {"HR Manager", "Group CEO", "Managing Director"},
                    "performance_review": {"HR Manager", "Reporting Manager", "Group CEO", "Managing Director"},
                    "personal_id": {"HR Manager"},
                    "interview_notes": {"HR Manager", "Hiring Manager"}}


class PeopleError(ValueError):
    pass


def can_view(field_name: str, roles: Sequence[str], same_entity: bool, is_self: bool = False) -> bool:
    """Deny by default. Employees may see their own compensation; nobody sees another entity's HR data."""
    if field_name not in SENSITIVE_FIELDS:
        return same_entity
    if is_self and field_name in ("compensation", "performance_review"):
        return True
    if "Group CEO" in roles or "Managing Director" in roles:
        return True
    return same_entity and bool(SENSITIVE_FIELDS[field_name] & set(roles))


@dataclass
class Candidate:
    candidate_id: str
    entity: str
    role: str
    stage: str = "APPLIED"
    history: List[tuple] = field(default_factory=list)
    offer_approved_by: str = ""


def move_candidate(c: Candidate, stage: str, actor: str, on: date) -> None:
    if stage not in _FORWARD.get(c.stage, set()):
        raise PeopleError(f"Cannot move candidate from {c.stage} to {stage}")
    if stage == "OFFER" and not c.offer_approved_by:
        raise PeopleError("An offer needs an approver recorded first")
    if stage == "OFFER" and c.offer_approved_by == actor:
        raise PeopleError("The approver cannot be the person making the move without a second check")
    c.history.append((c.stage, stage, actor, on))
    c.stage = stage


def hiring_funnel(cands: Sequence[Candidate]) -> Dict[str, int]:
    order = ["APPLIED", "SCREENED", "INTERVIEW", "OFFER", "ACCEPTED", "JOINED"]
    out = {s: 0 for s in order}
    for c in cands:
        seen = {c.stage} | {h[0] for h in c.history} | {h[1] for h in c.history}
        idx = max((order.index(s) for s in seen if s in order), default=0)
        for s in order[: idx + 1]:
            out[s] += 1
    return out


def onboarding_status(done: Sequence[str]) -> Dict:
    missing = [t for t in ONBOARDING if t not in done]
    return {"complete": not missing, "missing": missing, "percent": round((len(ONBOARDING) - len(missing)) * 100 / len(ONBOARDING))}


@dataclass
class Review:
    employee: str
    reviewer: str
    period: str
    rating: int  # 1-5
    submitted_on: date
    acknowledged_by_employee: bool = False


def validate_review(r: Review) -> List[str]:
    p = []
    if r.employee == r.reviewer:
        p.append("Reviewer cannot be the employee")
    if not 1 <= r.rating <= 5:
        p.append("Rating must be 1-5")
    return p


@dataclass
class Product:
    product_id: str
    entity: str
    name: str
    budget: Decimal
    spent: Decimal
    milestones_done: int
    milestones_total: int
    revenue_target: Decimal
    revenue_actual: Decimal
    validated_customers: int = 0
    launch_date: Optional[date] = None


def portfolio_compare(products: Sequence[Product], today: date) -> List[Dict]:
    """Side-by-side progress, spend and return. Revenue shown here is ACTUAL cash/invoiced only."""
    rows = []
    for p in products:
        progress = (p.milestones_done * 100 / p.milestones_total) if p.milestones_total else 0
        spend_pct = (p.spent * 100 / p.budget) if p.budget else None
        flags = []
        if spend_pct is not None and progress and spend_pct > progress + 20:
            flags.append("Spend is running ahead of progress")
        if p.launch_date and p.launch_date < today and progress < 100:
            flags.append("Launch date passed before milestones complete")
        if p.validated_customers == 0:
            flags.append("No customer validation yet")
        rows.append({"product_id": p.product_id, "entity": p.entity, "progress_pct": round(progress, 1),
                     "spend_pct": None if spend_pct is None else round(float(spend_pct), 1),
                     "revenue_vs_target_pct": (round(float(p.revenue_actual * 100 / p.revenue_target), 1)
                                              if p.revenue_target else None), "flags": flags})
    return sorted(rows, key=lambda r: -len(r["flags"]))
