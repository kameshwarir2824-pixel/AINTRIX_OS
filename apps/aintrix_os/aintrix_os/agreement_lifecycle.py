"""Agreement lifecycle, legal counsel review, obligations, renewal calendar, lineage, and signing integration.

Governs Phase 7 agreements requirements (SRS §9.1 and V2 Module 09):
- SRS-CLAUSE-0272-A01: Professional legal counsel review requirement.
- SRS-CLAUSE-0272-A02: Invariant that internal template approval does not replace professional legal review.
- EXEC-12-001: Agreement review reporting.
- EXEC-12-002: Agreement obligations tracking and status lifecycle.
- EXEC-12-003: Agreement renewal calendar with notice period alerts.
- EXEC-12-004: Revision lineage DAG verification and unbroken history.
- EXEC-12-005: Private-file storage and SHA-256 integrity verification.
- EXEC-12-006: Comprehensive auditable review history.
- EXEC-12-007: Authorized exports (CSV/XLSX) with formula-injection protection.
- EXEC-12-008: Approval-ready integration interfaces for signing and execution.
"""

from datetime import date
from hashlib import sha256
import io
import json
from pathlib import PurePosixPath
from typing import Any, Dict, List, Optional, Tuple

import frappe
from frappe import _
from frappe.utils import add_days, getdate, now, today

LAB_SITE = "aintrix-phase2-workflow.localhost"
AUTHORIZED_EXPORT_ROLES = {"Administrator", "Group CEO", "Managing Director"}

SYNTHETIC_LEGAL_REVIEW_CONTAINMENT = True
LEGAL_REVIEW_SAFETY_NOTICE = (
    "Agreement legal reviews, waivers, and approvals in this module represent synthetic governance "
    "simulations for development and testing. They do not constitute formal legal advice or binding "
    "legal agreements. External legal execution, public distributions, and fund releases are disabled."
)

VALID_LEGAL_DECISIONS = {
    "Approved by Legal Counsel",
    "Changes Requested",
    "Waived by Board",
}

VALID_OBLIGATION_STATUSES = {
    "Pending",
    "Fulfilled",
    "Breached",
    "Waived",
}

VALID_OBLIGATION_TYPES = {
    "Deliverable",
    "Payment Milestone",
    "Reporting",
    "Confidentiality",
    "Statutory Filing",
    "Indemnity",
}


def sanitize_csv_cell(value: Any) -> str:
    """Neutralize formula injection triggers (=, +, -, @) in exported cells."""
    if value is None:
        return ""
    val_str = str(value)
    if val_str and val_str[0] in ("=", "+", "-", "@"):
        return "'" + val_str
    return val_str


def require_lab_admin_or_group_authority():
    """Ensure caller has administrative or Group Authority governance rights."""
    if frappe.local.site != LAB_SITE:
        frappe.throw(_("Agreement governance is restricted to the disposable lab."), frappe.PermissionError)
    user = frappe.session.user
    if user == "Administrator":
        return
    roles = set(frappe.get_roles(user))
    if not roles.intersection(AUTHORIZED_EXPORT_ROLES):
        frappe.throw(_("Access denied. Agreement governance requires administrative or Group Authority roles."), frappe.PermissionError)


# -------------------------------------------------------------------------
# 1. Legal Counsel Review & Invariant Enforcement (0272-A01, 0272-A02, EXEC-12-006)
# -------------------------------------------------------------------------

