"""Excel/CSV workbook import controls: fingerprinting, duplicates, template checks, reconciliation.

SRS references: section 7.2 (Excel integration), acceptance test 8 (duplicates and invalid records).

Excel is an input format only. PostgreSQL/MariaDB holds the controlled records, so every
workbook gets a submission record (who, when, period, approval state) and nothing is
auto-approved.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

REQUIRED_COLUMNS = ("date", "amount", "currency", "category", "counterparty", "description", "reference")
FORMULA_PREFIXES = ("=", "+", "-", "@")


class ImportControlError(ValueError):
    pass


def check_columns(header: Sequence[str], required: Sequence[str] = REQUIRED_COLUMNS) -> List[str]:
    got = [h.strip().lower() for h in header]
    problems = [f"Missing required column: {c}" for c in required if c not in got]
    dupes = {h for h in got if got.count(h) > 1}
    problems += [f"Duplicate column: {d}" for d in sorted(dupes)]
    return problems


def workbook_fingerprint(entity: str, period_start: date, period_end: date, rows: Sequence[Dict]) -> str:
    """Stable SHA-256 of an import's content, independent of row order and file name."""
    canon = sorted(json.dumps({k: str(v) for k, v in sorted(r.items())}, sort_keys=True) for r in rows)
    payload = json.dumps({"entity": entity, "from": period_start.isoformat(), "to": period_end.isoformat(),
                          "rows": canon}, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def row_key(row: Dict) -> Tuple:
    """Natural key used for duplicate detection: reference first, else date+amount+counterparty."""
    ref = str(row.get("reference", "")).strip().lower()
    if ref:
        return ("ref", ref)
    return ("fields", str(row.get("date")), str(row.get("amount")), str(row.get("counterparty", "")).strip().lower())


def find_duplicates(rows: Sequence[Dict], existing_keys: Iterable[Tuple] = ()) -> Dict[str, List[int]]:
    """Return duplicates inside the file and rows already present in the controlled records (1-based rows)."""
    seen: Dict[Tuple, int] = {}
    in_file: List[int] = []
    existing = set(existing_keys)
    already: List[int] = []
    for i, r in enumerate(rows, start=1):
        k = row_key(r)
        if k in seen:
            in_file.append(i)
        else:
            seen[k] = i
        if k in existing:
            already.append(i)
    return {"duplicate_in_file": in_file, "already_imported": already}


def validate_row(row: Dict, period_start: date, period_end: date, currency: str,
                 categories: Optional[Iterable[str]] = None) -> List[str]:
    errs: List[str] = []
    try:
        d = row["date"] if isinstance(row["date"], date) else datetime.strptime(str(row["date"]), "%Y-%m-%d").date()
        if not (period_start <= d <= period_end):
            errs.append(f"Date {d} is outside the declared period")
    except (KeyError, ValueError):
        errs.append("Invalid or missing date (expected YYYY-MM-DD)")
    try:
        amt = Decimal(str(row.get("amount")))
        if amt == 0:
            errs.append("Amount cannot be zero")
    except (InvalidOperation, TypeError):
        errs.append("Amount is not a number")
    if str(row.get("currency", "")).upper() != currency.upper():
        errs.append(f"Currency must be {currency.upper()}")
    if categories is not None and row.get("category") not in set(categories):
        errs.append(f"Unknown category {row.get('category')!r}")
    for col in ("counterparty", "description"):
        v = str(row.get(col, ""))
        if v.startswith(FORMULA_PREFIXES):
            errs.append(f"{col} starts with a formula character; it would be neutralised on export")
    return errs


def sanitize_cell(value) -> str:
    """Neutralise spreadsheet formula injection by prefixing a quote."""
    s = "" if value is None else str(value)
    return "'" + s if s.startswith(FORMULA_PREFIXES) else s


@dataclass
class Submission:
    """Record kept for every uploaded workbook. Excel is never the approval mechanism."""

    entity: str
    submitted_by: str
    submitted_at: datetime
    period_start: date
    period_end: date
    fingerprint: str
    status: str = "SUBMITTED"  # SUBMITTED -> VALIDATED -> APPROVED / REJECTED
    reviewed_by: Optional[str] = None
    history: List[Tuple[str, str, datetime]] = field(default_factory=list)

    def transition(self, new_status: str, actor: str, at: datetime) -> None:
        allowed = {"SUBMITTED": {"VALIDATED", "REJECTED"}, "VALIDATED": {"APPROVED", "REJECTED"}}
        if new_status not in allowed.get(self.status, set()):
            raise ImportControlError(f"Cannot move from {self.status} to {new_status}")
        if new_status == "APPROVED" and actor == self.submitted_by:
            raise ImportControlError("The submitter cannot approve their own workbook")
        self.history.append((self.status, new_status, at))
        self.status = new_status
        if new_status in ("APPROVED", "REJECTED"):
            self.reviewed_by = actor


def periods_overlap(a: Submission, b: Submission) -> bool:
    return a.entity == b.entity and a.period_start <= b.period_end and b.period_start <= a.period_end


def reconciliation_report(rows: Sequence[Dict], ledger_total: Decimal, tolerance: Decimal = Decimal("0.01")) -> Dict:
    """Compare the workbook total with the ledger total for the same entity and period."""
    total = sum((Decimal(str(r["amount"])) for r in rows), Decimal("0"))
    diff = total - Decimal(str(ledger_total))
    return {"workbook_total": total, "ledger_total": Decimal(str(ledger_total)), "difference": diff,
            "reconciled": abs(diff) <= tolerance}
