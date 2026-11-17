"""Company-filtered counts over installed synthetic-lab modules."""

import frappe
from frappe.utils import today

from aintrix_os.lab_commercial import SITE


@frappe.whitelist(methods=["GET"])
def get_summary(company):
    if frappe.local.site != SITE or frappe.session.user != "Administrator":
        raise frappe.PermissionError
    frappe.get_doc("Company", company).check_permission("read")
    as_of = today()
    panels = [
        ("Entity profiles", "Aintrix Entity Profile", {}),
        ("Pending access reviews", "Aintrix Access Proposal", {
            "review_status": "Pending", "withdrawn": 0, "valid_until": [">=", as_of],
        }),
        ("Due agreement renewals", "Aintrix Agreement", {
            "agreement_status": "Draft", "renewal_reviewed": 0, "renewal_date": ["<=", as_of],
        }),
        ("Strategic goals", "Aintrix Strategic Goal", {}),
        ("KPI measurement events", "Aintrix Goal Measurement", {}),
        ("Synthetic budget scenario versions", "Aintrix Budget Scenario", {}),
        ("Open risks", "Aintrix Operations Issue", {"kind": "Risk", "status": ["!=", "Resolved"]}),
        ("Open blockers", "Aintrix Operations Issue", {"kind": "Blocker", "status": ["!=", "Resolved"]}),
        ("Active opportunities", "Opportunity", {"status": ["not in", ["Lost", "Closed", "Converted"]]}),
        ("Draft purchase requests", "Material Request", {"material_request_type": "Purchase", "docstatus": 0}),
        ("Due compliance reviews", "Aintrix Compliance Obligation", {"status": "Pending", "due_date": ["<=", as_of]}),
        ("Meetings with follow-up Tasks", "Aintrix Meeting Record", {"follow_up_task": ["is", "set"]}),
    ]
    result = []
    activity = []
    for label, doctype, extra in panels:
        if not frappe.db.exists("DocType", doctype):
            result.append({"label": label, "available": False})
            continue
        if not frappe.has_permission(doctype, "read"):
            continue
        filters = {"company": company, **extra}
        result.append({"label": label, "doctype": doctype, "filters": filters, "count": frappe.db.count(doctype, filters)})
        recent = frappe.get_list(
            doctype, filters=filters, fields=["name", "modified"], order_by="modified desc, name desc", limit=1,
        )
        if recent:
            activity.append({"doctype": doctype, **recent[0]})
    activity.sort(key=lambda row: (row["modified"], row["doctype"], row["name"]), reverse=True)
    return {"as_of": as_of, "panels": result, "recent": activity[:5]}


@frappe.whitelist(methods=["POST"])
def summarize_company(company):
    data = get_summary(company)
    snapshot = [{"label": row["label"], "count": row["count"]} for row in data["panels"] if "count" in row]
    sentences = [f'{row["label"]}: {row["count"]}' for row in snapshot]
    output = f'Synthetic counts as of {data["as_of"]}. ' + ". ".join(sentences) + "."
    frappe.flags.aintrix_local_summary = True
    try:
        record = frappe.get_doc(
            doctype="Aintrix Summary Audit", company=company, engine="Deterministic local mock",
            source_snapshot=frappe.as_json(snapshot), summary_text=output,
        ).insert()
    finally:
        frappe.flags.pop("aintrix_local_summary", None)
    return {"audit": record.name, "summary": record.summary_text}
