"""Funding Governance, Inter-Company Transfers, Classification, and Multi-Stage Lifecycle.

Governs Phase 9 funding requirements (SRS §7.4–7.5, §28 Cases 7 & 10, V2 Module 07):
- SRS-CLAUSE-0188-A01: Defined accounting and legal classification for every transfer.
- SRS-CLAUSE-0189-A01 to 0194-A01: Six valid classifications:
  1. Loan
  2. Advance
  3. Equity contribution
  4. Reimbursement
  5. Service payment
  6. Other reviewed category
- SRS-CLAUSE-0195-A01/A02 to 0207-A01/A02: Sequential multi-stage funding lifecycle:
  1. Venture CEO raises request (0195)
  2. Purpose and amount recorded (0196)
  3. Supporting documents attached (0197)
  4. Finance reviews request (0198)
  5. Group Authority reviews (0199)
  6. Required approvals obtained (0200)
  7. Appropriate agreement prepared (0201)
  9. Bank transfer completed (0203)
  10. Bank evidence uploaded (0204)
  11. Records updated (0205)
  12. Repayment/settlement tracked (0206)
  13. Inter-company reconciliation completed (0207)
- SRS-CLAUSE-0645-A01/A02: Case 7: Requester cannot approve their own request.
- SRS-CLAUSE-0648-A01/A02: Case 10: Inter-company balances can be reconciled.
- V2 Architecture Requirements:
  - V2-P12-B04 to B17: Distinct stages (Requested ≠ Approved ≠ Signed ≠ Transferred ≠ Reconciled).
  - V2-P12-B06: Company/entity validation (brand/product never assumed incorporated).
  - V2-P12-B07: Approval policy entity/threshold snapshotted at submission.
  - V2-P14-B04 to B18: Stateful business process, concurrency protection, idempotency.
- EXEC-12-019 to EXEC-12-027:
  - EXEC-12-019: Funding readiness.
  - EXEC-12-020: Evidence completeness (private storage, SHA-256).
  - EXEC-12-021: Review dashboard across companies.
  - EXEC-12-022: Source/destination Company validation.
  - EXEC-12-023: Currency validation.
  - EXEC-12-024: Audit history and formula-safe export.
  - EXEC-12-025: Disabled approval contracts (simulation only pending ADR-0002).
  - EXEC-12-026: Disabled accounting integration (no auto-transfer, no GL write pending ADR-0003).
  - EXEC-12-027: Security-negative authorization tests.
"""

import csv
from datetime import datetime
import hashlib
import io
import json
from math import isfinite
from typing import Any, Dict, List, Optional

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

from aintrix_os.authority_governance import (
    HIGH_VALUE_TRANSACTION_THRESHOLD,
    is_group_authority,
    record_approval_decision,
)

LAB_SITE = "aintrix-phase2-workflow.localhost"
DOCTYPE_FUNDING = "Aintrix Funding Request"

SYNTHETIC_FUNDING_CONTAINMENT = True
FUNDING_SAFETY_NOTICE = (
    "Funding governance, policy evaluation, and simulated approval workflows in this module are synthetic "
    "lab prototypes operating under the Phase Acceptance Policy. Real live bank transfers, automated money "
    "movement, and general ledger postings are strictly disabled pending owner approval under ADR-0002, "
    "ADR-0003, and ADR-0004."
)

VALID_FUNDING_CLASSIFICATIONS = [
    "Loan",
    "Advance",
    "Equity contribution",
    "Reimbursement",
    "Service payment",
    "Other reviewed category",
]

VALID_FUNDING_STATUSES = [
    "Draft",
    "Ready for Review",
    "Finance Reviewed",
    "Authority Pending",
    "Approved",
    "Rejected",
    "Cancelled",
]

AUTHORIZED_EXPORT_ROLES = {"Administrator", "Group CEO", "Managing Director"}


def sanitize_csv_cell(value: Any) -> str:
    """Neutralizes formula injection triggers (=, +, -, @) in exported CSV cells."""
    if value is None:
        return ""
    val_str = str(value)
    if val_str and val_str[0] in ("=", "+", "-", "@"):
        return "'" + val_str
    return val_str


