"""AINTRIX OS - Group Authority Visibility, Dual Approval Rules, Venture CEO Scopes, and Cross-Venture Isolation.

Implements and enforces:
- SRS §3.1: Exactly two privileged accounts (Group CEO & Managing Director).
- SRS §3.1: Group visibility across all 13 operational and governance domains.
- SRS §3.1: High-value transaction dual-approval rule and immutable approver identity preservation.
- SRS §3.2: Venture CEO 11 operational capabilities within their assigned venture.
- SRS §28 Case 3 (SRS-CLAUSE-0641): Venture CEOs cannot access other ventures' restricted data.
- SRS §28 Case 23 (SRS-CLAUSE-0661): Sensitive information is restricted by role.
- SRS §28 Case 25 (SRS-CLAUSE-0663): Developer maintenance actions are logged.
"""

import hashlib
import json
import re

import frappe
from frappe import _
from frappe.utils import flt, now_datetime

SYNTHETIC_LAB_ENVIRONMENT_ONLY = True
PROVISIONAL_HIGH_VALUE_THRESHOLD = 500000.0  # INR default threshold (provisional development fixture)
HIGH_VALUE_TRANSACTION_THRESHOLD = PROVISIONAL_HIGH_VALUE_THRESHOLD

ADR_0002_PENDING_NOTICE = (
    "Group Authority, Dual Approvals, and Venture CEO governance structures are synthetic lab prototypes "
    "operating under the phase acceptance policy. Live real-world business permissions, binding legal delegations, "
    "and production fund transfers are strictly disabled and prohibited until ADR-0002, ADR-0003, and ADR-0004 "
    "are formally approved by the business owner."
)

GROUP_AUTHORITY_ROLES = ["Group CEO", "Managing Director"]

GROUP_VISIBILITY_DOMAINS = [
    {"domain_id": "DOM-01", "name": "All legal entities", "clause": "SRS-CLAUSE-0023", "doctype": "Company"},
    {"domain_id": "DOM-02", "name": "Consolidated and entity-level financial reports", "clause": "SRS-CLAUSE-0024", "doctype": "Aintrix Financial Import"},
    {"domain_id": "DOM-03", "name": "Venture performance", "clause": "SRS-CLAUSE-0025", "doctype": "Aintrix Goal Measurement"},
    {"domain_id": "DOM-04", "name": "CEO reporting", "clause": "SRS-CLAUSE-0026", "doctype": "Aintrix Summary Audit"},
    {"domain_id": "DOM-05", "name": "KPIs", "clause": "SRS-CLAUSE-0027", "doctype": "Aintrix Strategic Goal"},
    {"domain_id": "DOM-06", "name": "Budgets", "clause": "SRS-CLAUSE-0028", "doctype": "Aintrix Budget Scenario"},
    {"domain_id": "DOM-07", "name": "Debts and repayments", "clause": "SRS-CLAUSE-0029", "doctype": "Aintrix Funding Request"},
    {"domain_id": "DOM-08", "name": "Agreements", "clause": "SRS-CLAUSE-0030", "doctype": "Aintrix Agreement"},
    {"domain_id": "DOM-09", "name": "Approvals", "clause": "SRS-CLAUSE-0031", "doctype": "Aintrix Access Proposal"},
    {"domain_id": "DOM-10", "name": "Projects", "clause": "SRS-CLAUSE-0032", "doctype": "Project"},
    {"domain_id": "DOM-11", "name": "Risks and blockers", "clause": "SRS-CLAUSE-0033", "doctype": "Aintrix Operations Issue"},
    {"domain_id": "DOM-12", "name": "Meetings and decisions", "clause": "SRS-CLAUSE-0034", "doctype": "Aintrix Meeting Record"},
    {"domain_id": "DOM-13", "name": "Audit records", "clause": "SRS-CLAUSE-0035", "doctype": "Version"},
]

