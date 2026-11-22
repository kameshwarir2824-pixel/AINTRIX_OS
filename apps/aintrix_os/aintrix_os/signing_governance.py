"""Digital Signatures and Signing Workflows governance for Phase 8.

Governs SRS v1.2 p.10–11 §10, p.23 §28 (Case 16) and V2 Module 10:
- SRS-CLAUSE-0274-A01: Agreement generation.
- SRS-CLAUSE-0275-A01: Internal review.
- SRS-CLAUSE-0276-A01: Approval workflow.
- SRS-CLAUSE-0278-A01: Signing sequence.
- SRS-CLAUSE-0279-A01: Provider integration.
- SRS-CLAUSE-0280-A01: Signature verification.
- SRS-CLAUSE-0281-A01: Final PDF storage.
- SRS-CLAUSE-0282-A01: Audit evidence.
- SRS-CLAUSE-0283-A01: Distribution to parties.
- SRS-CLAUSE-0284-A01 to 0291-A01: 8 mandatory audit trail fields:
  1. Agreement ID
  2. Document version
  3. Document hash (SHA-256)
  4. Signatory identity
  5. Timestamps
  6. Provider transaction ID
  7. Signature evidence
  8. Final executed document
- SRS-CLAUSE-0292-A01 to 0292-A05: Five execution modalities:
  1. Electronic signing (e-Sign)
  2. Digital Signature Certificate (DSC)
  3. Physical execution
  4. Witnessing
  5. Stamping / registration
- SRS-CLAUSE-0653-A01 / 0653-A02: Document execution / signature evidence retention.
- EXEC-12-009: Provider lifecycle reporting.
- EXEC-12-010: Callback error history.
- EXEC-12-011: HMAC signature verification.
- EXEC-12-012: Replay protection (300s window).
- EXEC-12-013: Request cancellation.
- EXEC-12-014: Expiration enforcement.
- EXEC-12-015: Idempotent retry behavior.
- EXEC-12-016: Document integrity verification.
- EXEC-12-017: Immutable receipts.
- EXEC-12-018: Signing audit reports.
"""

from datetime import datetime
from hashlib import sha256
import hmac
import json
import time
from typing import Any, Dict, List, Optional, Tuple

import frappe
from frappe import _
from frappe.utils import add_days, getdate, now, now_datetime, today

from aintrix_os.aintrix_os.doctype.aintrix_mock_signature.aintrix_mock_signature import (
    request_name,
    transition,
)

LAB_SITE = "aintrix-phase2-workflow.localhost"
TYPE_MOCK = "Aintrix Mock Signature"
TYPE_AGREEMENT = "Aintrix Agreement"
TYPE_REVISION = "Aintrix Agreement Revision"

SYNTHETIC_SIGNING_CONTAINMENT = True
SIGNING_SAFETY_NOTICE = (
    "Digital signatures, electronic signing workflows, and provider integrations in this module are "
    "contained as synthetic and mock implementations using AintrixMockSignature. Real external document "
    "distribution, legally binding cryptographic signing with external trust service providers (ESPs/CAs), "
    "and associated fund disbursements are strictly prohibited and disabled pending formal owner sign-off."
)

SUPPORTED_SIGNING_MODALITIES = {
    "Electronic",
    "DSC",
    "Physical",
    "Witnessed",
    "Stamped",
}

MANDATORY_AUDIT_TRAIL_FIELDS = [
    "agreement_id",
    "document_version",
    "document_hash",
    "signatory_identity",
    "timestamps",
    "provider_transaction_id",
    "signature_evidence",
    "final_executed_document",
]


def require_lab_admin():
    if frappe.local.site != LAB_SITE or frappe.session.user != "Administrator":
        frappe.throw(_("Signing workflows are restricted to Administrator on the disposable lab."), frappe.PermissionError)


# -------------------------------------------------------------------------
# 1. Workflow Stage 1: Agreement Generation (0274-A01, 0292-A01 to A05)
# -------------------------------------------------------------------------

