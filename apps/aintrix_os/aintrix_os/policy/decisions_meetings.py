"""Decision register, meeting records and action tracking.

SRS references: section 18 (meetings and governance), 18.1 (decision register).
Accountability is lost when decisions are not recorded and followed through, so every
significant decision needs an owner, a review date and traceable outcome.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Dict, List, Optional, Sequence

REQUIRED = ("description", "reason", "decision_maker", "entity", "implementation_owner", "review_date")


class DecisionError(ValueError):
    pass


@dataclass
class ActionItem:
    action_id: str
    owner: str
    deadline: date
    done_on: Optional[date] = None
    description: str = ""


@dataclass
class Decision:
    decision_id: str
    description: str
    reason: str
    decision_maker: str
    entity: str
    approved_on: date
    implementation_owner: str
    review_date: date
    financial_implication: str = ""
    alternatives: List[str] = field(default_factory=list)
    outcome: str = ""
    actions: List[ActionItem] = field(default_factory=list)
    superseded_by: Optional[str] = None
    amendments: List[tuple] = field(default_factory=list)

    def validate(self) -> List[str]:
        problems = [f"Missing {f}" for f in REQUIRED if not getattr(self, f)]
        if self.review_date and self.review_date < self.approved_on:
            problems.append("Review date is before approval date")
        if not self.alternatives:
            problems.append("No alternatives recorded")
        return problems


def amend(decision: Decision, field_name: str, new_value, by: str, at: datetime) -> None:
    """Decisions are not edited silently. Any change is recorded with who and when."""
    if field_name in ("decision_id", "approved_on", "amendments"):
        raise DecisionError(f"{field_name} cannot be changed")
    if not by:
        raise DecisionError("Amendment needs a person")
    decision.amendments.append((field_name, getattr(decision, field_name), new_value, by, at))
    setattr(decision, field_name, new_value)


def overdue_actions(decisions: Sequence[Decision], today: date) -> List[Dict]:
    return [{"decision_id": d.decision_id, "action_id": a.action_id, "owner": a.owner,
             "days_late": (today - a.deadline).days}
            for d in decisions for a in d.actions if a.done_on is None and a.deadline < today]


def due_for_review(decisions: Sequence[Decision], today: date) -> List[str]:
    return [d.decision_id for d in decisions if d.superseded_by is None and d.review_date <= today and not d.outcome]


def unfollowed_decisions(decisions: Sequence[Decision]) -> List[str]:
    """Decisions with no action items at all: agreed, but nobody is doing anything."""
    return [d.decision_id for d in decisions if not d.actions and d.superseded_by is None]


@dataclass
class Meeting:
    meeting_id: str
    kind: str
    scheduled: datetime
    agenda: List[str]
    participants: List[str]
    minutes: str = ""
    decisions: List[str] = field(default_factory=list)
    approved_by: Optional[str] = None

    def approve_minutes(self, by: str, recorded_by: str) -> None:
        if not self.minutes:
            raise DecisionError("Cannot approve empty minutes")
        if by == recorded_by:
            raise DecisionError("Minutes must be approved by someone other than the recorder")
        if by not in self.participants:
            raise DecisionError("Only a participant can approve minutes")
        self.approved_by = by


def action_dashboard(decisions: Sequence[Decision], today: date) -> Dict:
    total = [a for d in decisions for a in d.actions]
    done = [a for a in total if a.done_on is not None]
    late = overdue_actions(decisions, today)
    return {"total": len(total), "completed": len(done), "overdue": len(late),
            "completion_pct": round(len(done) * 100 / len(total), 1) if total else None}
