"""Read proposal review status without provisioning access."""

from collections import Counter
import json

import frappe
from frappe import _
from frappe.utils import getdate

from aintrix_os.lab_reporting import company_scope
from aintrix_os.report_exports import download_report


@frappe.whitelist(methods=["GET"])
def get_review(company, state="All", text=None, principal=None):
    company_scope(company)
    states = ("Pending", "Reviewed", "Rejected", "Expired", "Withdrawn")
    if state not in ("All", *states):
        frappe.throw(_("Select a review state."))
    today = getdate()
    filters = {"company": company}
    if principal:
        filters["principal"] = principal
    if text and len(text) > 200:
        frappe.throw("Limit search text to 200 characters.")
    rows = frappe.get_list(
        "Aintrix Access Proposal",
        filters=filters,
        or_filters={field: ["like", f"%{text}%"] for field in ("name", "purpose", "principal", "requester")} if text else None,
        fields=[
            "name", "company", "requester", "principal", "access_category", "purpose",
            "creation", "valid_from", "valid_until", "withdrawn", "review_status",
            "review_owner", "rejection_reason", "reviewed_at",
            "is_delegation", "delegator", "delegate", "delegated_capability"
        ],
        order_by="creation desc, name desc",
        limit=0,
    )
    events = {}
    if rows:
        events = {event.proposal: event for event in frappe.get_list(
            "Aintrix Proposal Expiry",
            filters={"proposal": ["in", [row.name for row in rows]]},
            fields=["name", "proposal", "evaluated_on"],
            limit=0,
        )}
    counts = Counter({key: 0 for key in states})
    history = {}
    if rows:
        versions = frappe.get_list(
            "Version",
            filters={"ref_doctype": "Aintrix Access Proposal", "docname": ["in", [row.name for row in rows]]},
            fields=["name", "docname", "owner", "creation", "data"],
            order_by="creation asc, name asc",
            limit=5001
        )
        if len(versions) > 5000:
            frappe.throw("Narrow the principal or search filter to at most 5,000 audit events.")
        for version in versions:
            changes = [
                change for change in json.loads(version.data).get("changed", [])
                if change[0] in ("review_status", "withdrawn", "valid_until", "rejection_reason", "review_owner")
            ]
            if changes:
                history.setdefault(version.docname, []).append({
                    "version": version.name,
                    "actor": version.owner,
                    "recorded_at": version.creation,
                    "changes": changes
                })
    delegation_count = 0
    for row in rows:
        if row.withdrawn:
            row.state = "Withdrawn"
        elif row.review_status == "Rejected":
            row.state = "Rejected"
        elif getdate(row.valid_until) < today:
            row.state = "Expired"
        else:
            row.state = "Reviewed" if row.review_status == "Reviewed" else "Pending"
        row.age_days = (today - getdate(row.creation)).days
        row.expiry_event = events.get(row.name)
        row.audit_events = history.get(row.name, [])
        counts[row.state] += 1
        if row.is_delegation:
            delegation_count += 1

    scheduled = frappe.db.get_value("Scheduled Job Type", {
        "method": "aintrix_os.aintrix_os.doctype.aintrix_proposal_expiry.aintrix_proposal_expiry.record_expired_proposals",
    }, ["frequency", "last_execution"], as_dict=True)

    return {
        "counts": counts,
        "delegation_count": delegation_count,
        "rows": [row for row in rows if state == "All" or row.state == state],
        "evaluator": scheduled
    }


@frappe.whitelist(methods=["GET"])
def export_review(company, state="All", text=None, principal=None, file_type="CSV"):
    result = get_review(company, state, text, principal)
    frappe.permissions.can_export("Aintrix Access Proposal", raise_exception=True)
    columns = [
        "Proposal", "Requester", "Proposed User", "Company", "Category",
        "State", "Age days", "Valid Until", "Reviewed At", "Review Owner",
        "Rejection Reason", "Is Delegation", "Delegated Capability", "Recorded Audit Events"
    ]
    data = [
        [
            row.name, row.requester, row.principal, row.company, row.access_category,
            row.state, row.age_days, row.valid_until, row.reviewed_at, row.review_owner,
            row.rejection_reason or "", 1 if row.is_delegation else 0, row.delegated_capability or "",
            len(row.audit_events)
        ]
        for row in result["rows"]
    ]
    download_report("Access Proposal Review", columns, data, file_type)
