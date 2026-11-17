"""Read proposal review status without provisioning access."""

from collections import Counter

import frappe
from frappe import _
from frappe.utils import getdate

from aintrix_os.lab_reporting import company_scope


@frappe.whitelist(methods=["GET"])
def get_review(company, state="All"):
    company_scope(company)
    states = ("Pending", "Reviewed", "Expired", "Withdrawn")
    if state not in ("All", *states):
        frappe.throw(_("Select a review state."))
    today = getdate()
    rows = frappe.get_list(
        "Aintrix Access Proposal", filters={"company": company},
        fields=["name", "creation", "valid_until", "withdrawn", "review_status", "reviewed_at"],
        order_by="creation desc, name desc", limit=0,
    )
    events = {}
    if rows:
        events = {event.proposal: event for event in frappe.get_list(
            "Aintrix Proposal Expiry", filters={"proposal": ["in", [row.name for row in rows]]},
            fields=["name", "proposal", "evaluated_on"], limit=0,
        )}
    counts = Counter({key: 0 for key in states})
    for row in rows:
        if row.withdrawn:
            row.state = "Withdrawn"
        elif getdate(row.valid_until) < today:
            row.state = "Expired"
        else:
            row.state = "Reviewed" if row.review_status == "Reviewed" else "Pending"
        row.age_days = (today - getdate(row.creation)).days
        row.expiry_event = events.get(row.name)
        counts[row.state] += 1
    scheduled = frappe.db.get_value("Scheduled Job Type", {
        "method": "aintrix_os.aintrix_os.doctype.aintrix_proposal_expiry.aintrix_proposal_expiry.record_expired_proposals",
    }, ["frequency", "last_execution"], as_dict=True)
    return {"counts": counts, "rows": [row for row in rows if state == "All" or row.state == state],
            "evaluator": scheduled}