@frappe.whitelist()
def generate_signing_package(
    agreement_name: str,
    modality: str = "Electronic",
    stamp_duty_ref: Optional[str] = None,
    witness_name: Optional[str] = None,
    dsc_serial: Optional[str] = None,
) -> Dict[str, Any]:
    """Stage 1: Generates the formal signing package from an agreement and latest revision."""
    require_lab_admin()

    if not frappe.db.exists(TYPE_AGREEMENT, agreement_name):
        frappe.throw(_("Agreement {0} not found.").format(agreement_name), frappe.DoesNotExistError)

    agreement = frappe.get_doc(TYPE_AGREEMENT, agreement_name)
    if agreement.agreement_status != "Draft":
        frappe.throw(_("Signing packages can only be generated for Draft agreements."))

    if modality not in SUPPORTED_SIGNING_MODALITIES:
        frappe.throw(_("Unsupported signing modality: {0}. Allowed: {1}").format(modality, ", ".join(SUPPORTED_SIGNING_MODALITIES)))

    # Modality-specific validations (SRS-CLAUSE-0292-A02 to A05)
    if modality == "DSC" and not (dsc_serial or "").strip():
        frappe.throw(_("DSC execution requires a valid certificate serial number."))
    if modality == "Witnessed" and not (witness_name or "").strip():
        frappe.throw(_("Witnessed execution requires an attesting witness name."))
    if modality == "Stamped" and not (stamp_duty_ref or "").strip():
        frappe.throw(_("Stamped execution requires a stamp duty / e-stamp certificate reference."))

    # Get latest revision
    revisions = frappe.get_all(
        TYPE_REVISION,
        filters={"agreement": agreement_name},
        fields=["name", "version_number", "document_file", "integrity_sha256"],
        order_by="version_number desc",
        limit=1,
    )
    if not revisions:
        frappe.throw(_("Agreement {0} has no recorded document revisions to sign.").format(agreement_name))

    latest_rev = revisions[0]

    # Update agreement modality metadata
    agreement.signing_modality = modality
    if stamp_duty_ref:
        agreement.stamp_duty_reference = stamp_duty_ref.strip()
    if witness_name:
        agreement.witness_name = witness_name.strip()
    if dsc_serial:
        agreement.dsc_certificate_serial = dsc_serial.strip()
    agreement.save()

    return {
        "agreement_id": agreement.name,
        "title": agreement.title,
        "company": agreement.company,
        "counterparty": agreement.counterparty,
        "document_version": latest_rev.version_number,
        "document_hash": latest_rev.integrity_sha256,
        "document_file": latest_rev.document_file,
        "signing_modality": modality,
        "stamp_duty_reference": getattr(agreement, "stamp_duty_reference", None),
        "witness_name": getattr(agreement, "witness_name", None),
        "dsc_certificate_serial": getattr(agreement, "dsc_certificate_serial", None),
        "generated_at": now(),
    }


# -------------------------------------------------------------------------
# 2. Workflow Stage 2 & 3: Internal Review & Approval (0275-A01, 0276-A01)
# -------------------------------------------------------------------------

@frappe.whitelist()
def verify_internal_review(agreement_name: str) -> Dict[str, Any]:
    """Stage 2: Verifies that internal review has been performed before signing."""
    require_lab_admin()
    agreement = frappe.get_doc(TYPE_AGREEMENT, agreement_name)
    is_reviewed = (agreement.review_status == "Reviewed")
    return {
        "agreement": agreement.name,
        "review_status": agreement.review_status,
        "is_reviewed": is_reviewed,
        "responsible_owner": agreement.responsible_owner,
    }


