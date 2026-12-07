"""Company access grants, revocation and provisioning dry-run.

SRS references: section 3 (roles and access control), section 25 (access revocation).

- Grants are per user, per legal entity, per role, with an expiry.
- Exactly two Group Authority accounts may exist (Group CEO and Managing Director).
- Revocation takes effect immediately and is permanent for that grant record.
- Developer/technical admin roles never carry business authority.
- A dry-run shows what a provisioning change WOULD do and blocks violations first.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Sequence

GROUP_ROLES = ("Group CEO", "Managing Director")
TECHNICAL_ROLES = ("Developer", "System Administrator")
BUSINESS_ROLES = ("Venture CEO", "Department Head", "Finance", "Employee", "Legal Counsel")


class AccessError(ValueError):
    pass


@dataclass
class Grant:
    user: str
    entity: Optional[str]  # None only for Group Authority
    role: str
    granted_by: str
    granted_at: datetime
    expires_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    revoked_by: Optional[str] = None

    def active(self, now: datetime) -> bool:
        if self.revoked_at is not None and self.revoked_at <= now:
            return False
        return self.expires_at is None or now < self.expires_at


def can_access(grants: Iterable[Grant], user: str, entity: str, now: datetime) -> bool:
    for g in grants:
        if g.user != user or not g.active(now):
            continue
        if g.role in GROUP_ROLES:
            return True
        if g.role in TECHNICAL_ROLES:
            continue  # technical admin never reads business records
        if g.entity == entity:
            return True
    return False


def revoke(grant: Grant, by: str, now: datetime) -> None:
    if grant.revoked_at is not None:
        raise AccessError("Grant is already revoked")
    if by == grant.user:
        raise AccessError("You cannot revoke your own access; ask another administrator")
    grant.revoked_at, grant.revoked_by = now, by


def dry_run(existing: Sequence[Grant], proposed: Grant, now: datetime) -> Dict:
    """Return the effect of adding a grant, with blocking violations listed first."""
    blocks: List[str] = []
    warns: List[str] = []
    if proposed.role in GROUP_ROLES:
        holders = {g.user for g in existing if g.role in GROUP_ROLES and g.active(now)}
        role_holders = {g.user for g in existing if g.role == proposed.role and g.active(now)}
        if proposed.user not in holders and len(holders) >= 2:
            blocks.append("Exactly two Group Authority accounts are allowed; both seats are taken")
        if role_holders and proposed.user not in role_holders:
            blocks.append(f"{proposed.role} is already held by {sorted(role_holders)[0]}")
        if proposed.entity is not None:
            warns.append("Group Authority grants are group-wide; the entity value is ignored")
    elif proposed.role in TECHNICAL_ROLES:
        if proposed.entity is not None:
            blocks.append("Technical roles carry no business-entity access")
        if any(g.user == proposed.user and g.role in GROUP_ROLES + BUSINESS_ROLES and g.active(now)
               for g in existing):
            blocks.append("A technical administrator must not also hold a business role")
    elif proposed.role in BUSINESS_ROLES:
        if proposed.entity is None:
            blocks.append("Business roles must be scoped to one legal entity")
        if proposed.granted_by == proposed.user:
            blocks.append("You cannot grant yourself access")
    else:
        blocks.append(f"Unknown role {proposed.role}")
    if proposed.expires_at is not None and proposed.expires_at <= now:
        blocks.append("Expiry is already in the past")
    return {"allowed": not blocks, "blocking": blocks, "warnings": warns,
            "effect": f"{proposed.user} gets {proposed.role} on {proposed.entity or 'all entities'}"}


def expiring_soon(grants: Iterable[Grant], now: datetime, within_days: int = 14) -> List[Grant]:
    out = []
    for g in grants:
        if g.active(now) and g.expires_at is not None and (g.expires_at - now).days <= within_days:
            out.append(g)
    return sorted(out, key=lambda x: x.expires_at)
