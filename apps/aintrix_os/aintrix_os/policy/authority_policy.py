"""Delegation of Authority (DoA) matrix and joint-approval engine.

SRS references: section 7.5 (joint approval), section 19 (delegation of authority).

Rules enforced:
- Different thresholds per transaction category and per legal entity.
- Both Group Authority accounts (Group CEO and Managing Director) must approve
  at or above the joint-approval threshold.
- A requester can never approve their own request.
- One person can never fill both joint-approval slots.
- A delegation never covers a joint-approval slot unless the rule explicitly
  allows delegation (SRS: delegation only "where legally permitted").
- Delayed approvals escalate after a configurable number of hours.
- Operational approval, financial approval and legal signing are separate duties.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Iterable, List, Optional, Sequence

GROUP_AUTHORITY_ROLES = ("Group CEO", "Managing Director")
DUTIES = ("operational", "financial", "legal_signing")


def _dec(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


@dataclass(frozen=True)
class ThresholdRule:
    """One row of the DoA matrix. None means 'any' for entity/category."""

    joint_threshold: Decimal
    entity: Optional[str] = None
    category: Optional[str] = None
    single_approver_limit: Optional[Decimal] = None
    allow_delegation_on_joint: bool = False
    escalation_hours: int = 48

    def specificity(self) -> int:
        return (2 if self.entity else 0) + (1 if self.category else 0)

    def matches(self, entity: str, category: str) -> bool:
        return (self.entity in (None, entity)) and (self.category in (None, category))


@dataclass(frozen=True)
class Delegation:
    """A time-boxed delegation from one approver to another for one duty."""

    delegator: str
    delegate: str
    duty: str
    valid_from: datetime
    valid_until: datetime
    max_amount: Optional[Decimal] = None
    entity: Optional[str] = None
    revoked: bool = False

    def covers(self, when: datetime, amount: Decimal, entity: str, duty: str) -> bool:
        if self.revoked or duty != self.duty:
            return False
        if not (self.valid_from <= when <= self.valid_until):
            return False
        if self.entity not in (None, entity):
            return False
        if self.max_amount is not None and amount > self.max_amount:
            return False
        return True


@dataclass
class ApprovalRequest:
    request_id: str
    entity: str
    category: str
    amount: Decimal
    requester: str
    created_at: datetime
    duty: str = "financial"


@dataclass(frozen=True)
class ApprovalAction:
    approver: str
    role: Optional[str]  # "Group CEO", "Managing Director" or None
    decision: str  # "APPROVE" or "REJECT"
    at: datetime
    on_behalf_of: Optional[str] = None
    reason: str = ""


@dataclass
class PolicyDecision:
    status: str  # PENDING, APPROVED, REJECTED, ESCALATE
    joint_required: bool
    threshold: Decimal
    missing_roles: List[str] = field(default_factory=list)
    reasons: List[str] = field(default_factory=list)
    escalate: bool = False
    rule: Optional[ThresholdRule] = None


class PolicyError(ValueError):
    """Raised for structurally invalid input (not for a denied approval)."""


def pick_rule(rules: Sequence[ThresholdRule], entity: str, category: str) -> ThresholdRule:
    """Most specific matching rule wins (entity+category > entity > category > default)."""
    matching = [r for r in rules if r.matches(entity, category)]
    if not matching:
        raise PolicyError(f"No DoA rule covers entity={entity!r} category={category!r}")
    return max(matching, key=lambda r: r.specificity())


def requires_joint_approval(rule: ThresholdRule, amount: Decimal) -> bool:
    return _dec(amount) >= rule.joint_threshold


def _effective_role(action: ApprovalAction, delegations: Iterable[Delegation], req: ApprovalRequest,
                    rule: ThresholdRule) -> Optional[str]:
    """Resolve which Group Authority role an action counts for, honouring delegation rules."""
    if action.role in GROUP_AUTHORITY_ROLES and not action.on_behalf_of:
        return action.role
    if action.on_behalf_of:
        if not rule.allow_delegation_on_joint and requires_joint_approval(rule, req.amount):
            return None
        for d in delegations:
            if d.delegate == action.approver and d.delegator == action.on_behalf_of and d.covers(
                action.at, req.amount, req.entity, req.duty
            ):
                return action.role if action.role in GROUP_AUTHORITY_ROLES else None
    return None


def evaluate(
    request: ApprovalRequest,
    rules: Sequence[ThresholdRule],
    actions: Sequence[ApprovalAction],
    delegations: Sequence[Delegation] = (),
    now: Optional[datetime] = None,
) -> PolicyDecision:
    """Evaluate a request against the DoA matrix and the approval actions so far."""
    now = now or datetime.utcnow()
    amount = _dec(request.amount)
    if amount <= 0:
        raise PolicyError("Amount must be positive")
    if request.duty not in DUTIES:
        raise PolicyError(f"Unknown duty {request.duty!r}")

    rule = pick_rule(rules, request.entity, request.category)
    joint = requires_joint_approval(rule, amount)
    decision = PolicyDecision(status="PENDING", joint_required=joint, threshold=rule.joint_threshold, rule=rule)

    valid_approvals: Dict[str, ApprovalAction] = {}
    for act in sorted(actions, key=lambda a: a.at):
        who = act.on_behalf_of or act.approver
        if act.decision == "REJECT":
            decision.status = "REJECTED"
            decision.reasons.append(f"Rejected by {act.approver}: {act.reason or 'no reason given'}")
            return decision
        if act.decision != "APPROVE":
            raise PolicyError(f"Unknown decision {act.decision!r}")
        if request.requester in (act.approver, who):
            decision.reasons.append(f"Requester {request.requester} cannot approve their own request")
            continue
        role = _effective_role(act, delegations, request, rule)
        if joint:
            if role is None:
                decision.reasons.append(f"{act.approver} is not an eligible Group Authority approver for this amount")
                continue
            if role in valid_approvals:
                decision.reasons.append(f"{role} slot already filled; duplicate approval by {act.approver} ignored")
                continue
            if any(v.approver == act.approver or (v.on_behalf_of or v.approver) == who
                   for v in valid_approvals.values()):
                decision.reasons.append(f"{act.approver} cannot fill both joint-approval slots")
                continue
            valid_approvals[role] = act
        else:
            limit = rule.single_approver_limit
            if limit is not None and amount > limit:
                decision.reasons.append(f"{act.approver} exceeds single-approver limit {limit}")
                continue
            valid_approvals[act.approver] = act

    if joint:
        decision.missing_roles = [r for r in GROUP_AUTHORITY_ROLES if r not in valid_approvals]
        if not decision.missing_roles:
            decision.status = "APPROVED"
    elif valid_approvals:
        decision.status = "APPROVED"

    if decision.status == "PENDING":
        age = now - request.created_at
        if age >= timedelta(hours=rule.escalation_hours):
            decision.escalate = True
            decision.status = "ESCALATE"
            decision.reasons.append(f"Pending for {int(age.total_seconds() // 3600)}h, past {rule.escalation_hours}h limit")
    return decision


def separation_of_duties_violations(assignments: Dict[str, Iterable[str]]) -> List[str]:
    """Return people who hold both operational approval and legal signing (or financial and signing).

    assignments maps duty -> iterable of user ids.
    """
    out: List[str] = []
    ops = set(assignments.get("operational", ()))
    fin = set(assignments.get("financial", ()))
    sign = set(assignments.get("legal_signing", ()))
    for user in sorted((ops | fin) & sign):
        out.append(f"{user} holds both an approval duty and legal signing")
    return out