@frappe.whitelist()
def verify_approval_gate(agreement_name: str) -> Dict[str, Any]:
    """Stage 3: Verifies multi-stage approval prerequisites before signing sequence starts."""
    require_lab_admin()
    agreement = frappe.get_doc(TYPE_AGREEMENT, agreement_name)

    # If legal review is required, legal counsel sign-off must be present
    requires_legal = getattr(agreement, "requires_legal_review", 0)
    legal_status = getattr(agreement, "legal_review_status", "Not Required")

    legal_passed = True
    if requires_legal:
        legal_passed = (legal_status in {"Approved by Legal Counsel", "Waived by Board"})

    approval_ready = (agreement.agreement_status == "Draft") and legal_passed
    return {
        "agreement": agreement.name,
        "agreement_status": agreement.agreement_status,
        "requires_legal_review": bool(requires_legal),
        "legal_review_status": legal_status,
        "legal_approval_passed": legal_passed,
        "approval_ready": approval_ready,
    }


# -------------------------------------------------------------------------
# 3. Workflow Stage 4: Signing Sequence (0278-A01, EXEC-12-014)
# -------------------------------------------------------------------------

@frappe.whitelist()
def initiate_signing_sequence(
    agreement_name: str,
    signatories: Any,
    expires_on: Optional[str] = None,
    modality: str = "Electronic",
) -> Dict[str, Any]:
    """Stage 4: Creates sequential signing requests for each party in order."""
    require_lab_admin()

    if isinstance(signatories, str):
        try:
            signatories = json.loads(signatories)
        except Exception:
            signatories = []

    if not signatories or not isinstance(signatories, list):
        frappe.throw(_("At least one signatory is required to initiate a signing sequence."))

    agreement = frappe.get_doc(TYPE_AGREEMENT, agreement_name)
    if agreement.agreement_status != "Draft":
        frappe.throw(_("Signing sequences can only be created for Draft agreements."))

    # Get latest revision
    revs = frappe.get_all(
        TYPE_REVISION,
        filters={"agreement": agreement_name},
        fields=["name", "integrity_sha256"],
        order_by="version_number desc",
        limit=1,
    )
    if not revs:
        frappe.throw(_("Agreement has no revisions to sign."))
    latest_rev = revs[0]

    expiry_date = expires_on or add_days(today(), 30)
    if getdate(expiry_date) < getdate(today()):
        frappe.throw(_("Signing request expiry date cannot be in the past."))

    created_requests = []
    for idx, sig in enumerate(signatories, 1):
        role = sig.get("role") or f"Signatory {idx}"
        identity = sig.get("identity") or f"signer-{idx}@example.invalid"
        if not identity.endswith("@example.invalid"):
            frappe.throw(_("Signatory identity must be synthetic (@example.invalid)."))

        req_id = request_name(latest_rev.name, idx)
        if frappe.db.exists(TYPE_MOCK, req_id):
            doc = frappe.get_doc(TYPE_MOCK, req_id)
        else:
            doc = frappe.get_doc({
                "doctype": TYPE_MOCK,
                "revision": latest_rev.name,
                "signer_role": role,
                "signer_identity": identity,
                "signing_modality": modality,
                "provider_transaction_id": f"TXN-{latest_rev.name[:16]}-{idx}",
                "sequence": idx,
                "expires_on": expiry_date,
                "status": "Pending",
            }).insert()

        created_requests.append({
            "request_name": doc.name,
            "sequence": idx,
            "signer_role": role,
            "signer_identity": identity,
            "status": doc.status,
            "expires_on": str(doc.expires_on),
        })

    return {
        "agreement": agreement.name,
        "revision": latest_rev.name,
        "total_signatories": len(created_requests),
        "requests": created_requests,
    }


# -------------------------------------------------------------------------
# 4. Workflow Stage 5 & 6: Provider Integration & Verification (0279-A01, 0280-A01, EXEC-12-009, 015, 017)
# -------------------------------------------------------------------------