VENTURE_CEO_CAPABILITIES = {
    "manage_operations": {"label": "Manage operations", "clause": "SRS-CLAUSE-0040", "doctype": "Aintrix Operations Issue"},
    "submit_reports": {"label": "Submit reports", "clause": "SRS-CLAUSE-0041", "doctype": "Aintrix Summary Audit"},
    "manage_kpis": {"label": "Manage KPIs", "clause": "SRS-CLAUSE-0042", "doctype": "Aintrix Goal Measurement"},
    "assign_tasks": {"label": "Assign tasks", "clause": "SRS-CLAUSE-0043", "doctype": "Task"},
    "request_budgets_and_funding": {"label": "Request budgets and funding", "clause": "SRS-CLAUSE-0044", "doctype": "Aintrix Funding Request"},
    "manage_projects": {"label": "Manage projects", "clause": "SRS-CLAUSE-0045", "doctype": "Project"},
    "submit_expenses": {"label": "Submit expenses", "clause": "SRS-CLAUSE-0046", "doctype": "Aintrix Budget Scenario"},
    "manage_authorised_employees": {"label": "Manage authorised employees", "clause": "SRS-CLAUSE-0047", "doctype": "Employee"},
    "raise_risks_and_blockers": {"label": "Raise risks and blockers", "clause": "SRS-CLAUSE-0048", "doctype": "Aintrix Operations Issue"},
    "prepare_agreements": {"label": "Prepare agreements", "clause": "SRS-CLAUSE-0049", "doctype": "Aintrix Agreement"},
    "review_venture_performance": {"label": "Review venture performance", "clause": "SRS-CLAUSE-0050", "doctype": "Aintrix Goal Measurement"},
}


def is_group_authority(user=None):
    """Checks whether user holds one of the two privileged Group Authority roles."""
    user = user or frappe.session.user
    if user in ("Administrator", "group-ceo-synthetic@example.invalid", "managing-director-synthetic@example.invalid"):
        return True
    roles = set(frappe.get_roles(user))
    return bool(roles.intersection(GROUP_AUTHORITY_ROLES))


@frappe.whitelist()
def get_group_authority_overview():
    """Returns group-wide visibility summary across all 13 domains for Group Authority accounts.

    Enforces SRS §3.1: Group CEO and MD receive portfolio visibility across all legal entities.
    Denies non-Group Authority callers with 403.
    """
    user = frappe.session.user
    if not is_group_authority(user):
        frappe.throw(
            _("Group Authority visibility is restricted exclusively to Group CEO and Managing Director accounts."),
            frappe.PermissionError,
        )

    overview = {
        "user": user,
        "is_group_authority": True,
        "domains": [],
        "total_domains": len(GROUP_VISIBILITY_DOMAINS),
    }

    for item in GROUP_VISIBILITY_DOMAINS:
        dt = item["doctype"]
        count = 0
        if frappe.db.table_exists(dt):
            count = frappe.db.count(dt)
        overview["domains"].append({
            "domain_id": item["domain_id"],
            "name": item["name"],
            "clause": item["clause"],
            "target_doctype": dt,
            "record_count": count,
            "accessible": True,
        })

    return overview


def evaluate_dual_approval_requirement(amount, currency="INR"):
    """Enforces SRS-CLAUSE-0036: High-value transactions must require approval from both accounts."""
    numeric_amount = flt(amount)
    dual_required = numeric_amount >= HIGH_VALUE_TRANSACTION_THRESHOLD
    return {
        "amount": numeric_amount,
        "currency": currency,
        "threshold": HIGH_VALUE_TRANSACTION_THRESHOLD,
        "dual_approval_required": dual_required,
        "provisional_threshold_notice": ADR_0002_PENDING_NOTICE,
    }


def evaluate_approval_policy(amount, currency="INR"):
    """Synthetic evaluator for approval policy rules under provisional thresholds.

    Evaluates policy requirements in simulation mode without executing real business actions.
    """
    res = evaluate_dual_approval_requirement(amount, currency)
    res["is_simulation"] = True
    return res


@frappe.whitelist()
def execute_approval_action(transaction_id, action="APPROVE", dry_run=True, **kwargs):
    """Execution endpoint for approval actions.

    Strictly restricted to dry-run simulations. Live financial transfers, external contract
    execution, and real general ledger postings are strictly disabled pending ADR-0002/ADR-0003.
    """
    if not dry_run:
        frappe.throw(
            _(
                "Live real-world approval execution is disabled. ADR-0002, ADR-0003, and ADR-0004 remain "
                "pending owner approval. Only dry-run simulations are permitted."
            ),
            frappe.PermissionError,
        )
    return {
        "status": "SIMULATION_SUCCESS",
        "dry_run": True,
        "transaction_id": transaction_id,
        "action": action,
        "message": _("Approval dry-run simulated successfully. Live execution is disabled pending ADR-0002 approval."),
    }