@frappe.whitelist()
def record_legal_counsel_review(
    agreement_name: str,
    legal_counsel: str,
    decision: str,
    notes: str,
) -> Dict[str, Any]:
    """Records an immutable legal counsel review entry on an agreement.

    SRS §9.1: Legal counsel must review documents when necessary.
    """
    require_lab_admin_or_group_authority()
    if not agreement_name or not frappe.db.exists("Aintrix Agreement", agreement_name):
        frappe.throw(_("Agreement {0} not found.").format(agreement_name), frappe.DoesNotExistError)

    if not legal_counsel or not legal_counsel.endswith("@example.invalid"):
        frappe.throw(_("Select a valid synthetic legal counsel account (@example.invalid)."))

    if decision not in VALID_LEGAL_DECISIONS:
        frappe.throw(_("Invalid legal review decision. Authorized decisions: {0}").format(", ".join(VALID_LEGAL_DECISIONS)))

    notes_clean = (notes or "").strip()
    if not notes_clean:
        frappe.throw(_("Legal review notes are mandatory when logging legal counsel review."))

    agreement = frappe.get_doc("Aintrix Agreement", agreement_name)
    if agreement.agreement_status != "Draft":
        frappe.throw(_("Legal counsel review can only be recorded on Draft agreements."))

    # Construct review history entry
    timestamp = now()
    signature_payload = f"{agreement.name}:{legal_counsel}:{decision}:{timestamp}:{notes_clean}"
    signature_hash = sha256(signature_payload.encode()).hexdigest()

    history_json = getattr(agreement, "legal_review_history", None) or "[]"
    try:
        history = json.loads(history_json)
    except Exception:
        history = []

    review_entry = {
        "review_id": f"REV-{len(history) + 1}",
        "legal_counsel": legal_counsel,
        "decision": decision,
        "notes": notes_clean,
        "timestamp": timestamp,
        "signature_sha256": signature_hash,
    }
    history.append(review_entry)

    agreement.legal_counsel = legal_counsel
    agreement.legal_review_status = decision
    agreement.legal_review_notes = notes_clean
    agreement.legal_review_date = today()
    agreement.legal_review_history = json.dumps(history)
    agreement.save()

    return {
        "status": "success",
        "agreement": agreement.name,
        "decision": decision,
        "review_entry": review_entry,
        "total_reviews": len(history),
    }


def validate_legal_review_prerequisites(agreement_name: str) -> Tuple[bool, str]:
    """Validates whether an agreement satisfies legal counsel review prerequisites.

    SRS §9.1: Internal template approval does not replace professional legal review.
    """
    agreement = frappe.get_doc("Aintrix Agreement", agreement_name)
    requires_legal = getattr(agreement, "requires_legal_review", 0)
    legal_status = getattr(agreement, "legal_review_status", "Not Required")

    if not requires_legal:
        return True, "Legal review not required."

    # If legal review is required, template approval alone is NOT sufficient
    if getattr(agreement, "is_template", 0) and agreement.template_status == "Approved":
        # Internal template approval must not bypass qualified legal review
        if legal_status not in {"Approved by Legal Counsel", "Waived by Board"}:
            return False, "Internal template approval does not replace professional legal review. Professional legal counsel sign-off is required."

    if legal_status not in {"Approved by Legal Counsel", "Waived by Board"}:
        return False, f"Legal review status is '{legal_status}'. Must be 'Approved by Legal Counsel' or 'Waived by Board'."

    return True, "Legal review verified."


# -------------------------------------------------------------------------
# 2. Agreement Review Reporting (EXEC-12-001)
# -------------------------------------------------------------------------

@frappe.whitelist()
def get_agreement_review_report(company: Optional[str] = None) -> Dict[str, Any]:
    """Returns aggregated review queue metrics across all agreements."""
    require_lab_admin_or_group_authority()

    filters: Dict[str, Any] = {}
    if company:
        filters["company"] = company

    agreements = frappe.get_all(
        "Aintrix Agreement",
        filters=filters,
        fields=[
            "name",
            "title",
            "company",
            "category",
            "agreement_type",
            "agreement_status",
            "review_status",
            "requires_legal_review",
            "legal_review_status",
            "legal_counsel",
            "legal_review_date",
            "responsible_owner",
            "counterparty",
            "effective_date",
            "expiry_date",
            "renewal_date",
        ],
        order_by="creation desc",
    )

    total_agreements = len(agreements)
    pending_internal = sum(1 for a in agreements if a.review_status == "Pending")
    reviewed_internal = sum(1 for a in agreements if a.review_status == "Reviewed")

    legal_required = sum(1 for a in agreements if getattr(a, "requires_legal_review", 0))
    legal_pending = sum(1 for a in agreements if getattr(a, "requires_legal_review", 0) and getattr(a, "legal_review_status", "") == "Pending")
    legal_approved = sum(1 for a in agreements if getattr(a, "legal_review_status", "") == "Approved by Legal Counsel")
    legal_changes_req = sum(1 for a in agreements if getattr(a, "legal_review_status", "") == "Changes Requested")
    legal_waived = sum(1 for a in agreements if getattr(a, "legal_review_status", "") == "Waived by Board")

    by_company: Dict[str, int] = {}
    by_category: Dict[str, int] = {}
    for a in agreements:
        by_company[a.company] = by_company.get(a.company, 0) + 1
        cat = a.category or "Uncategorized"
        by_category[cat] = by_category.get(cat, 0) + 1

    return {
        "total_agreements": total_agreements,
        "internal_review_metrics": {
            "pending": pending_internal,
            "reviewed": reviewed_internal,
        },
        "legal_review_metrics": {
            "required": legal_required,
            "pending": legal_pending,
            "approved": legal_approved,
            "changes_requested": legal_changes_req,
            "waived": legal_waived,
        },
        "breakdown": {
            "by_company": by_company,
            "by_category": by_category,
        },
        "agreements": agreements,
    }


