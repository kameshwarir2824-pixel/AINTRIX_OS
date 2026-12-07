"""Document governance: retention classes, legal hold, download audit, archival.

SRS references: section 21 (document and data governance).

- Every document has a retention class and a derived earliest-disposal date.
- A legal hold blocks disposal and archival-with-deletion until released.
- Executed agreements and critical financial evidence are never deleted by this engine.
- Every download is recorded (who, when, which version).
- Archival on company closure or ownership change is an export plus controlled freeze.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Dict, List, Optional, Sequence, Tuple

# Provisional placeholders. The retention policy is an open owner decision (SRS section 29, item 11).
RETENTION_YEARS: Dict[str, Optional[int]] = {
    "CORPORATE": None,  # permanent
    "LEGAL": 10,
    "FINANCE": 8,
    "HR": 7,
    "COMPLIANCE": 8,
    "CUSTOMER": 6,
    "VENDOR": 6,
    "OPERATIONS": 3,
    "PRODUCT": 5,
}
NEVER_DELETE = {"EXECUTED_AGREEMENT", "FINANCIAL_EVIDENCE"}


class DocumentError(ValueError):
    pass


@dataclass
class Document:
    doc_id: str
    entity: str
    category: str
    created_on: date
    kind: str = "GENERAL"
    expires_on: Optional[date] = None
    legal_hold: bool = False
    hold_reason: str = ""
    archived: bool = False
    downloads: List[Tuple[str, datetime, str]] = field(default_factory=list)


def _plus_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # 29 Feb
        return d.replace(year=d.year + years, day=28)


def disposal_date(doc: Document) -> Optional[date]:
    """Earliest date the document may be disposed of; None means never."""
    if doc.kind in NEVER_DELETE:
        return None
    years = RETENTION_YEARS.get(doc.category)
    return None if years is None else _plus_years(doc.created_on, years)


def can_dispose(doc: Document, today: date) -> Dict:
    d = disposal_date(doc)
    reasons: List[str] = []
    if doc.legal_hold:
        reasons.append(f"Legal hold: {doc.hold_reason or 'no reason recorded'}")
    if d is None:
        reasons.append("Retained permanently")
    elif today < d:
        reasons.append(f"Retention runs until {d.isoformat()}")
    return {"allowed": not reasons, "reasons": reasons, "earliest_disposal": d}


def place_hold(doc: Document, reason: str, by: str) -> None:
    if not reason or not by:
        raise DocumentError("A legal hold needs a reason and the person placing it")
    doc.legal_hold, doc.hold_reason = True, f"{reason} (placed by {by})"


def release_hold(doc: Document, by: str, approver: str) -> None:
    if by == approver:
        raise DocumentError("Releasing a legal hold needs a second person")
    doc.legal_hold, doc.hold_reason = False, ""


def record_download(doc: Document, user: str, at: datetime, version: str) -> None:
    doc.downloads.append((user, at, version))


def expiring(docs: Sequence[Document], today: date, within_days: int = 60) -> List[Document]:
    out = []
    for d in docs:
        if d.expires_on is not None and 0 <= (d.expires_on - today).days <= within_days:
            out.append(d)
    return sorted(out, key=lambda x: x.expires_on)


def archival_plan(entity: str, docs: Sequence[Document]) -> Dict:
    """Controlled archive for a company that closes or changes ownership. Nothing is deleted."""
    mine = [d for d in docs if d.entity == entity]
    return {
        "entity": entity,
        "export_all": [d.doc_id for d in mine],
        "freeze_for_edit": [d.doc_id for d in mine],
        "keep_under_hold": [d.doc_id for d in mine if d.legal_hold],
        "permanent": [d.doc_id for d in mine if disposal_date(d) is None],
        "deletable_later": [d.doc_id for d in mine if disposal_date(d) is not None and not d.legal_hold],
    }