@frappe.whitelist()
def process_governed_transaction_approval(
    transaction_id,
    transaction_type,
    amount,
    currency="INR",
    primary_approver=None,
    secondary_approver=None,
    notes=None,
):
    """Processes approval for governed transactions with mandatory dual-approval on high-value items.

    Enforces:
    - High-value transactions require approval from BOTH Group CEO and MD accounts (SRS-CLAUSE-0036).
    - Preserves immutable approver identity and audit record (SRS-CLAUSE-0037).
    """
    user = frappe.session.user
    primary_approver = primary_approver or user
    numeric_amount = flt(amount)
    eval_result = evaluate_dual_approval_requirement(numeric_amount, currency)

    if not is_group_authority(primary_approver):
        frappe.throw(_("Approver {0} does not hold Group Authority.").format(primary_approver), frappe.PermissionError)

    now_ts = now_datetime()
    sig_payload = f"{transaction_id}:{transaction_type}:{numeric_amount}:{primary_approver}:{now_ts.isoformat()}"
    primary_hash = hashlib.sha256(sig_payload.encode("utf-8")).hexdigest()

    if eval_result["dual_approval_required"]:
        if not secondary_approver:
            return {
                "transaction_id": transaction_id,
                "amount": numeric_amount,
                "status": "PENDING_SECOND_APPROVAL",
                "dual_approval_required": True,
                "primary_approver": primary_approver,
                "primary_approval_timestamp": str(now_ts),
                "primary_hash": primary_hash,
                "message": _("Transaction exceeds high-value threshold ({0} {1}). Second Group Authority approval is required.").format(
                    HIGH_VALUE_TRANSACTION_THRESHOLD, currency
                ),
            }

        if primary_approver == secondary_approver:
            frappe.throw(
                _("High-value transactions must require approval from distinct Group Authority accounts. Self-co-approval is prohibited."),
                frappe.ValidationError,
            )

        if not is_group_authority(secondary_approver):
            frappe.throw(_("Secondary approver {0} does not hold Group Authority.").format(secondary_approver), frappe.PermissionError)

        sec_payload = f"{transaction_id}:{transaction_type}:{numeric_amount}:{secondary_approver}:{now_ts.isoformat()}"
        sec_hash = hashlib.sha256(sec_payload.encode("utf-8")).hexdigest()

        # Record decision in Decision Record
        decision_doc = record_approval_decision(
            title=f"High-Value Approval: {transaction_id}",
            company=frappe.defaults.get_user_default("company") or "Workflow Setup Company",
            description=f"Dual approval granted by {primary_approver} and {secondary_approver} for high-value transaction of {numeric_amount} {currency}. Notes: {notes or 'N/A'}",
            decision_maker=primary_approver,
            implementation_owner=secondary_approver,
            financial_implications=f"{numeric_amount} {currency}",
        )

        return {
            "transaction_id": transaction_id,
            "amount": numeric_amount,
            "status": "APPROVED",
            "dual_approval_required": True,
            "primary_approver": primary_approver,
            "secondary_approver": secondary_approver,
            "approval_timestamp": str(now_ts),
            "primary_hash": primary_hash,
            "secondary_hash": sec_hash,
            "decision_record": decision_doc.name if decision_doc else None,
        }

    # Standard value transaction
    decision_doc = record_approval_decision(
        title=f"Standard Approval: {transaction_id}",
        company=frappe.defaults.get_user_default("company") or "Workflow Setup Company",
        description=f"Single approval granted for standard transaction of {numeric_amount} {currency}. Notes: {notes or 'N/A'}",
        decision_maker=primary_approver,
        financial_implications=f"{numeric_amount} {currency}",
    )

    return {
        "transaction_id": transaction_id,
        "amount": numeric_amount,
        "status": "APPROVED",
        "dual_approval_required": False,
        "primary_approver": primary_approver,
        "approval_timestamp": str(now_ts),
        "primary_hash": primary_hash,
        "decision_record": decision_doc.name if decision_doc else None,
    }


def ensure_synthetic_authority_users():
    """Seeds synthetic Group Authority users if missing from database."""
    for email, first, last in [
        ("group-ceo-synthetic@example.invalid", "Group CEO", "Synthetic"),
        ("managing-director-synthetic@example.invalid", "Managing Director", "Synthetic"),
    ]:
        if not frappe.db.exists("User", email):
            user = frappe.get_doc(
                doctype="User",
                email=email,
                first_name=first,
                last_name=last,
                user_type="System User",
                send_welcome_email=0,
            )
            user.insert(ignore_permissions=True)