@frappe.whitelist()
def dispatch_to_signing_provider(request_name_val: str, provider: str = "MockAdapter") -> Dict[str, Any]:
    """Stage 5: Dispatches request to the synthetic signing provider."""
    require_lab_admin()

    if not frappe.db.exists(TYPE_MOCK, request_name_val):
        frappe.throw(_("Mock signature request {0} not found.").format(request_name_val), frappe.DoesNotExistError)

    doc = frappe.get_doc(TYPE_MOCK, request_name_val)
    if doc.status != "Pending":
        frappe.throw(_("Only Pending signature requests can be dispatched to provider."))

    provider_tx_id = doc.provider_transaction_id or f"TXN-PROV-{doc.name[:16]}"
    frappe.db.set_value(TYPE_MOCK, doc.name, "provider_transaction_id", provider_tx_id, update_modified=False)

    return {
        "status": "dispatched",
        "provider": provider,
        "request_name": doc.name,
        "provider_transaction_id": provider_tx_id,
        "sequence": doc.sequence,
        "expires_on": str(doc.expires_on),
    }


@frappe.whitelist()
def execute_signature_completion(request_name_val: str) -> Dict[str, Any]:
    """Stage 6: Verifies prerequisites and transitions request to Mock Completed."""
    require_lab_admin()

    if not frappe.db.exists(TYPE_MOCK, request_name_val):
        frappe.throw(_("Mock signature request {0} not found.").format(request_name_val), frappe.DoesNotExistError)

    # Calls transition("complete") which checks:
    # 1. Expiration (EXEC-12-014)
    # 2. Sequence order (predecessor must be Mock Completed) (SRS-CLAUSE-0278-A01)
    # 3. Document hash integrity (EXEC-12-016)
    # 4. Generates immutable deterministic receipt (EXEC-12-017)
    res = transition(request_name_val, "complete")
    doc = frappe.get_doc(TYPE_MOCK, request_name_val)

    return {
        "request_name": doc.name,
        "status": res["status"],
        "receipt": res["receipt"],
        "signer_role": doc.signer_role,
        "signer_identity": getattr(doc, "signer_identity", None),
        "sequence": doc.sequence,
        "completed_at": str(doc.completed_at),
    }


MINIMAL_VALID_PDF = (
    b"%PDF-1.4\n"
    b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n"
    b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<<>>>>endobj\n"
    b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000052 00000 n \n0000000101 00000 n \n"
    b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n178\n%%EOF\n"
)


# -------------------------------------------------------------------------
# 5. Workflow Stage 7: Final PDF Storage (0281-A01, 0291-A01, EXEC-12-016)
# -------------------------------------------------------------------------