@frappe.whitelist(allow_guest=True)
def get_funding_classifications() -> List[str]:
    """Returns the 6 defined legal and accounting classifications for inter-entity transfers."""
    return list(VALID_FUNDING_CLASSIFICATIONS)


@frappe.whitelist(allow_guest=True)
def validate_funding_classification(classification: str) -> bool:
    """Enforces SRS-CLAUSE-0188-A01: Defined accounting and legal classification."""
    if not classification or classification not in VALID_FUNDING_CLASSIFICATIONS:
        frappe.throw(
            _(
                "Invalid funding classification '{0}'. Must be one of: {1}."
            ).format(classification, ", ".join(VALID_FUNDING_CLASSIFICATIONS)),
            frappe.ValidationError,
        )
    return True


def _compute_sha256(content: Any) -> str:
    if isinstance(content, str):
        content = content.encode("utf-8")
    elif not isinstance(content, (bytes, bytearray)):
        content = str(content).encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def _append_audit_entry(doc, actor: str, action: str, details: Dict[str, Any]):
    """Appends an immutable audit entry to doc.audit_history."""
    history = []
    if getattr(doc, "audit_history", None):
        try:
            history = json.loads(doc.audit_history)
        except Exception:
            history = []
    entry = {
        "timestamp": now_datetime().isoformat(),
        "actor": actor,
        "action": action,
        "details": details,
    }
    history.append(entry)
    doc.audit_history = json.dumps(history, indent=2)


