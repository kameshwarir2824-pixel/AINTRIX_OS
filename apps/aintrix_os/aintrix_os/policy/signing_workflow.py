"""Ordered signing workflow, provider retry policy and failure dashboard.

SRS references: section 10 (digital signing). The provider adapter (eMudhra or a mock) stays
behind a small interface; this module decides WHAT may happen next, the adapter does the call.

- Signers sign in a fixed order; a later signer cannot sign before earlier ones.
- A signer cannot sign for someone else.
- A signing method (e-sign, DSC, physical, witnessed, stamped, registered) is recorded per signer.
- Provider failures retry with exponential backoff up to a limit, then become MANUAL_REVIEW.
- The document hash is frozen when signing starts; any mismatch blocks completion.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Sequence

METHODS = ("ESIGN", "DSC", "PHYSICAL", "WITNESSED", "STAMPED", "REGISTERED")
STATES = ("PENDING", "SIGNED", "DECLINED", "FAILED")


class SigningError(ValueError):
    pass


@dataclass
class Signer:
    user: str
    order: int
    method: str = "ESIGN"
    state: str = "PENDING"
    signed_at: Optional[datetime] = None
    provider_txn_id: str = ""


@dataclass
class RetryPolicy:
    max_attempts: int = 5
    base_delay_seconds: int = 60
    max_delay_seconds: int = 3600

    def delay(self, attempt: int) -> int:
        return min(self.base_delay_seconds * (2 ** max(attempt - 1, 0)), self.max_delay_seconds)


@dataclass
class SigningRequest:
    agreement_id: str
    document_hash: str
    signers: List[Signer]
    status: str = "DRAFT"  # DRAFT -> IN_PROGRESS -> COMPLETED / CANCELLED / MANUAL_REVIEW
    attempts: int = 0
    next_retry_at: Optional[datetime] = None
    failures: List[Dict] = field(default_factory=list)

    def start(self) -> None:
        orders = [s.order for s in self.signers]
        if not self.signers:
            raise SigningError("At least one signer is required")
        if len(set(orders)) != len(orders):
            raise SigningError("Signer order must be unique")
        if {s.user for s in self.signers}.__len__() != len(self.signers):
            raise SigningError("A person cannot be listed twice")
        for s in self.signers:
            if s.method not in METHODS:
                raise SigningError(f"Unknown signing method {s.method}")
        if not self.document_hash:
            raise SigningError("Document hash must be frozen before signing starts")
        self.status = "IN_PROGRESS"

    def next_signer(self) -> Optional[Signer]:
        for s in sorted(self.signers, key=lambda x: x.order):
            if s.state == "PENDING":
                return s
            if s.state in ("DECLINED", "FAILED"):
                return None
        return None

    def sign(self, user: str, presented_hash: str, at: datetime, provider_txn_id: str = "",
             acting_user: Optional[str] = None) -> Signer:
        if self.status != "IN_PROGRESS":
            raise SigningError(f"Request is {self.status}, not accepting signatures")
        if acting_user is not None and acting_user != user:
            raise SigningError("A signer cannot sign on behalf of someone else")
        if presented_hash != self.document_hash:
            raise SigningError("Document changed after signing started; hash mismatch")
        nxt = self.next_signer()
        if nxt is None or nxt.user != user:
            raise SigningError(f"It is not {user}'s turn to sign")
        nxt.state, nxt.signed_at, nxt.provider_txn_id = "SIGNED", at, provider_txn_id
        if all(s.state == "SIGNED" for s in self.signers):
            self.status = "COMPLETED"
        return nxt

    def decline(self, user: str, reason: str, at: datetime) -> None:
        s = next((x for x in self.signers if x.user == user), None)
        if s is None or s.state != "PENDING":
            raise SigningError("Only a pending signer can decline")
        s.state = "DECLINED"
        self.failures.append({"kind": "DECLINED", "user": user, "reason": reason, "at": at})
        self.status = "CANCELLED"

    def record_provider_failure(self, error: str, at: datetime, policy: RetryPolicy = RetryPolicy()) -> Dict:
        self.attempts += 1
        self.failures.append({"kind": "PROVIDER", "error": error, "at": at, "attempt": self.attempts})
        if self.attempts >= policy.max_attempts:
            self.status, self.next_retry_at = "MANUAL_REVIEW", None
            return {"action": "MANUAL_REVIEW", "attempts": self.attempts}
        self.next_retry_at = at + timedelta(seconds=policy.delay(self.attempts))
        return {"action": "RETRY", "attempts": self.attempts, "retry_at": self.next_retry_at}

    def record_provider_success(self) -> None:
        self.attempts, self.next_retry_at = 0, None

    def due_for_retry(self, now: datetime) -> bool:
        return self.status == "IN_PROGRESS" and self.next_retry_at is not None and now >= self.next_retry_at


def failure_dashboard(requests: Sequence[SigningRequest], now: datetime, stuck_after_hours: int = 72) -> Dict:
    """Summary for the retry/failure dashboard."""
    out = {"manual_review": [], "retrying": [], "declined": [], "waiting_too_long": [], "completed": 0}
    for r in requests:
        if r.status == "COMPLETED":
            out["completed"] += 1
        elif r.status == "MANUAL_REVIEW":
            out["manual_review"].append(r.agreement_id)
        elif r.status == "CANCELLED":
            out["declined"].append(r.agreement_id)
        elif r.status == "IN_PROGRESS":
            if r.next_retry_at is not None:
                out["retrying"].append(r.agreement_id)
            last = max((s.signed_at for s in r.signers if s.signed_at), default=None)
            if last is not None and now - last > timedelta(hours=stuck_after_hours):
                out["waiting_too_long"].append(r.agreement_id)
    return out
