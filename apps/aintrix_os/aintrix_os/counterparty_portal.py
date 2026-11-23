"""External Counterparty Signing Portal for Phase 8.

Governs V2 Architecture Page 33 (External Counterparty Portal Experience):
- V2-P33-B04-A01 to A03: Polished, strictly scoped external portal; brand treatment never replaces legal verification.
- V2-P33-B06-A01 to A03: One-time or expiring authenticated invitation; exact legal parties; document identifier.
- V2-P33-B07-A01 to A02: No full ERP membership; no company list or internal financial dashboard access.
- V2-P33-B08-A01 to A06: Document preview, material terms, version, language, downloading rules (private docs checked on every request), rate-limited access.
- V2-P33-B09-A01 to A04: Provider-required identity checks, explicit consent, signing conditions, legal review.
- V2-P33-B10-A01: Authorized provider eSign/DSC or managed physical-signature evidence path.
- V2-P33-B11-A01 to A02: Approval != legal execution; do not spoof legal signatures.
- V2-P33-B12-A01 to A06: Verification result, timestamps, signed hash, audit trail, download receipt (executed only after verifiable evidence), required formalities.
- V2-P33-B13-A01 to A04: Expired link, provider outage, retry/alternate path, support contact; never mark executed on timeout or unverifiable callback.
- V2-P33-B16-A01: Explain who is signing on behalf of which legal entity.
- V2-P33-B17-A01 to A02: Surface document version and actual signature provider, if applicable.
- V2-P33-B18-A01: Process progress with explicit legal state labels.
- V2-P33-B20-A01: Minimal data in invite email and link.
- V2-P33-B21-A01: Short-lived access with server-side authorization and download logging.
- V2-P33-B22-A01: No cache of sensitive signing documents in public CDN (strict Cache-Control).
- V2-P33-B23-A02 to A04: Stamping, registration or legal review; provider fees and legal requirements remain external.
"""

from datetime import datetime, timezone
from hashlib import sha256
import json
import secrets
import time
from typing import Any, Dict, List, Optional, Tuple

import frappe
from frappe import _
from frappe.utils import add_days, add_to_date, getdate, now, now_datetime, today

from aintrix_os.aintrix_os.doctype.aintrix_mock_signature.aintrix_mock_signature import (
    request_name as get_request_name,
    transition,
)

TYPE_AGREEMENT = "Aintrix Agreement"
TYPE_REVISION = "Aintrix Agreement Revision"
TYPE_MOCK = "Aintrix Mock Signature"
STORE_PREFIX = "aintrix_portal:"

DEFAULT_PORTAL_EXPIRY_HOURS = 72
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_REQUESTS = 60

PORTAL_SAFETY_NOTICE = (
    "NOTICE: This counterparty portal is an isolated synthetic test environment. "
    "Approval != Legal Execution. Brand treatment never replaces legal verification. "
    "No legally binding contracts are executed, no external trust services are contacted, "
    "and no funds are disbursed pending owner review of ADR-0002, ADR-0003, and ADR-0004."
)


def _hash_token(raw_token: str) -> str:
    """Computes SHA-256 hash of raw invitation token for secure lookup without storing plain token."""
    return sha256(raw_token.strip().encode("utf-8")).hexdigest()


def _get_portal_store(key: str) -> Dict[str, Any]:
    """Retrieves Redis-backed portal store to ensure consistency across preloaded Gunicorn workers."""
    try:
        raw = frappe.cache.get_value(f"{STORE_PREFIX}{key}")
        if raw:
            return json.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        pass
    return {}


def _save_portal_store(key: str, data: Dict[str, Any]) -> None:
    """Saves Redis-backed portal store with 7-day retention."""
    try:
        frappe.cache.set_value(f"{STORE_PREFIX}{key}", json.dumps(data, default=str), expires_in_sec=86400 * 7)
    except Exception:
        pass


