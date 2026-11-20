"""Readiness previews and permanently disabled governed actions in this lab."""
import frappe
from frappe.utils import cint
from aintrix_os.lab_reporting import require_lab_reporting, company_scope

RESOURCE_POLICY = {
    "Aintrix Access Proposal": {"adrs": ["ADR-0002"], "actions": ["Grant", "Revoke"]},
    "Aintrix Funding Request": {"adrs": ["ADR-0003", "ADR-0004"], "actions": ["Approve", "Post", "Transfer"]},
}


@frappe.whitelist(methods=["GET"])
def preview(doctype, name):
    require_lab_reporting()
    if doctype not in RESOURCE_POLICY:
        frappe.throw("Select a supported governance resource.")
    record = frappe.get_doc(doctype, name)
    record.check_permission("read")
    policy = RESOURCE_POLICY[doctype]
    result = {"resource": record.name, "doctype": doctype, "enabled": False,
              "pending_decisions": policy["adrs"], "disabled_actions": policy["actions"],
              "business_authority_verified": False, "modified": record.modified}
    if doctype == "Aintrix Access Proposal":
        company_scope(record.company)
        result.update(review_status=record.review_status, withdrawn=record.withdrawn,
            matching_company_permission_records=frappe.db.count("User Permission", {
                "user": record.principal, "allow": "Company", "for_value": record.company}),
            effective_access_evaluated=False)
    else:
        company_scope(record.source_company)
        company_scope(record.destination_company)
        source_currency = frappe.db.get_value("Company", record.source_company, "default_currency")
        destination_currency = frappe.db.get_value("Company", record.destination_company, "default_currency")
        result.update(status=record.status, requested_currency=record.currency,
            source_currency=source_currency, destination_currency=destination_currency,
            currency_matches_both_companies=record.currency == source_currency == destination_currency,
            conversion_performed=False, evidence_reference_present=bool((record.evidence_reference or "").strip()))
    return result


@frappe.whitelist(methods=["POST"])
def execute(doctype, name, action):
    data = preview(doctype, name)
    if action not in data["disabled_actions"]:
        frappe.throw("Select a supported governed action.")
    # No runtime approval flag or client-provided identity can activate this adapter.
    frappe.throw("Governed execution is disabled pending approved policy and authority.", frappe.PermissionError)


def deny_unapproved_posting(doc, method=None):
    """Normal native API/worker lifecycle paths cannot finalize lab transactions."""
    if frappe.local.site not in ("aintrix-phase2-workflow.localhost", "aintrix-capacity-calendar-recovery.localhost"):
        return
    if doc.doctype in ("GL Entry", "Payment Ledger Entry", "Stock Ledger Entry"):
        frappe.throw("Ledger writes are disabled in this synthetic lab.", frappe.PermissionError)
    if cint(doc.docstatus) != 0:
        frappe.throw("Transaction submission is disabled in this synthetic lab pending approved policy.", frappe.PermissionError)


def deny_company_permission_change(doc, method=None):
    if frappe.local.site not in ("aintrix-phase2-workflow.localhost", "aintrix-capacity-calendar-recovery.localhost"):
        return
    previous = frappe.db.get_value("User Permission", doc.name, "allow") if doc.name else None
    if doc.allow == "Company" or previous == "Company":
        frappe.throw("Company permission grants and revocations are disabled pending approved policy.", frappe.PermissionError)


def _guard_bulk_company_permissions(doctype):
    # Native bulk methods delete directly, so Document events alone are insufficient.
    if frappe.local.site in ("aintrix-phase2-workflow.localhost", "aintrix-capacity-calendar-recovery.localhost") and doctype == "Company":
        frappe.throw("Company permission grants and revocations are disabled pending approved policy.", frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
def clear_user_permissions(user, for_doctype):
    frappe.only_for("System Manager")
    _guard_bulk_company_permissions(for_doctype)
    from frappe.core.doctype.user_permission.user_permission import clear_user_permissions as native_clear
    return native_clear(user, for_doctype)


@frappe.whitelist(methods=["POST"])
def add_user_permissions(data):
    frappe.only_for("System Manager")
    data = frappe.parse_json(data) if isinstance(data, str) else data
    if not isinstance(data, dict):
        frappe.throw("Permission data must be an object.")
    _guard_bulk_company_permissions(data.get("doctype"))
    from frappe.core.doctype.user_permission.user_permission import add_user_permissions as native_add
    return native_add(data)