# -------------------------------------------------------------------------
# 3. Contractual Obligations Management (EXEC-12-002)
# -------------------------------------------------------------------------

@frappe.whitelist()
def record_agreement_obligation(
    agreement_name: str,
    title: str,
    category: str,
    responsible_owner: str,
    due_date: str,
    obligation_type: str = "Deliverable",
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Records an enforceable compliance obligation linked to an agreement."""
    require_lab_admin_or_group_authority()
    if not frappe.db.exists("Aintrix Agreement", agreement_name):
        frappe.throw(_("Agreement {0} does not exist.").format(agreement_name), frappe.DoesNotExistError)

    agreement = frappe.get_doc("Aintrix Agreement", agreement_name)

    if not title or not title.strip():
        frappe.throw(_("Obligation title is required."))

    if not responsible_owner or not responsible_owner.endswith("@example.invalid"):
        frappe.throw(_("Select a valid synthetic responsible owner (@example.invalid)."))

    if obligation_type not in VALID_OBLIGATION_TYPES:
        frappe.throw(_("Invalid obligation type. Allowed types: {0}").format(", ".join(VALID_OBLIGATION_TYPES)))

    parsed_due_date = getdate(due_date)
    effective = getdate(agreement.effective_date)
    if parsed_due_date < effective:
        frappe.throw(_("Obligation due date cannot precede agreement effective date ({0}).").format(effective))

    # Persist in Aintrix Compliance Obligation
    formatted_notes = f"[Agreement: {agreement.name} | Type: {obligation_type}] {notes or ''}".strip()
    obligation_doc = frappe.get_doc({
        "doctype": "Aintrix Compliance Obligation",
        "title": title.strip(),
        "company": agreement.company,
        "category": category or "Legal Contractual",
        "responsible_owner": responsible_owner,
        "due_date": due_date,
        "status": "Pending",
        "notes": formatted_notes,
    }).insert()

    # Update summary reference on agreement
    existing_summary = getattr(agreement, "obligations_summary", "") or ""
    agreement.obligations_summary = f"{existing_summary}\n• {title} ({obligation_type}) due {due_date}".strip()
    agreement.save()

    return {
        "status": "created",
        "obligation_name": obligation_doc.name,
        "agreement": agreement.name,
        "title": title,
        "due_date": due_date,
    }


@frappe.whitelist()
def get_agreement_obligations(
    agreement_name: Optional[str] = None,
    company: Optional[str] = None,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Retrieves contractual obligations matching filters."""
    require_lab_admin_or_group_authority()

    filters: Dict[str, Any] = {}
    if company:
        filters["company"] = company
    if status:
        filters["status"] = status

    obligations = frappe.get_all(
        "Aintrix Compliance Obligation",
        filters=filters,
        fields=["name", "title", "company", "category", "responsible_owner", "due_date", "status", "notes"],
        order_by="due_date asc",
    )

    today_dt = getdate(today())
    results = []
    for ob in obligations:
        if agreement_name and f"[Agreement: {agreement_name}" not in (ob.notes or ""):
            continue
        due_dt = getdate(ob.due_date)
        days_remaining = (due_dt - today_dt).days
        is_overdue = days_remaining < 0 and ob.status == "Pending"
        results.append({
            "name": ob.name,
            "title": ob.title,
            "company": ob.company,
            "category": ob.category,
            "responsible_owner": ob.responsible_owner,
            "due_date": str(ob.due_date),
            "days_remaining": days_remaining,
            "is_overdue": is_overdue,
            "status": ob.status,
            "notes": ob.notes,
        })

    return results


# -------------------------------------------------------------------------
# 4. Renewal Calendar with Alert Windows (EXEC-12-003)
# -------------------------------------------------------------------------

@frappe.whitelist()
def get_renewal_calendar(company: Optional[str] = None, window_days: int = 180) -> List[Dict[str, Any]]:
    """Returns calendar of upcoming renewals with urgency categorizations."""
    require_lab_admin_or_group_authority()

    filters: Dict[str, Any] = {
        "renewal_date": ["is", "set"],
    }
    if company:
        filters["company"] = company

    agreements = frappe.get_all(
        "Aintrix Agreement",
        filters=filters,
        fields=[
            "name",
            "title",
            "company",
            "counterparty",
            "agreement_type",
            "agreement_status",
            "effective_date",
            "expiry_date",
            "renewal_date",
            "renewal_owner",
            "notice_days",
            "notice_due_date",
            "renewal_reviewed",
        ],
        order_by="renewal_date asc",
    )

    today_dt = getdate(today())
    calendar_entries = []

    for a in agreements:
        renewal_dt = getdate(a.renewal_date)
        days_to_renewal = (renewal_dt - today_dt).days

        days_to_notice = None
        if a.notice_due_date:
            days_to_notice = (getdate(a.notice_due_date) - today_dt).days

        # Classify urgency
        if a.renewal_reviewed:
            urgency = "REVIEWED"
        elif days_to_renewal < 0:
            urgency = "OVERDUE"
        elif days_to_notice is not None and days_to_notice <= 0:
            urgency = "NOTICE_DUE"
        elif days_to_renewal <= 30:
            urgency = "CRITICAL_30_DAYS"
        elif days_to_renewal <= 90:
            urgency = "UPCOMING_90_DAYS"
        else:
            urgency = "FUTURE"

        calendar_entries.append({
            "agreement": a.name,
            "title": a.title,
            "company": a.company,
            "counterparty": a.counterparty,
            "agreement_type": a.agreement_type,
            "agreement_status": a.agreement_status,
            "renewal_date": str(a.renewal_date),
            "renewal_owner": a.renewal_owner,
            "notice_days": a.notice_days,
            "notice_due_date": str(a.notice_due_date) if a.notice_due_date else None,
            "renewal_reviewed": bool(a.renewal_reviewed),
            "days_to_renewal": days_to_renewal,
            "days_to_notice": days_to_notice,
            "urgency": urgency,
        })

    return calendar_entries


# -------------------------------------------------------------------------
# 5. Revision Lineage & Chain Verification (EXEC-12-004)
# -------------------------------------------------------------------------

@frappe.whitelist()
def get_revision_lineage(agreement_name: str) -> Dict[str, Any]:
    """Traverses and validates the immutable cryptographic revision DAG for an agreement."""
    require_lab_admin_or_group_authority()

    if not frappe.db.exists("Aintrix Agreement", agreement_name):
        frappe.throw(_("Agreement {0} not found.").format(agreement_name), frappe.DoesNotExistError)

    revisions = frappe.get_all(
        "Aintrix Agreement Revision",
        filters={"agreement": agreement_name},
        fields=[
            "name",
            "version_number",
            "previous_revision",
            "document_file",
            "reason",
            "integrity_sha256",
            "chain_slot",
            "retention_classification",
            "creation",
        ],
        order_by="version_number asc",
    )

    if not revisions:
        return {
            "agreement": agreement_name,
            "lineage_intact": True,
            "total_versions": 0,
            "chain": [],
        }

    # Verify linear sequence and slot hashes
    lineage_intact = True
    chain: List[Dict[str, Any]] = []
    expected_previous = None

    for idx, rev in enumerate(revisions):
        expected_version = idx + 1
        expected_slot = sha256(f"{agreement_name}:{expected_previous or 'initial'}".encode()).hexdigest()

        slot_matches = (rev.chain_slot == expected_slot)
        prev_matches = (rev.previous_revision == expected_previous)
        version_matches = (rev.version_number == expected_version)

        valid = slot_matches and prev_matches and version_matches
        if not valid:
            lineage_intact = False

        chain.append({
            "version": rev.version_number,
            "revision_name": rev.name,
            "previous_revision": rev.previous_revision,
            "document_file": rev.document_file,
            "reason": rev.reason,
            "integrity_sha256": rev.integrity_sha256,
            "chain_slot": rev.chain_slot,
            "valid_slot": slot_matches,
            "creation": str(rev.creation),
        })

        expected_previous = rev.name

    return {
        "agreement": agreement_name,
        "lineage_intact": lineage_intact,
        "total_versions": len(chain),
        "latest_version": chain[-1]["version"] if chain else 0,
        "chain": chain,
    }


# -------------------------------------------------------------------------
# 6. Private-File Storage & Tamper Verification (EXEC-12-005)
# -------------------------------------------------------------------------

@frappe.whitelist()
def verify_private_file_integrity(
    agreement_name: Optional[str] = None,
    revision_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Verifies that revision files are strictly private and uncorrupted."""
    require_lab_admin_or_group_authority()

    filters: Dict[str, Any] = {}
    if revision_name:
        filters["name"] = revision_name
    elif agreement_name:
        filters["agreement"] = agreement_name

    revisions = frappe.get_all(
        "Aintrix Agreement Revision",
        filters=filters,
        fields=["name", "agreement", "version_number", "document_file", "integrity_sha256"],
    )

    if not revisions:
        frappe.throw(_("No revisions found matching criteria."))

    verified_count = 0
    tampered_count = 0
    results = []

    for rev in revisions:
        file_doc = frappe.get_doc("File", rev.document_file)
        is_private = bool(file_doc.is_private)
        is_private_url = (file_doc.file_url or "").startswith("/private/files/")

        content = file_doc.get_content()
        content_bytes = content.encode("utf-8") if isinstance(content, str) else content
        actual_sha256 = sha256(content_bytes).hexdigest()

        hash_matches = (actual_sha256 == rev.integrity_sha256)
        tamper_detected = not (is_private and is_private_url and hash_matches)

        if tamper_detected:
            tampered_count += 1
        else:
            verified_count += 1

        results.append({
            "revision": rev.name,
            "agreement": rev.agreement,
            "version": rev.version_number,
            "file": rev.document_file,
            "is_private": is_private,
            "is_private_url": is_private_url,
            "stored_sha256": rev.integrity_sha256,
            "actual_sha256": actual_sha256,
            "hash_matches": hash_matches,
            "tamper_detected": tamper_detected,
        })

    return {
        "verified_count": verified_count,
        "tampered_count": tampered_count,
        "all_passed": (tampered_count == 0),
        "results": results,
    }


# -------------------------------------------------------------------------
# 7. Auditable Review History (EXEC-12-006)
# -------------------------------------------------------------------------

@frappe.whitelist()
def get_agreement_review_history(agreement_name: str) -> Dict[str, Any]:
    """Aggregates comprehensive audit history of internal, legal, and signing reviews."""
    require_lab_admin_or_group_authority()

    if not frappe.db.exists("Aintrix Agreement", agreement_name):
        frappe.throw(_("Agreement {0} not found.").format(agreement_name), frappe.DoesNotExistError)

    agreement = frappe.get_doc("Aintrix Agreement", agreement_name)

    # 1. Legal review history
    legal_history_raw = getattr(agreement, "legal_review_history", None) or "[]"
    try:
        legal_reviews = json.loads(legal_history_raw)
    except Exception:
        legal_reviews = []

    # 2. Decision records linked to this agreement
    decisions = frappe.get_all(
        "Aintrix Decision Record",
        filters={"title": ["like", f"%{agreement_name}%"]},
        fields=["name", "title", "outcome", "decision_maker", "creation", "implementation_owner", "description"],
        order_by="creation desc",
    )

    # 3. Revision reasons history
    revisions = frappe.get_all(
        "Aintrix Agreement Revision",
        filters={"agreement": agreement_name},
        fields=["name", "version_number", "reason", "creation"],
        order_by="version_number asc",
    )

    return {
        "agreement": agreement.name,
        "title": agreement.title,
        "agreement_status": agreement.agreement_status,
        "review_status": agreement.review_status,
        "legal_review_status": getattr(agreement, "legal_review_status", "Not Required"),
        "legal_counsel": getattr(agreement, "legal_counsel", None),
        "legal_review_history": legal_reviews,
        "decisions": decisions,
        "revision_reasons": revisions,
    }


# -------------------------------------------------------------------------
# 8. Authorized CSV / XLSX Exports (EXEC-12-007)
# -------------------------------------------------------------------------

@frappe.whitelist()
def export_agreements_report(format_type: str = "CSV", company: Optional[str] = None) -> Dict[str, Any]:
    """Generates sanitized, authorized exports of agreements register.

    Formula-injection protected; restricted to Administrator, Group CEO, Managing Director.
    """
    require_lab_admin_or_group_authority()

    fmt = format_type.upper()
    if fmt not in ("CSV", "XLSX"):
        frappe.throw(_("Unsupported format. Allowed formats: CSV, XLSX."))

    filters: Dict[str, Any] = {}
    if company:
        filters["company"] = company

    rows = frappe.get_all(
        "Aintrix Agreement",
        filters=filters,
        fields=[
            "name",
            "title",
            "company",
            "category",
            "agreement_type",
            "counterparty",
            "agreement_status",
            "review_status",
            "requires_legal_review",
            "legal_review_status",
            "effective_date",
            "expiry_date",
            "renewal_date",
            "responsible_owner",
            "retention_classification",
        ],
        order_by="creation desc",
    )

    headers = [
        "Agreement ID",
        "Title",
        "Company",
        "Category",
        "Type",
        "Counterparty",
        "Status",
        "Internal Review",
        "Legal Review Required",
        "Legal Review Status",
        "Effective Date",
        "Expiry Date",
        "Renewal Date",
        "Responsible Owner",
        "Retention Classification",
    ]

    sanitized_rows = []
    for r in rows:
        sanitized_rows.append([
            sanitize_csv_cell(r.name),
            sanitize_csv_cell(r.title),
            sanitize_csv_cell(r.company),
            sanitize_csv_cell(r.category),
            sanitize_csv_cell(r.agreement_type),
            sanitize_csv_cell(r.counterparty),
            sanitize_csv_cell(r.agreement_status),
            sanitize_csv_cell(r.review_status),
            sanitize_csv_cell("Yes" if getattr(r, "requires_legal_review", 0) else "No"),
            sanitize_csv_cell(getattr(r, "legal_review_status", "Not Required")),
            sanitize_csv_cell(str(r.effective_date)),
            sanitize_csv_cell(str(r.expiry_date)),
            sanitize_csv_cell(str(r.renewal_date) if r.renewal_date else ""),
            sanitize_csv_cell(r.responsible_owner),
            sanitize_csv_cell(r.retention_classification),
        ])

    if fmt == "CSV":
        import csv
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(headers)
        writer.writerows(sanitized_rows)
        content = buf.getvalue()
        return {
            "content_type": "text/csv; charset=utf-8",
            "filename": f"agreements_export_{today()}.csv",
            "content": content,
            "row_count": len(sanitized_rows),
        }
    else:
        # Fallback to TSV/CSV-compatible stream if openpyxl not installed
        try:
            import openpyxl
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Agreements"
            ws.append(headers)
            for row in sanitized_rows:
                ws.append(row)
            out = io.BytesIO()
            wb.save(out)
            return {
                "content_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "filename": f"agreements_export_{today()}.xlsx",
                "content": out.getvalue().hex(),
                "row_count": len(sanitized_rows),
            }
        except ImportError:
            # Fallback to CSV if openpyxl unavailable
            import csv
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(headers)
            writer.writerows(sanitized_rows)
            return {
                "content_type": "text/csv; charset=utf-8",
                "filename": f"agreements_export_{today()}.csv",
                "content": buf.getvalue(),
                "row_count": len(sanitized_rows),
            }


# -------------------------------------------------------------------------
# 9. Approval-Ready Integration & Signing Interfaces (EXEC-12-008)
# -------------------------------------------------------------------------

@frappe.whitelist()
def prepare_agreement_for_signing(agreement_name: str) -> Dict[str, Any]:
    """Pre-flight verification for downstream signing or execution integration."""
    require_lab_admin_or_group_authority()

    if not frappe.db.exists("Aintrix Agreement", agreement_name):
        frappe.throw(_("Agreement {0} not found.").format(agreement_name), frappe.DoesNotExistError)

    agreement = frappe.get_doc("Aintrix Agreement", agreement_name)

    # 1. State must be Draft
    if agreement.agreement_status != "Draft":
        frappe.throw(_("Only Draft agreements can be prepared for signing."))

    # 2. Professional legal review boundary check (SRS-CLAUSE-0272-A02)
    legal_valid, legal_msg = validate_legal_review_prerequisites(agreement_name)
    if not legal_valid:
        frappe.throw(_("Cannot prepare agreement for signing: {0}").format(legal_msg))

    # 3. File and revision integrity
    lineage = get_revision_lineage(agreement_name)
    if lineage["total_versions"] == 0:
        frappe.throw(_("Agreement must have at least one recorded revision document before signing."))

    if not lineage["lineage_intact"]:
        frappe.throw(_("Agreement revision lineage is compromised. Broken cryptographic chain."))

    file_check = verify_private_file_integrity(agreement_name=agreement_name)
    if not file_check["all_passed"]:
        frappe.throw(_("Attached document file failed SHA-256 integrity check. Possible tampering."))

    latest_rev = lineage["chain"][-1]

    # 4. Construct signing package
    signing_package = {
        "agreement": agreement.name,
        "title": agreement.title,
        "company": agreement.company,
        "counterparty": agreement.counterparty,
        "category": agreement.category,
        "agreement_type": agreement.agreement_type,
        "effective_date": str(agreement.effective_date),
        "expiry_date": str(agreement.expiry_date),
        "version_number": latest_rev["version"],
        "document_file": latest_rev["document_file"],
        "integrity_sha256": latest_rev["integrity_sha256"],
        "requires_legal_review": bool(getattr(agreement, "requires_legal_review", 0)),
        "legal_review_status": getattr(agreement, "legal_review_status", "Not Required"),
        "signing_ready": True,
        "prepared_at": now(),
    }

    return signing_package


@frappe.whitelist()
def execute_agreement_signing(
    agreement_name: str,
    signatory_primary: str,
    signatory_secondary: Optional[str] = None,
    execution_notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Executes agreement, transitions status to Executed, and creates Decision Record."""
    require_lab_admin_or_group_authority()

    package = prepare_agreement_for_signing(agreement_name)

    if not signatory_primary or not signatory_primary.endswith("@example.invalid"):
        frappe.throw(_("Primary signatory must be a valid synthetic user account."))

    if signatory_secondary and not signatory_secondary.endswith("@example.invalid"):
        frappe.throw(_("Secondary signatory must be a valid synthetic user account."))

    agreement = frappe.get_doc("Aintrix Agreement", agreement_name)

    # Transition to Executed
    agreement.agreement_status = "Executed"
    agreement.save()

    # Log Decision Record for signing audit
    decision_title = f"Agreement Execution: {agreement.name} - {agreement.title}"
    decision_doc = frappe.get_doc({
        "doctype": "Aintrix Decision Record",
        "title": decision_title,
        "company": agreement.company,
        "description": f"Executed agreement {agreement.name}. File SHA-256: {package['integrity_sha256']}. Notes: {execution_notes or 'Standard execution'}",
        "reason_for_decision": "Contractual execution upon verified legal and commercial prerequisites.",
        "alternatives_considered": "Evaluated contract draft revisions and counterparty terms against group standard legal policy.",
        "decision_maker": signatory_primary,
        "implementation_owner": signatory_secondary or signatory_primary,
        "date_approved": today(),
        "outcome": "Approved",
    }).insert()

    return {
        "status": "executed",
        "agreement": agreement.name,
        "agreement_status": agreement.agreement_status,
        "decision_record": decision_doc.name,
        "integrity_sha256": package["integrity_sha256"],
        "executed_at": now(),
    }