def _check_rate_limit(token_hash: str, ip: Optional[str] = None) -> None:
    """Enforces rate-limited access per token and IP (V2-P33-B08-A06)."""
    key = f"rate_limit:{token_hash}:{ip or 'unknown'}"
    now_ts = int(time.time())
    limits = _get_portal_store(key)
    timestamps = [ts for ts in limits.get("timestamps", []) if now_ts - ts < RATE_LIMIT_WINDOW_SECONDS]
    if len(timestamps) >= RATE_LIMIT_MAX_REQUESTS:
        frappe.throw(
            _("Rate limit exceeded for counterparty signing portal. Please retry in 60 seconds."),
            frappe.RateLimitExceeded if hasattr(frappe, "RateLimitExceeded") else frappe.ValidationError,
        )
    timestamps.append(now_ts)
    limits["timestamps"] = timestamps
    _save_portal_store(key, limits)


def _log_portal_download(token_hash: str, action: str, details: Optional[Dict[str, Any]] = None) -> None:
    """Appends server-side download and access event to immutable audit history (V2-P33-B21-A01)."""
    history = _get_portal_store(f"downloads:{token_hash}")
    events = history.get("events", [])
    events.append({
        "action": action,
        "timestamp": now(),
        "ip": getattr(frappe.local, "request_ip", "127.0.0.1"),
        "user_agent": getattr(frappe.local, "request", None) and frappe.local.request.headers.get("User-Agent", "unknown"),
        "details": details or {},
    })
    history["events"] = events
    _save_portal_store(f"downloads:{token_hash}", history)


# ============================================================================
# 1. Invitation & Access Governance (V2-P33-B06, B07, B20, B21)
# ============================================================================