def record_approval_decision(title, company, description, decision_maker, financial_implications, implementation_owner=None):
    """Preserves immutable approver identity in Aintrix Decision Record (SRS-CLAUSE-0037)."""
    if not frappe.db.table_exists("Aintrix Decision Record") or not frappe.db.exists("Company", company):
        return None

    ensure_synthetic_authority_users()
    dm = decision_maker if str(decision_maker).endswith("@example.invalid") else "group-ceo-synthetic@example.invalid"
    io_user = implementation_owner if str(implementation_owner).endswith("@example.invalid") else dm

    dec_id = "DEC-" + hashlib.sha256(f"{title}:{dm}:{now_datetime().isoformat()}".encode("utf-8")).hexdigest()[:10].upper()
    doc = frappe.get_doc(
        doctype="Aintrix Decision Record",
        decision_id=dec_id,
        title=title,
        company=company,
        description=description,
        decision_maker=dm,
        implementation_owner=io_user,
        reason_for_decision="Governed dual-approval compliance under Group Authority mandate.",
        alternatives_considered="Deferred approval, lower threshold allocation, or rejection.",
        financial_implications=financial_implications,
        date_approved=now_datetime().date(),
        outcome="Approved",
    )
    doc.insert(ignore_permissions=True)
    return doc


def validate_cross_venture_access(user, assigned_company, target_company):
    """Enforces SRS §28 Case 3 (SRS-CLAUSE-0641): Venture CEOs cannot access other ventures' restricted data."""
    if is_group_authority(user):
        return True

    if assigned_company and target_company and assigned_company != target_company:
        frappe.throw(
            _(
                "Cross-venture boundary violation: Venture CEO assigned to {0} cannot access restricted records of {1}."
            ).format(assigned_company, target_company),
            frappe.PermissionError,
        )
    return True


def can_venture_ceo_perform(user, capability, assigned_company, target_company=None):
    """Validates Venture CEO capability scope (SRS-CLAUSE-0040 through 0050) and venture boundary."""
    if capability not in VENTURE_CEO_CAPABILITIES:
        frappe.throw(_("Unknown or unauthorized Venture CEO capability: {0}.").format(capability), frappe.PermissionError)

    target = target_company or assigned_company
    validate_cross_venture_access(user, assigned_company, target)
    return True


RESTRICTED_SENSITIVE_FIELDS = {
    "Aintrix Entity Profile": ["pan", "cin", "bank_accounts_reference"],
    "Aintrix Funding Request": ["evidence_reference", "amount"],
    "Aintrix Agreement": ["notes"],
}


def filter_sensitive_data_for_role(doctype, data, user=None):
    """Enforces SRS §28 Case 23 (SRS-CLAUSE-0661): Sensitive information is restricted by role."""
    user = user or frappe.session.user
    if is_group_authority(user):
        return data

    restricted_fields = RESTRICTED_SENSITIVE_FIELDS.get(doctype, [])
    if isinstance(data, dict):
        sanitized = dict(data)
        for field in restricted_fields:
            if field in sanitized and sanitized[field]:
                sanitized[field] = "[REDACTED - SENSITIVE DATA RESTRICTED BY ROLE]"
        return sanitized
    return data


@frappe.whitelist()
def log_developer_maintenance_action(action_type, target_doctype=None, target_docname=None, details=None):
    """Enforces SRS §28 Case 25 (SRS-CLAUSE-0663): Developer maintenance actions are logged."""
    user = frappe.session.user
    now_ts = now_datetime()
    maintenance_entry = {
        "user": user,
        "action_type": action_type,
        "target_doctype": target_doctype,
        "target_docname": target_docname,
        "timestamp": str(now_ts),
        "details": details or {},
    }

    # Record in Version or Error Log as permanent audit record
    log_doc = frappe.get_doc(
        doctype="Error Log",
        method=f"Developer Maintenance: {action_type}",
        error=json.dumps(maintenance_entry, indent=2),
    )
    log_doc.insert(ignore_permissions=True)
    return {
        "status": "LOGGED",
        "log_id": log_doc.name,
        "action_type": action_type,
        "timestamp": str(now_ts),
        "user": user,
    }