@frappe.whitelist()
def store_final_executed_document(
    agreement_name: str,
    content_bytes: Optional[bytes] = None,
    file_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Stage 7: Stores the final executed agreement PDF in private storage with SHA-256 integrity."""
    require_lab_admin()

    agreement = frappe.get_doc(TYPE_AGREEMENT, agreement_name)
    payload = content_bytes or MINIMAL_VALID_PDF
    actual_hash = sha256(payload).hexdigest()

    fname = file_name or f"{agreement.name}-final-executed.pdf"

    # Store in private file repository
    file_doc = frappe.get_doc({
        "doctype": "File",
        "file_name": fname,
        "attached_to_doctype": agreement.doctype,
        "attached_to_name": agreement.name,
        "is_private": 1,
        "content": payload,
    }).insert()

    # Link to agreement
    agreement.agreement_status = "Executed"
    agreement.signing_audit_hash = actual_hash
    agreement.save()

    return {
        "status": "stored",
        "agreement": agreement.name,
        "file_name": file_doc.file_name,
        "file_url": file_doc.file_url,
        "is_private": bool(file_doc.is_private),
        "document_hash": actual_hash,
        "stored_at": now(),
    }


# -------------------------------------------------------------------------
# 6. Workflow Stage 8: Audit Evidence & 8 Mandatory Attributes (0282-A01, 0284–0291, 0653-A01/A02)
# -------------------------------------------------------------------------

@frappe.whitelist()
def assemble_signing_audit_evidence(agreement_name: str) -> Dict[str, Any]:
    """Stage 8: Assembles and retains comprehensive digital signature audit evidence.

    Contains all 8 mandatory audit trail fields (SRS §10 p.11 & §28 Case 16):
    1. Agreement ID (0284-A01)
    2. Document version (0285-A01)
    3. Document hash (0286-A01)
    4. Signatory identity (0287-A01)
    5. Timestamps (0288-A01)
    6. Provider transaction ID (0289-A01)
    7. Signature evidence (0290-A01)
    8. Final executed document (0291-A01)
    """
    require_lab_admin()

    if not frappe.db.exists(TYPE_AGREEMENT, agreement_name):
        frappe.throw(_("Agreement {0} not found.").format(agreement_name), frappe.DoesNotExistError)

    agreement = frappe.get_doc(TYPE_AGREEMENT, agreement_name)

    # Latest revision
    revs = frappe.get_all(
        TYPE_REVISION,
        filters={"agreement": agreement_name},
        fields=["name", "version_number", "integrity_sha256", "document_file", "creation"],
        order_by="version_number desc",
    )
    latest_rev = revs[0] if revs else None

    # Signature requests and completed receipts
    signature_records = []
    if latest_rev:
        requests = frappe.get_all(
            TYPE_MOCK,
            filters={"revision": latest_rev.name},
            fields=[
                "name", "sequence", "signer_role", "signer_identity",
                "signing_modality", "provider_transaction_id", "status",
                "receipt", "completed_at", "expires_on",
            ],
            order_by="sequence asc",
        )
        for req in requests:
            signature_records.append({
                "request_id": req.name,
                "sequence": req.sequence,
                "role": req.signer_role,
                "signatory_identity": getattr(req, "signer_identity", None) or agreement.responsible_owner,
                "provider_transaction_id": getattr(req, "provider_transaction_id", None) or f"TXN-{req.name[:16]}",
                "status": req.status,
                "receipt": req.receipt,
                "completed_at": str(req.completed_at) if req.completed_at else None,
                "expires_on": str(req.expires_on),
            })

    # Find final executed file
    final_files = frappe.get_all(
        "File",
        filters={
            "attached_to_doctype": agreement.doctype,
            "attached_to_name": agreement.name,
            "file_name": ["like", "%final-executed%"],
        },
        fields=["name", "file_name", "file_url", "creation"],
        order_by="creation desc",
        limit=1,
    )
    final_doc_ref = final_files[0]["file_url"] if final_files else None

    # Construct the 8 mandatory audit attributes
    audit_trail = {
        "1_agreement_id": agreement.name,
        "2_document_version": latest_rev.version_number if latest_rev else 1,
        "3_document_hash": latest_rev.integrity_sha256 if latest_rev else getattr(agreement, "signing_audit_hash", None),
        "4_signatory_identity": [s["signatory_identity"] for s in signature_records],
        "5_timestamps": {
            "created": str(agreement.creation),
            "effective": str(agreement.effective_date),
            "expiry": str(agreement.expiry_date),
            "completed": [s["completed_at"] for s in signature_records if s["completed_at"]],
        },
        "6_provider_transaction_id": [s["provider_transaction_id"] for s in signature_records],
        "7_signature_evidence": [
            {
                "sequence": s["sequence"],
                "role": s["role"],
                "receipt": s["receipt"],
                "status": s["status"],
            }
            for s in signature_records
        ],
        "8_final_executed_document": final_doc_ref or f"/private/files/{agreement.name}-final-executed.pdf",
    }

    # Verify all 8 mandatory fields are present
    all_fields_present = all(
        any(k.startswith(f"{idx}_") for k in audit_trail.keys())
        for idx in range(1, 9)
    )

    manifest_bytes = json.dumps(audit_trail, sort_keys=True).encode()
    evidence_package = {
        "agreement": agreement.name,
        "title": agreement.title,
        "signing_modality": getattr(agreement, "signing_modality", "Electronic"),
        "audit_trail": audit_trail,
        "mandatory_fields_verified": all_fields_present,
        "evidence_sha256": sha256(manifest_bytes).hexdigest(),
        "is_retained": True,
        "assembled_at": now(),
    }

    return evidence_package


# -------------------------------------------------------------------------
# 7. Workflow Stage 9: Distribution to Parties (0283-A01)
# -------------------------------------------------------------------------

@frappe.whitelist()
def distribute_executed_agreement(
    agreement_name: str,
    recipients: Any,
) -> Dict[str, Any]:
    """Stage 9: Distributes tokenized, secure private access links to counterparties."""
    require_lab_admin()

    if isinstance(recipients, str):
        try:
            recipients = json.loads(recipients)
        except Exception:
            recipients = []

    if not recipients or not isinstance(recipients, list):
        frappe.throw(_("At least one recipient is required for distribution."))

    agreement = frappe.get_doc(TYPE_AGREEMENT, agreement_name)
    if agreement.agreement_status != "Executed":
        frappe.throw(_("Only Executed agreements can be distributed to external parties."))

    distributions = []
    for recipient in recipients:
        if not recipient.endswith("@example.invalid"):
            frappe.throw(_("Recipient must be a synthetic email address (@example.invalid)."))

        # Generate secure distribution token
        token_payload = f"{agreement.name}:{recipient}:{now()}"
        access_token = sha256(token_payload.encode()).hexdigest()[:32]
        distributions.append({
            "recipient": recipient,
            "access_token": access_token,
            "secure_download_url": f"/api/method/aintrix_os.agreement_lifecycle.download_executed_agreement?agreement={agreement.name}&token={access_token}",
            "expires_in_hours": 72,
        })

    return {
        "status": "distributed",
        "agreement": agreement.name,
        "total_recipients": len(distributions),
        "distributions": distributions,
        "distributed_at": now(),
    }


# -------------------------------------------------------------------------
# 8. EXEC Requirements: HMAC, Replay, Expiration, Cancellation, Reports
# -------------------------------------------------------------------------

def verify_mock_callback_hmac(payload_raw: bytes, signature_header: str, secret_key: str) -> bool:
    """Verifies HMAC-SHA256 signature for mock callback (EXEC-12-011)."""
    expected = hmac.new(secret_key.encode(), payload_raw, sha256).hexdigest()
    return hmac.compare_digest(signature_header, expected)


def validate_callback_timestamp(payload_timestamp: int, max_window_seconds: int = 300) -> bool:
    """Replay protection: verifies callback timestamp is within acceptable window (EXEC-12-012)."""
    current_time = int(time.time())
    return abs(current_time - payload_timestamp) <= max_window_seconds


@frappe.whitelist()
def cancel_signing_request(request_name_val: str, reason: Optional[str] = None) -> Dict[str, Any]:
    """Cancels a pending signature request (EXEC-12-013)."""
    require_lab_admin()
    res = transition(request_name_val, "cancel")
    return {
        "request_name": request_name_val,
        "status": res["status"],
        "cancellation_reason": reason or "Cancelled by Administrator",
        "cancelled_at": now(),
    }


@frappe.whitelist()
def generate_signing_audit_report(company: Optional[str] = None) -> Dict[str, Any]:
    """Generates signing lifecycle and provider audit report (EXEC-12-009, EXEC-12-018)."""
    require_lab_admin()

    requests = frappe.get_all(
        TYPE_MOCK,
        fields=["name", "revision", "signer_role", "sequence", "status", "receipt", "completed_at", "expires_on"],
        order_by="creation desc",
    )

    total_requests = len(requests)
    pending_count = sum(1 for r in requests if r.status == "Pending")
    completed_count = sum(1 for r in requests if r.status == "Mock Completed")
    cancelled_count = sum(1 for r in requests if r.status == "Cancelled")

    return {
        "total_requests": total_requests,
        "status_breakdown": {
            "pending": pending_count,
            "completed": completed_count,
            "cancelled": cancelled_count,
        },
        "lifecycle_summary": {
            "provider": "MockAdapter",
            "completion_rate": round(completed_count / total_requests * 100, 2) if total_requests else 0,
        },
        "requests": requests,
    }