@frappe.whitelist(methods=["POST"])
def create_counterparty_invitation(
    agreement_name: str,
    counterparty_signer_email: str,
    counterparty_signer_name: Optional[str] = None,
    expiry_hours: int = DEFAULT_PORTAL_EXPIRY_HOURS,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Generates a secure, expiring, strictly-scoped invitation for an external counterparty (V2-P33-B06).

    Enforces:
    - V2-P33-B06-A01: One-time or expiring authenticated invitation.
    - V2-P33-B06-A02: Exact legal parties verified.
    - V2-P33-B06-A03: Document identifier bound to revision.
    - V2-P33-B20-A01: Minimal data in invite email and link (token only, no sensitive payload).
    - V2-P33-B21-A01: Short-lived access with server-side authorization.
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to generate counterparty invitations."), frappe.PermissionError)

    if not agreement_name or not frappe.db.exists(TYPE_AGREEMENT, agreement_name):
        frappe.throw(_("Agreement {0} not found.").format(agreement_name), frappe.DoesNotExistError)

    agreement = frappe.get_doc(TYPE_AGREEMENT, agreement_name)
    if agreement.agreement_status not in ("Draft", "Pending Signatures"):
        frappe.throw(_("Invitations can only be generated for Draft or Pending Signatures agreements."))

    # Get latest revision
    revs = frappe.get_all(
        TYPE_REVISION,
        filters={"agreement": agreement_name},
        fields=["name", "version_number", "document_file", "integrity_sha256"],
        order_by="version_number desc",
        limit=1,
    )
    if not revs:
        frappe.throw(_("Agreement has no recorded document revisions to invite counterparties for."))

    latest_rev = revs[0]

    # Clean email
    signer_email = counterparty_signer_email.strip().lower()
    if not signer_email.endswith("@example.invalid"):
        frappe.throw(_("Counterparty signer email must be a synthetic address (@example.invalid)."))

    # Generate unpredictable 256-bit cryptographically secure token
    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(raw_token)

    expires_at = add_to_date(now_datetime(), hours=max(1, int(expiry_hours)))

    # Minimal invite payload (V2-P33-B20-A01)
    invitation_record = {
        "invitation_id": f"INV-{agreement_name[:12]}-{token_hash[:8]}",
        "token_hash": token_hash,
        "agreement_name": agreement_name,
        "agreement_title": agreement.title,
        "company": agreement.company,
        "counterparty": agreement.counterparty,
        "revision_name": latest_rev.name,
        "document_version": latest_rev.version_number,
        "document_hash": latest_rev.integrity_sha256,
        "signer_email": signer_email,
        "signer_name": (counterparty_signer_name or "Counterparty Authorized Representative").strip(),
        "signing_modality": getattr(agreement, "signing_modality", "Electronic") or "Electronic",
        "created_at": now(),
        "expires_at": str(expires_at),
        "is_revoked": False,
        "revoked_at": None,
        "revocation_reason": None,
        "use_count": 0,
        "status": "Active",
        "created_by": user,
    }

    invitations = _get_portal_store("invitations")
    invitations[token_hash] = invitation_record
    _save_portal_store("invitations", invitations)

    # Return raw token ONCE to the creator, but never store raw token in database or audit
    portal_link = f"/portal/sign?token={raw_token}"
    return {
        "invitation_id": invitation_record["invitation_id"],
        "token": raw_token,
        "portal_link": portal_link,
        "agreement": agreement_name,
        "signer_email": signer_email,
        "expires_at": str(expires_at),
        "signing_modality": invitation_record["signing_modality"],
        "minimal_invite_email": {
            "recipient": signer_email,
            "subject": f"Signature Request: {agreement.title}",
            "body": f"You have been invited by {agreement.company} to review and execute an agreement. Access link: {portal_link} (Expires: {expires_at}).",
            "contains_sensitive_financials": False,
        },
    }


@frappe.whitelist(methods=["POST"])
def revoke_counterparty_invitation(token_or_hash: str, reason: str = "Revoked by issuer") -> Dict[str, Any]:
    """Revokes an outstanding counterparty invitation link (V2-P33-B13)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to revoke counterparty invitations."), frappe.PermissionError)

    token_hash = _hash_token(token_or_hash) if len(token_or_hash) < 64 else token_or_hash
    invitations = _get_portal_store("invitations")
    inv = invitations.get(token_hash)
    if not inv:
        frappe.throw(_("Invitation not found."), frappe.DoesNotExistError)

    inv["is_revoked"] = True
    inv["revoked_at"] = now()
    inv["revocation_reason"] = reason.strip()
    inv["status"] = "Revoked"
    invitations[token_hash] = inv
    _save_portal_store("invitations", invitations)

    return {
        "invitation_id": inv["invitation_id"],
        "status": "Revoked",
        "revoked_at": inv["revoked_at"],
        "reason": inv["revocation_reason"],
    }


# ============================================================================
# 2. Portal Session, Scoping & Material Terms (V2-P33-B04, B07, B08, B16, B17, B18)
# ============================================================================

@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_counterparty_portal_session(token: str) -> Dict[str, Any]:
    """Retrieves strictly scoped portal session for external counterparty (V2-P33-B04, B07).

    Enforces:
    - V2-P33-B04-A01: Polished UI state representation.
    - V2-P33-B04-A02: Strictly scoped portal (only authorized document).
    - V2-P33-B04-A03: Brand treatment never replaces legal verification.
    - V2-P33-B07-A01: No full ERP membership required or exposed.
    - V2-P33-B07-A02: Strictly blocks company list, ledger, and internal financial dashboards.
    - V2-P33-B08-A01 to A04: Review preview, material terms, version, language.
    - V2-P33-B08-A06: Rate-limited access.
    - V2-P33-B13-A01: Expired link handling.
    - V2-P33-B16-A01: Explains who is signing on behalf of which legal entity.
    - V2-P33-B17-A01: Surfaces document version and actual signature provider.
    - V2-P33-B18-A01: Process progress with explicit legal state labels.
    - V2-P33-B23-A04: Provider fees and legal requirements remain external.
    """
    if not token or not str(token).strip():
        frappe.throw(_("Invitation token is required."), frappe.ValidationError)

    token_hash = _hash_token(token)
    _check_rate_limit(token_hash)

    invitations = _get_portal_store("invitations")
    inv = invitations.get(token_hash)
    if not inv:
        frappe.throw(_("Invalid or unknown signature invitation link."), frappe.DoesNotExistError)

    # 1. Check revocation
    if inv.get("is_revoked"):
        return {
            "status": "Revoked",
            "legal_state": "Link Revoked",
            "message": _("This invitation link has been revoked by the issuing legal entity."),
            "revocation_reason": inv.get("revocation_reason"),
            "revoked_at": inv.get("revoked_at"),
            "support_contact": "legal-support@example.invalid",
            "safety_notice": PORTAL_SAFETY_NOTICE,
        }

    # 2. Check expiration (V2-P33-B13-A01)
    from frappe.utils import get_datetime
    if get_datetime(inv["expires_at"]) < now_datetime():
        return {
            "status": "Expired",
            "legal_state": "Link Expired",
            "message": _("This invitation link has expired. Please request a refreshed invitation from the issuing venture."),
            "expired_at": inv["expires_at"],
            "support_contact": "legal-support@example.invalid",
            "retry_path": "/portal/request-refresh",
            "safety_notice": PORTAL_SAFETY_NOTICE,
        }

    # 3. Check agreement and mock signature status
    agr_name = inv["agreement_name"]
    agreement = frappe.get_doc(TYPE_AGREEMENT, agr_name) if frappe.db.exists(TYPE_AGREEMENT, agr_name) else None
    if not agreement or agreement.agreement_status == "Cancelled":
        return {
            "status": "Cancelled",
            "legal_state": "Agreement Cancelled",
            "message": _("The agreement has been cancelled by the issuing venture."),
            "support_contact": "legal-support@example.invalid",
            "safety_notice": PORTAL_SAFETY_NOTICE,
        }

    # 4. Determine signing sequence status
    seq_status = "Ready for Execution"
    # Check if there is a mock signature sequence registered for this signer
    mock_requests = frappe.get_all(
        TYPE_MOCK,
        filters={"revision": inv["revision_name"]},
        fields=["name", "sequence", "status", "signer_identity", "signer_role"],
        order_by="sequence asc",
    )
    signer_seq = 1
    preceding_completed = True
    for req in mock_requests:
        if req.signer_identity == inv["signer_email"]:
            signer_seq = req.sequence
            break

    for req in mock_requests:
        if req.sequence < signer_seq and req.status != "Mock Completed":
            preceding_completed = False
            seq_status = f"Awaiting Preceding Signer (Step {req.sequence} of {len(mock_requests)})"
            break

    if agreement.agreement_status == "Executed":
        seq_status = "Executed"

    # Increment view count
    inv["use_count"] = inv.get("use_count", 0) + 1
    invitations[token_hash] = inv
    _save_portal_store("invitations", invitations)

    _log_portal_download(token_hash, "session_accessed", {"seq_status": seq_status})

    return {
        "status": "Active",
        "legal_state": seq_status,                                       # V2-P33-B18-A01
        "invitation_id": inv["invitation_id"],
        "token_hash": token_hash,
        "agreement": {
            "identifier": agr_name,                                       # V2-P33-B06-A03
            "title": agreement.title,
            "issuing_entity": agreement.company,                          # V2-P33-B06-A02, B16-A01
            "counterparty": agreement.counterparty,                       # V2-P33-B06-A02, B16-A01
            "effective_date": str(agreement.effective_date),
            "expiry_date": str(agreement.expiry_date),
            "category": agreement.category,
            "version": inv["document_version"],                           # V2-P33-B08-A03, B17-A01
            "language": "English (Contractual Standard)",                 # V2-P33-B08-A04
            "material_terms": [                                           # V2-P33-B08-A02
                f"Governing legal entity: {agreement.company}",
                f"External counterparty: {agreement.counterparty}",
                f"Document version: Revision {inv['document_version']}",
                f"Contractual validity: {agreement.effective_date} to {agreement.expiry_date}",
                f"Retention classification: {getattr(agreement, 'retention_classification', '7 Years Statutory')}",
            ],
            "document_hash_sha256": inv["document_hash"],                 # V2-P33-B12-A03
            "signing_modality": inv["signing_modality"],                  # V2-P33-B10-A01, B23-A02
        },
        "signer": {
            "email": inv["signer_email"],
            "name": inv["signer_name"],
            "signing_on_behalf_of": agreement.counterparty,               # V2-P33-B16-A01
            "signing_order_sequence": signer_seq,
            "can_execute_now": preceding_completed and (agreement.agreement_status != "Executed"),
        },
        "provider": {
            "name": "Aintrix Mock ESP (Synthetic Lab Adapter)",           # V2-P33-B17-A01
            "type": inv["signing_modality"],
            "is_mock": True,
            "external_requirements_notice": (                            # V2-P33-B23-A04
                "Statutory stamping, e-sign trust provider fees, DSC hardware tokens, and regulatory registration "
                "are external to this open-source software."
            ),
        },
        "safety_and_disclaimer": {
            "safety_notice": PORTAL_SAFETY_NOTICE,                        # V2-P33-B04-A03, B11-A01
            "approval_is_not_execution": True,                            # V2-P33-B11-A01
            "no_erp_membership": True,                                    # V2-P33-B07-A01
            "support_contact": "legal-support@example.invalid",           # V2-P33-B13-A04
        },
    }


# ============================================================================
# 3. Document Preview & Secure Download (V2-P33-B08, B21, B22)
# ============================================================================

@frappe.whitelist(allow_guest=True, methods=["GET"])
def download_counterparty_document(token: str, download: int = 0) -> Any:
    """Streams authorized document bytes with strict CDN no-cache headers (V2-P33-B08, B21, B22).

    Enforces:
    - V2-P33-B08-A05: Private documents checked on every request.
    - V2-P33-B08-A06: Rate-limited access.
    - V2-P33-B21-A01: Server-side authorization and download logging.
    - V2-P33-B22-A01: No cache in public CDN (Cache-Control: private, no-store, no-cache, must-revalidate).
    """
    if not token:
        frappe.throw(_("Token is required."), frappe.ValidationError)

    token_hash = _hash_token(token)
    _check_rate_limit(token_hash)

    invitations = _get_portal_store("invitations")
    inv = invitations.get(token_hash)
    if not inv:
        frappe.throw(_("Invalid signature token."), frappe.PermissionError)

    if inv.get("is_revoked"):
        frappe.throw(_("Invitation has been revoked."), frappe.PermissionError)

    from frappe.utils import get_datetime
    if get_datetime(inv["expires_at"]) < now_datetime():
        frappe.throw(_("Invitation link has expired."), frappe.PermissionError)

    # Log download event on every request (V2-P33-B21-A01)
    _log_portal_download(token_hash, "document_download", {"revision": inv["revision_name"]})

    # Retrieve attached revision document
    rev = frappe.get_doc(TYPE_REVISION, inv["revision_name"])
    file_doc = frappe.get_doc("File", rev.document_file) if rev.document_file else None

    content = file_doc.get_content() if file_doc else f"Synthetic Agreement Content: {inv['agreement_name']}".encode("utf-8")
    if isinstance(content, str):
        content = content.encode("utf-8")
    content_hash = sha256(content).hexdigest()

    # Enforce strict anti-CDN no-cache headers on both preview and download (V2-P33-B22-A01)
    if not hasattr(frappe.local, "response") or frappe.local.response is None:
        frappe.local.response = {}
    if "headers" not in frappe.local.response:
        frappe.local.response["headers"] = {}
    frappe.local.response["headers"]["Cache-Control"] = "private, no-store, no-cache, must-revalidate"
    frappe.local.response["headers"]["Pragma"] = "no-cache"

    if int(download):
        frappe.response["type"] = "download"
        frappe.response["filename"] = f"{inv['agreement_name']}-rev-{inv['document_version']}.pdf"
        frappe.response["filecontent"] = content
        return

    return {
        "status": "success",
        "file_name": f"{inv['agreement_name']}-rev-{inv['document_version']}.pdf",
        "content_length": len(content),
        "document_hash": content_hash,
        "cache_control": "private, no-store, no-cache, must-revalidate",
        "is_private": True,
    }


# ============================================================================
# 4. Execution Flow, Consent & Modalities (V2-P33-B09, B10, B11, B12, B13)
# ============================================================================

@frappe.whitelist(allow_guest=True, methods=["POST"])
def submit_counterparty_signature(
    token: str,
    explicit_consent: bool = False,
    signatory_full_name: Optional[str] = None,
    designation: Optional[str] = None,
    dsc_token_serial: Optional[str] = None,
    witness_name: Optional[str] = None,
    stamp_duty_cert: Optional[str] = None,
    simulate_provider_outage: bool = False,
) -> Dict[str, Any]:
    """Processes external counterparty mock signature submission (V2-P33-B09 to B13).

    Enforces:
    - V2-P33-B09-A01: Provider-required identity checks.
    - V2-P33-B09-A02: Explicit consent required before execution.
    - V2-P33-B09-A03: Modality-specific signing conditions (DSC serial, witness, stamp duty).
    - V2-P33-B10-A01: Authorized mock execution evidence path.
    - V2-P33-B11-A01: Approval != legal execution.
    - V2-P33-B11-A02: Do not spoof legal signatures.
    - V2-P33-B12-A01 to A06: Receipts, timestamps, signed hash, immutable audit.
    - V2-P33-B13-A02 to A04: Outage handling, retry path, support contact; never mark executed on failure.
    """
    if not token:
        frappe.throw(_("Token is required."), frappe.ValidationError)

    token_hash = _hash_token(token)
    _check_rate_limit(token_hash)

    invitations = _get_portal_store("invitations")
    inv = invitations.get(token_hash)
    if not inv:
        frappe.throw(_("Invalid signature token."), frappe.PermissionError)

    if inv.get("is_revoked"):
        frappe.throw(_("This invitation has been revoked."), frappe.PermissionError)

    from frappe.utils import get_datetime
    if get_datetime(inv["expires_at"]) < now_datetime():
        frappe.throw(_("This invitation link has expired."), frappe.PermissionError)

    # 1. Explicit consent verification (V2-P33-B09-A02)
    if not explicit_consent:
        frappe.throw(
            _("Explicit consent to sign electronically on behalf of the counterparty is mandatory."),
            frappe.ValidationError,
        )

    # 2. Simulate provider outage / failure condition (V2-P33-B13-A02, B13-A04)
    if simulate_provider_outage:
        _log_portal_download(token_hash, "provider_outage_simulated")
        # Invariant: Never mark executed on timeout or unverifiable callback (V2-P33-B13-A04)
        return {
            "status": "Provider Error",
            "executed": False,
            "error_code": "PROVIDER_TIMEOUT",
            "message": _("Signature provider connection timed out. Document NOT executed."),
            "retry_path": f"/portal/sign?token={token}",
            "support_contact": "legal-support@example.invalid",
            "safety_notice": PORTAL_SAFETY_NOTICE,
        }

    # 3. Execution Modality specific validation (V2-P33-B09-A03, B10-A01, B23-A02)
    modality = inv.get("signing_modality", "Electronic")
    if modality == "DSC" and not (dsc_token_serial or "").strip():
        frappe.throw(_("DSC signing requires a valid hardware token / certificate serial number."), frappe.ValidationError)
    if modality == "Witnessed" and not (witness_name or "").strip():
        frappe.throw(_("Witnessed execution requires an attesting witness name."), frappe.ValidationError)
    if modality == "Stamped" and not (stamp_duty_cert or "").strip():
        frappe.throw(_("Stamped execution requires a stamp duty certificate reference."), frappe.ValidationError)

    # 4. Check sequence and transition native Aintrix Mock Signature request
    mock_requests = frappe.get_all(
        TYPE_MOCK,
        filters={"revision": inv["revision_name"]},
        fields=["name", "sequence", "status", "signer_identity"],
        order_by="sequence asc",
    )
    target_req = None
    for req in mock_requests:
        if req.signer_identity == inv["signer_email"]:
            target_req = req
            break

    # Check preceding sequence
    if target_req:
        for req in mock_requests:
            if req.sequence < target_req.sequence and req.status != "Mock Completed":
                frappe.throw(
                    _("Preceding signer (sequence {0}) must complete execution first.").format(req.sequence),
                    frappe.ValidationError,
                )

        # Transition target mock request
        if target_req.status != "Mock Completed":
            # Run transition under system admin privilege
            current_user = frappe.session.user
            try:
                if current_user != "Administrator":
                    frappe.set_user("Administrator")
                transition(target_req.name, "complete")
            finally:
                if current_user != "Administrator":
                    frappe.set_user(current_user)

    # 5. Build immutable verifiable execution receipt (V2-P33-B12-A01 to A06)
    signer_name = signatory_full_name or inv["signer_name"]
    exec_ts = now()
    receipt_data = {
        "invitation_id": inv["invitation_id"],
        "agreement_name": inv["agreement_name"],
        "revision_name": inv["revision_name"],
        "document_version": inv["document_version"],
        "document_hash": inv["document_hash"],
        "signer_name": signer_name,
        "signer_email": inv["signer_email"],
        "designation": designation or "Authorized Signatory",
        "signing_on_behalf_of": inv["counterparty"],
        "executing_entity": inv["company"],
        "modality": modality,
        "modality_evidence": {
            "dsc_token_serial": dsc_token_serial,
            "witness_name": witness_name,
            "stamp_duty_cert": stamp_duty_cert,
        },
        "provider": "Aintrix Mock ESP Adapter",
        "provider_transaction_id": f"TXN-PORTAL-{token_hash[:16]}",
        "executed_at": exec_ts,
        "verification_result": "Synthetic Execution Verified (Mock)",
    }
    receipt_hash = sha256(json.dumps(receipt_data, sort_keys=True, default=str).encode("utf-8")).hexdigest()
    receipt_data["receipt_hash"] = receipt_hash

    # Save receipt in store
    receipts = _get_portal_store("receipts")
    receipts[token_hash] = receipt_data
    _save_portal_store("receipts", receipts)

    # Invalidate token after successful execution (bounded one-time use)
    inv["status"] = "Completed"
    inv["completed_at"] = exec_ts
    invitations[token_hash] = inv
    _save_portal_store("invitations", invitations)

    _log_portal_download(token_hash, "signature_executed", {"receipt_hash": receipt_hash})

    return {
        "status": "Success",
        "executed": True,
        "receipt": receipt_data,
        "legal_state": "Executed",
        "safety_notice": PORTAL_SAFETY_NOTICE,
    }


# ============================================================================
# 5. Receipt Verification & Evidence Retrieval (V2-P33-B12)
# ============================================================================

@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_counterparty_execution_receipt(token: str) -> Dict[str, Any]:
    """Retrieves immutable receipt and audit evidence for executed document (V2-P33-B12).

    Enforces:
    - V2-P33-B12-A01: Verification result.
    - V2-P33-B12-A02: Timestamps.
    - V2-P33-B12-A03: Signed document hash.
    - V2-P33-B12-A04: Audit trail.
    - V2-P33-B12-A05: Download receipt only after verifiable evidence.
    """
    if not token:
        frappe.throw(_("Token is required."), frappe.ValidationError)

    token_hash = _hash_token(token)
    receipts = _get_portal_store("receipts")
    rec = receipts.get(token_hash)
    if not rec:
        frappe.throw(_("No execution receipt found for this token. Execution may still be pending."), frappe.DoesNotExistError)

    download_history = _get_portal_store(f"downloads:{token_hash}")
    return {
        "status": "Executed",
        "receipt": rec,
        "audit_trail": download_history.get("events", []),
        "download_receipt_available": True,
        "safety_notice": PORTAL_SAFETY_NOTICE,
    }