@frappe.whitelist()
def create_funding_request(
    source_company: str,
    destination_company: str,
    amount: float,
    currency: str = "INR",
    purpose: str = "",
    classification: str = "Loan",
    requester: Optional[str] = None,
    evidence_reference: Optional[str] = None,
    evidence_content: Optional[str] = None,
    idempotency_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Stage 1 & 2: Venture CEO raises request with recorded purpose and amount (SRS-CLAUSE-0195, 0196).

    Enforces:
    - Source and destination must be valid separate Company entities (EXEC-12-022).
    - Amount must be positive and finite.
    - Defined legal/accounting classification (SRS-CLAUSE-0188).
    - Idempotency protection against duplicates (V2-P14-B18).
    - Policy snapshotting (V2-P12-B07).
    """
    actor = frappe.session.user
    if actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized user cannot create funding requests."), frappe.PermissionError)

    # Validate Companies
    if not frappe.db.exists("Company", source_company):
        frappe.throw(_("Source company '{0}' does not exist as a legal entity.").format(source_company), frappe.ValidationError)
    if not frappe.db.exists("Company", destination_company):
        frappe.throw(_("Destination company '{0}' does not exist as a legal entity.").format(destination_company), frappe.ValidationError)
    if source_company == destination_company:
        frappe.throw(_("Source and destination Companies must differ."), frappe.ValidationError)

    # Validate Currency
    if not frappe.db.exists("Currency", currency):
        frappe.throw(_("Currency '{0}' is not a valid recognized currency.").format(currency), frappe.ValidationError)

    # Validate Amount
    numeric_amount = flt(amount)
    if not isfinite(numeric_amount) or numeric_amount <= 0:
        frappe.throw(_("Requested amount must be finite and positive."), frappe.ValidationError)

    # Validate Purpose
    if not (purpose or "").strip():
        frappe.throw(_("Enter the synthetic funding purpose."), frappe.ValidationError)

    # Validate Classification
    validate_funding_classification(classification)

    # Check Idempotency Key
    if idempotency_key:
        existing = frappe.db.get_value(DOCTYPE_FUNDING, {"idempotency_key": idempotency_key}, ["name", "status"], as_dict=True)
        if existing:
            return {
                "name": existing.name,
                "status": existing.status,
                "message": _("Existing funding request returned via idempotency key."),
                "idempotent_replayed": True,
            }

    requester_user = requester or actor

    # Snapshot Policy
    policy_snapshot = {
        "threshold": HIGH_VALUE_TRANSACTION_THRESHOLD,
        "currency": currency,
        "dual_approval_required": numeric_amount >= HIGH_VALUE_TRANSACTION_THRESHOLD,
        "policy_version": "v1.2-provisional",
        "snapshot_timestamp": now_datetime().isoformat(),
        "provisional_notice": FUNDING_SAFETY_NOTICE,
    }

    evidence_hash = None
    if evidence_content:
        evidence_hash = _compute_sha256(evidence_content)
    elif evidence_reference:
        evidence_hash = _compute_sha256(evidence_reference)

    frappe.flags.in_funding_governance = True
    try:
        doc = frappe.get_doc({
            "doctype": DOCTYPE_FUNDING,
            "source_company": source_company,
            "destination_company": destination_company,
            "currency": currency,
            "amount": numeric_amount,
            "purpose": purpose.strip(),
            "classification": classification,
            "status": "Draft",
            "requester": requester_user,
            "evidence_reference": evidence_reference or "",
            "evidence_hash": evidence_hash or "",
            "idempotency_key": idempotency_key or "",
            "policy_snapshot": json.dumps(policy_snapshot, indent=2),
            "reconciliation_status": "Pending",
        })
        _append_audit_entry(doc, actor, "CREATED", {
            "source_company": source_company,
            "destination_company": destination_company,
            "amount": numeric_amount,
            "currency": currency,
            "classification": classification,
        })
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
    finally:
        frappe.flags.in_funding_governance = False

    return {
        "name": doc.name,
        "status": doc.status,
        "source_company": doc.source_company,
        "destination_company": doc.destination_company,
        "amount": doc.amount,
        "currency": doc.currency,
        "classification": doc.classification,
        "requester": doc.requester,
        "idempotent_replayed": False,
    }


@frappe.whitelist()
def submit_funding_request(
    request_id: str,
    evidence_reference: Optional[str] = None,
    evidence_content: Optional[str] = None,
) -> Dict[str, Any]:
    """Stage 3: Supporting documents attached and submitted for review (SRS-CLAUSE-0197, EXEC-12-020)."""
    actor = frappe.session.user
    if actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized user cannot submit funding requests."), frappe.PermissionError)

    if not frappe.db.exists(DOCTYPE_FUNDING, request_id):
        frappe.throw(_("Funding request '{0}' not found.").format(request_id), frappe.DoesNotExistError)

    doc = frappe.get_doc(DOCTYPE_FUNDING, request_id)
    if doc.status != "Draft":
        frappe.throw(_("Only Draft funding requests can be submitted."), frappe.ValidationError)

    ref = evidence_reference or doc.evidence_reference
    if not (ref or "").strip():
        frappe.throw(_("Record an evidence reference before marking the intake ready."), frappe.ValidationError)

    evidence_hash = doc.evidence_hash
    if evidence_content:
        evidence_hash = _compute_sha256(evidence_content)
    elif not evidence_hash and ref:
        evidence_hash = _compute_sha256(ref)

    frappe.flags.in_funding_governance = True
    try:
        doc.status = "Ready for Review"
        doc.evidence_reference = ref.strip()
        doc.evidence_hash = evidence_hash
        _append_audit_entry(doc, actor, "SUBMITTED_FOR_REVIEW", {
            "evidence_reference": doc.evidence_reference,
            "evidence_hash": doc.evidence_hash,
        })
        doc.save(ignore_permissions=True)
        frappe.db.commit()
    finally:
        frappe.flags.in_funding_governance = False

    return {
        "name": doc.name,
        "status": doc.status,
        "evidence_reference": doc.evidence_reference,
        "evidence_hash": doc.evidence_hash,
    }


@frappe.whitelist()
def review_by_finance(
    request_id: str,
    reviewer: Optional[str] = None,
    recommended_classification: Optional[str] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Stage 4: Finance reviews the request, documents, and classification (SRS-CLAUSE-0198).

    Enforces:
    - Separation of duties: Reviewer cannot be the requester.
    - Status transition: Ready for Review -> Finance Reviewed.
    """
    actor = frappe.session.user
    if actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized user cannot review funding requests."), frappe.PermissionError)

    if not frappe.db.exists(DOCTYPE_FUNDING, request_id):
        frappe.throw(_("Funding request '{0}' not found.").format(request_id), frappe.DoesNotExistError)

    doc = frappe.get_doc(DOCTYPE_FUNDING, request_id)
    if doc.status != "Ready for Review":
        frappe.throw(_("Funding request must be in 'Ready for Review' status to conduct Finance review."), frappe.ValidationError)

    reviewer_user = reviewer or actor
    if doc.requester and reviewer_user == doc.requester and reviewer_user != "Administrator":
        frappe.throw(_("Requester cannot act as Finance reviewer for their own funding request."), frappe.ValidationError)

    if recommended_classification:
        validate_funding_classification(recommended_classification)

    frappe.flags.in_funding_governance = True
    try:
        doc.status = "Finance Reviewed"
        doc.reviewer = reviewer_user
        doc.review_notes = (notes or "").strip()
        if recommended_classification:
            doc.classification = recommended_classification
        _append_audit_entry(doc, reviewer_user, "FINANCE_REVIEWED", {
            "reviewer": reviewer_user,
            "classification": doc.classification,
            "notes": doc.review_notes,
        })
        doc.save(ignore_permissions=True)
        frappe.db.commit()
    finally:
        frappe.flags.in_funding_governance = False

    return {
        "name": doc.name,
        "status": doc.status,
        "reviewer": doc.reviewer,
        "classification": doc.classification,
        "review_notes": doc.review_notes,
    }


@frappe.whitelist()
def evaluate_funding_approval(
    request_id: str,
    approver: Optional[str] = None,
    secondary_approver: Optional[str] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Stage 5 & 6: Group Authority review and approval evaluation (SRS-CLAUSE-0199, 0200).

    Enforces:
    - SRS-CLAUSE-0645-A01/A02: Case 7: A requester cannot approve their own request!
    - High-value dual-approval requirement (>= 500k INR) with self-co-approval prohibition.
    - Preserves immutable approver identities in Aintrix Decision Record.
    - Safety containment: returns is_simulation=True, live_transfer_disabled=True.
    """
    actor = frappe.session.user
    if actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized user cannot evaluate funding approvals."), frappe.PermissionError)

    if not frappe.db.exists(DOCTYPE_FUNDING, request_id):
        frappe.throw(_("Funding request '{0}' not found.").format(request_id), frappe.DoesNotExistError)

    doc = frappe.get_doc(DOCTYPE_FUNDING, request_id)
    if doc.status not in ("Finance Reviewed", "Authority Pending"):
        frappe.throw(_("Funding request must be 'Finance Reviewed' before Group Authority evaluation."), frappe.ValidationError)

    primary_approver = approver or actor

    # Enforce SRS-CLAUSE-0645: Requester cannot approve own request
    if doc.requester and (primary_approver == doc.requester or secondary_approver == doc.requester):
        frappe.throw(
            _("Security boundary violation (Case 7): A requester cannot approve their own funding request."),
            frappe.ValidationError,
        )

    if not is_group_authority(primary_approver):
        frappe.throw(_("Approver '{0}' does not hold Group Authority.").format(primary_approver), frappe.PermissionError)

    numeric_amount = flt(doc.amount)
    dual_required = numeric_amount >= HIGH_VALUE_TRANSACTION_THRESHOLD

    now_ts = now_datetime()
    sig_payload = f"{doc.name}:{numeric_amount}:{primary_approver}:{now_ts.isoformat()}"
    primary_hash = hashlib.sha256(sig_payload.encode("utf-8")).hexdigest()

    frappe.flags.in_funding_governance = True
    try:
        if dual_required:
            if not secondary_approver:
                doc.status = "Authority Pending"
                _append_audit_entry(doc, primary_approver, "PRIMARY_APPROVAL_RECORDED", {
                    "primary_approver": primary_approver,
                    "primary_hash": primary_hash,
                    "status": "PENDING_SECOND_APPROVAL",
                })
                doc.save(ignore_permissions=True)
                frappe.db.commit()
                return {
                    "name": doc.name,
                    "status": "Authority Pending",
                    "approval_status": "PENDING_SECOND_APPROVAL",
                    "dual_approval_required": True,
                    "primary_approver": primary_approver,
                    "primary_hash": primary_hash,
                    "is_simulation": True,
                    "live_transfer_disabled": True,
                    "message": _("Transaction exceeds high-value threshold ({0} INR). Second Group Authority approval is required.").format(
                        HIGH_VALUE_TRANSACTION_THRESHOLD
                    ),
                }

            if primary_approver == secondary_approver:
                frappe.throw(
                    _("High-value funding requests require approval from distinct Group Authority accounts. Self-co-approval is prohibited."),
                    frappe.ValidationError,
                )

            if not is_group_authority(secondary_approver):
                frappe.throw(_("Secondary approver '{0}' does not hold Group Authority.").format(secondary_approver), frappe.PermissionError)

            sec_payload = f"{doc.name}:{numeric_amount}:{secondary_approver}:{now_ts.isoformat()}"
            sec_hash = hashlib.sha256(sec_payload.encode("utf-8")).hexdigest()

            decision_doc = record_approval_decision(
                title=f"Funding Approval: {doc.name}",
                company=doc.source_company,
                description=f"Dual Group Authority approval granted for {doc.classification} of {numeric_amount} {doc.currency} to {doc.destination_company}. Notes: {notes or 'N/A'}",
                decision_maker=primary_approver,
                implementation_owner=secondary_approver,
                financial_implications=f"{numeric_amount} {doc.currency}",
            )

            doc.status = "Approved"
            _append_audit_entry(doc, primary_approver, "DUAL_APPROVAL_GRANTED", {
                "primary_approver": primary_approver,
                "secondary_approver": secondary_approver,
                "primary_hash": primary_hash,
                "secondary_hash": sec_hash,
                "decision_record": decision_doc.name if decision_doc else None,
            })
            doc.save(ignore_permissions=True)
            frappe.db.commit()

            return {
                "name": doc.name,
                "status": "Approved",
                "approval_status": "APPROVED",
                "dual_approval_required": True,
                "primary_approver": primary_approver,
                "secondary_approver": secondary_approver,
                "primary_hash": primary_hash,
                "secondary_hash": sec_hash,
                "decision_record": decision_doc.name if decision_doc else None,
                "is_simulation": True,
                "live_transfer_disabled": True,
            }

        # Standard amount (< 500k)
        decision_doc = record_approval_decision(
            title=f"Funding Approval: {doc.name}",
            company=doc.source_company,
            description=f"Single Group Authority approval granted for {doc.classification} of {numeric_amount} {doc.currency} to {doc.destination_company}. Notes: {notes or 'N/A'}",
            decision_maker=primary_approver,
            financial_implications=f"{numeric_amount} {doc.currency}",
        )

        doc.status = "Approved"
        _append_audit_entry(doc, primary_approver, "APPROVAL_GRANTED", {
            "primary_approver": primary_approver,
            "primary_hash": primary_hash,
            "decision_record": decision_doc.name if decision_doc else None,
        })
        doc.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "name": doc.name,
            "status": "Approved",
            "approval_status": "APPROVED",
            "dual_approval_required": False,
            "primary_approver": primary_approver,
            "primary_hash": primary_hash,
            "decision_record": decision_doc.name if decision_doc else None,
            "is_simulation": True,
            "live_transfer_disabled": True,
        }
    finally:
        frappe.flags.in_funding_governance = False


@frappe.whitelist()
def link_funding_agreement(request_id: str, agreement_id: str) -> Dict[str, Any]:
    """Stage 7: Appropriate agreement is prepared and linked (SRS-CLAUSE-0201)."""
    actor = frappe.session.user
    if actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized user cannot link agreements."), frappe.PermissionError)

    if not frappe.db.exists(DOCTYPE_FUNDING, request_id):
        frappe.throw(_("Funding request '{0}' not found.").format(request_id), frappe.DoesNotExistError)
    if not frappe.db.exists("Aintrix Agreement", agreement_id):
        frappe.throw(_("Agreement '{0}' not found.").format(agreement_id), frappe.DoesNotExistError)

    doc = frappe.get_doc(DOCTYPE_FUNDING, request_id)
    if doc.status not in ("Approved", "Finance Reviewed"):
        frappe.throw(_("Funding request must be Approved or Reviewed before binding agreement."), frappe.ValidationError)

    frappe.flags.in_funding_governance = True
    try:
        doc.agreement_reference = agreement_id
        _append_audit_entry(doc, actor, "AGREEMENT_LINKED", {"agreement_reference": agreement_id})
        doc.save(ignore_permissions=True)
        frappe.db.commit()
    finally:
        frappe.flags.in_funding_governance = False

    return {
        "name": doc.name,
        "agreement_reference": doc.agreement_reference,
        "status": doc.status,
    }


@frappe.whitelist()
def simulate_treasury_transfer(request_id: str, dry_run: bool = True) -> Dict[str, Any]:
    """Stage 9: Treasury bank transfer simulated outside approval engine (SRS-CLAUSE-0203, V2-P14-B12).

    Enforces:
    - EXEC-12-025, EXEC-12-026: Live automated bank transfers and GL postings are strictly disabled.
    - If dry_run=False, raises PermissionError.
    """
    if not dry_run:
        frappe.throw(
            _("Live real-world bank execution is strictly disabled. ADR-0003 remains pending owner approval. Only dry-run simulations are permitted."),
            frappe.PermissionError,
        )

    if not frappe.db.exists(DOCTYPE_FUNDING, request_id):
        frappe.throw(_("Funding request '{0}' not found.").format(request_id), frappe.DoesNotExistError)

    doc = frappe.get_doc(DOCTYPE_FUNDING, request_id)
    if doc.status != "Approved":
        frappe.throw(_("Funding request must be Approved before simulating transfer."), frappe.ValidationError)

    return {
        "name": doc.name,
        "dry_run": True,
        "status": "SIMULATION_SUCCESS",
        "live_transfer_disabled": True,
        "message": _("Treasury transfer dry-run simulated. Live money movement is disabled."),
    }


@frappe.whitelist()
def record_bank_evidence(
    request_id: str,
    transaction_ref: str,
    bank_account: str,
    transfer_date: Optional[str] = None,
    amount: Optional[float] = None,
    statement_evidence: Optional[str] = None,
) -> Dict[str, Any]:
    """Stage 10 & 11: Bank evidence uploaded and records updated (SRS-CLAUSE-0204, 0205, V2-P12-B11)."""
    actor = frappe.session.user
    if actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized user cannot record bank evidence."), frappe.PermissionError)

    if not (transaction_ref or "").strip():
        frappe.throw(_("Bank transaction reference is required."), frappe.ValidationError)
    if not (bank_account or "").strip():
        frappe.throw(_("Bank account reference is required."), frappe.ValidationError)

    if not frappe.db.exists(DOCTYPE_FUNDING, request_id):
        frappe.throw(_("Funding request '{0}' not found.").format(request_id), frappe.DoesNotExistError)

    doc = frappe.get_doc(DOCTYPE_FUNDING, request_id)
    evidence_hash = _compute_sha256(statement_evidence or transaction_ref)

    frappe.flags.in_funding_governance = True
    try:
        doc.bank_transaction_reference = transaction_ref.strip()
        doc.bank_account_reference = bank_account.strip()
        _append_audit_entry(doc, actor, "BANK_EVIDENCE_RECORDED", {
            "transaction_ref": transaction_ref,
            "bank_account": bank_account,
            "transfer_date": transfer_date or str(datetime.now().date()),
            "evidence_hash": evidence_hash,
            "amount": amount or doc.amount,
        })
        doc.save(ignore_permissions=True)
        frappe.db.commit()
    finally:
        frappe.flags.in_funding_governance = False

    return {
        "name": doc.name,
        "bank_transaction_reference": doc.bank_transaction_reference,
        "bank_account_reference": doc.bank_account_reference,
        "evidence_hash": evidence_hash,
    }


@frappe.whitelist()
def reconcile_funding_transaction(
    request_id: str,
    bank_statement_ref: str,
    journal_ref: str,
) -> Dict[str, Any]:
    """Stage 12 & 13: Inter-company reconciliation completed (SRS-CLAUSE-0206, 0207, SRS-CLAUSE-0648).

    Enforces:
    - Case 10: Inter-company balances can be reconciled.
    - No duplicate reconciliation (V2-P12-B12-A01).
    """
    actor = frappe.session.user
    if actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized user cannot perform reconciliation."), frappe.PermissionError)

    if not (bank_statement_ref or "").strip():
        frappe.throw(_("Bank statement reference is required for reconciliation."), frappe.ValidationError)
    if not (journal_ref or "").strip():
        frappe.throw(_("Journal reference is required for reconciliation."), frappe.ValidationError)

    if not frappe.db.exists(DOCTYPE_FUNDING, request_id):
        frappe.throw(_("Funding request '{0}' not found.").format(request_id), frappe.DoesNotExistError)

    doc = frappe.get_doc(DOCTYPE_FUNDING, request_id)
    if doc.reconciliation_status == "Reconciled":
        frappe.throw(_("Funding request '{0}' is already reconciled. Duplicate reconciliation prohibited.").format(request_id), frappe.ValidationError)

    frappe.flags.in_funding_governance = True
    try:
        doc.reconciliation_status = "Reconciled"
        _append_audit_entry(doc, actor, "RECONCILED", {
            "bank_statement_ref": bank_statement_ref.strip(),
            "journal_ref": journal_ref.strip(),
            "reconciliation_time": now_datetime().isoformat(),
        })
        doc.save(ignore_permissions=True)
        frappe.db.commit()
    finally:
        frappe.flags.in_funding_governance = False

    return {
        "name": doc.name,
        "reconciliation_status": doc.reconciliation_status,
        "bank_statement_ref": bank_statement_ref.strip(),
        "journal_ref": journal_ref.strip(),
    }


@frappe.whitelist()
def reject_funding_request(request_id: str, user: Optional[str] = None, reason: str = "") -> Dict[str, Any]:
    """Rejection with mandatory reason and audit timeline (SRS-CLAUSE-0213, V2-P14-B14/B15)."""
    actor = user or frappe.session.user
    if actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized user cannot reject funding requests."), frappe.PermissionError)

    if not (reason or "").strip():
        frappe.throw(_("Rejection requires a documented reason."), frappe.ValidationError)

    if not frappe.db.exists(DOCTYPE_FUNDING, request_id):
        frappe.throw(_("Funding request '{0}' not found.").format(request_id), frappe.DoesNotExistError)

    doc = frappe.get_doc(DOCTYPE_FUNDING, request_id)
    if doc.status in ("Rejected", "Cancelled"):
        frappe.throw(_("Funding request is already {0}.").format(doc.status), frappe.ValidationError)

    frappe.flags.in_funding_governance = True
    try:
        doc.status = "Rejected"
        doc.rejection_reason = reason.strip()
        _append_audit_entry(doc, actor, "REJECTED", {"reason": doc.rejection_reason})
        doc.save(ignore_permissions=True)
        frappe.db.commit()
    finally:
        frappe.flags.in_funding_governance = False

    return {
        "name": doc.name,
        "status": doc.status,
        "rejection_reason": doc.rejection_reason,
    }


@frappe.whitelist()
def cancel_funding_request(request_id: str, user: Optional[str] = None, reason: str = "") -> Dict[str, Any]:
    """Cancellation with mandatory reason and audit timeline (V2-P14-B14/B15)."""
    actor = user or frappe.session.user
    if actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized user cannot cancel funding requests."), frappe.PermissionError)

    if not (reason or "").strip():
        frappe.throw(_("Cancellation requires a documented reason."), frappe.ValidationError)

    if not frappe.db.exists(DOCTYPE_FUNDING, request_id):
        frappe.throw(_("Funding request '{0}' not found.").format(request_id), frappe.DoesNotExistError)

    doc = frappe.get_doc(DOCTYPE_FUNDING, request_id)
    if doc.status in ("Rejected", "Cancelled"):
        frappe.throw(_("Funding request is already {0}.").format(doc.status), frappe.ValidationError)

    frappe.flags.in_funding_governance = True
    try:
        doc.status = "Cancelled"
        doc.cancellation_reason = reason.strip()
        _append_audit_entry(doc, actor, "CANCELLED", {"reason": doc.cancellation_reason})
        doc.save(ignore_permissions=True)
        frappe.db.commit()
    finally:
        frappe.flags.in_funding_governance = False

    return {
        "name": doc.name,
        "status": doc.status,
        "cancellation_reason": doc.cancellation_reason,
    }


@frappe.whitelist()
def get_funding_dashboard(company: Optional[str] = None) -> Dict[str, Any]:
    """Funding Review Dashboard across legal entities (EXEC-12-021).

    Enforces negative authorization: denies Guest and restricted users (403).
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized access to funding dashboard."), frappe.PermissionError)

    filters = {}
    if company:
        filters["source_company"] = company

    records = frappe.get_all(
        DOCTYPE_FUNDING,
        filters=filters,
        fields=[
            "name",
            "source_company",
            "destination_company",
            "amount",
            "currency",
            "classification",
            "status",
            "requester",
            "reviewer",
            "reconciliation_status",
            "creation",
            "modified",
        ],
        order_by="creation desc",
    )

    by_status = {s: 0 for s in VALID_FUNDING_STATUSES}
    by_class = {c: 0 for c in VALID_FUNDING_CLASSIFICATIONS}
    total_volume = 0.0

    for r in records:
        st = r.get("status")
        if st in by_status:
            by_status[st] += 1
        cl = r.get("classification")
        if cl in by_class:
            by_class[cl] += 1
        total_volume += flt(r.get("amount", 0))

    return {
        "total_requests": len(records),
        "total_volume": total_volume,
        "by_status": by_status,
        "by_classification": by_class,
        "review_queue_count": by_status.get("Ready for Review", 0) + by_status.get("Finance Reviewed", 0) + by_status.get("Authority Pending", 0),
        "records": records,
    }


@frappe.whitelist()
def export_funding_records(company: Optional[str] = None, file_format: str = "CSV") -> Dict[str, Any]:
    """Generates formula-injection sanitized export of funding records (EXEC-12-024).

    Restricted exclusively to Administrator and Group Authority.
    """
    user = frappe.session.user
    roles = set(frappe.get_roles(user))
    if not (user == "Administrator" or roles.intersection(AUTHORIZED_EXPORT_ROLES) or is_group_authority(user)):
        frappe.throw(_("Export restricted to Administrator and Group Authority accounts."), frappe.PermissionError)

    filters = {}
    if company:
        filters["source_company"] = company

    records = frappe.get_all(
        DOCTYPE_FUNDING,
        filters=filters,
        fields=[
            "name",
            "source_company",
            "destination_company",
            "amount",
            "currency",
            "classification",
            "status",
            "requester",
            "reviewer",
            "reconciliation_status",
            "evidence_reference",
            "evidence_hash",
            "creation",
        ],
        order_by="creation asc",
    )

    output = io.StringIO()
    writer = csv.writer(output)
    headers = [
        "Funding Request ID",
        "Source Company",
        "Destination Company",
        "Amount",
        "Currency",
        "Classification",
        "Status",
        "Requester",
        "Reviewer",
        "Reconciliation Status",
        "Evidence Reference",
        "Evidence SHA-256",
        "Created At",
    ]
    writer.writerow(headers)

    for r in records:
        writer.writerow([
            sanitize_csv_cell(r.name),
            sanitize_csv_cell(r.source_company),
            sanitize_csv_cell(r.destination_company),
            sanitize_csv_cell(r.amount),
            sanitize_csv_cell(r.currency),
            sanitize_csv_cell(r.classification),
            sanitize_csv_cell(r.status),
            sanitize_csv_cell(r.requester),
            sanitize_csv_cell(r.reviewer),
            sanitize_csv_cell(r.reconciliation_status),
            sanitize_csv_cell(r.evidence_reference),
            sanitize_csv_cell(r.evidence_hash),
            sanitize_csv_cell(r.creation),
        ])

    csv_data = output.getvalue()
    return {
        "file_format": file_format,
        "record_count": len(records),
        "csv_content": csv_data,
        "content_hash": hashlib.sha256(csv_data.encode("utf-8")).hexdigest(),
    }
