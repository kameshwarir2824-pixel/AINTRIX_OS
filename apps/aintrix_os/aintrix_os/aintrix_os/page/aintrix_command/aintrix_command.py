"""Company-filtered counts over installed synthetic-lab modules."""

import frappe
import json
from hashlib import sha256
from frappe.utils import today

from aintrix_os.lab_reporting import company_scope, reporting_dates


@frappe.whitelist(methods=["GET"])
def get_summary(company=None, scope="Company", from_date=None, to_date=None):
    companies = company_scope(company, scope)
    window = {}
    if from_date or to_date:
        start, end = reporting_dates(from_date, to_date)
        window["creation"] = ["between", [f"{start} 00:00:00", f"{end} 23:59:59.999999"]]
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
        ("Native active GL entries", "GL Entry", {"is_cancelled": 0}),
        ("Retained import validations (not postings)", "Aintrix Financial Import", {}),
        ("Vendor reviews", "Aintrix Vendor Review", {}),
        ("Capacity allocation history events", "Aintrix Capacity Allocation", {}),
        ("Funding intake awaiting review", "Aintrix Funding Request", {"status": "Ready for Review"}),
        ("Open native Tasks", "Task", {"status": ["not in", ["Completed", "Cancelled"]]}),
        ("Active synthetic Employees", "Employee", {"status": "Active"}),
        ("Recorded person allocation history events", "Aintrix Capacity Allocation", {"employee": ["is", "set"]}),
        ("Continuity reviews due", "Aintrix Continuity Record", {"review_date": ["<=", as_of]}),
    ]
    installed = set(frappe.get_list(
        "DocType", filters={"name": ["in", sorted({doctype for _, doctype, _ in panels})]}, pluck="name", limit=0,
    ))
    result = []
    activity = []
    for label, doctype, extra in panels:
        if doctype not in installed:
            result.append({"label": label, "available": False})
            continue
        if not frappe.has_permission(doctype, "read"):
            continue
        company_field = "source_company" if doctype == "Aintrix Funding Request" else "company"
        filters = {company_field: companies, **extra, **window}
        if doctype == "Aintrix Continuity Record":
            predecessors = frappe.get_list(doctype, filters={"company": companies, "supersedes": ["is", "set"]},
                pluck="supersedes", limit=5001)
            if len(predecessors) > 5000:
                frappe.throw("Narrow the Company scope to at most 5,000 continuity revisions.")
            if predecessors:
                filters["name"] = ["not in", predecessors]
        result.append({"label": label, "doctype": doctype, "filters": filters, "count": frappe.db.count(doctype, filters)})
        recent = frappe.get_list(
            doctype, filters=filters, fields=["name", "modified"], order_by="modified desc, name desc", limit=1,
        )
        if recent:
            activity.append({"doctype": doctype, **recent[0]})
    activity.sort(key=lambda row: (row["modified"], row["doctype"], row["name"]), reverse=True)
    return {"as_of": as_of, "scope": scope, "panels": result, "recent": activity[:5]}


@frappe.whitelist(methods=["POST"])
def summarize_company(company, from_date=None, to_date=None):
    data = get_summary(company, from_date=from_date, to_date=to_date)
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


@frappe.whitelist(methods=["GET"])
def verify_summary(name):
    from aintrix_os.lab_reporting import require_lab_reporting

    require_lab_reporting()
    record = frappe.get_doc("Aintrix Summary Audit", name)
    record.check_permission("read")
    snapshot = json.loads(record.source_snapshot)
    valid = isinstance(snapshot, list) and all(
        isinstance(row, dict) and set(row) == {"label", "count"}
        and isinstance(row["label"], str) and isinstance(row["count"], int) and row["count"] >= 0
        for row in snapshot
    )
    prefix = "Synthetic counts as of "
    output = record.summary_text or ""
    valid = valid and record.engine == "Deterministic local mock" and output.startswith(prefix)
    if valid:
        date_text, separator, body = output[len(prefix):].partition(". ")
        try:
            from datetime import date

            valid = bool(separator) and date.fromisoformat(date_text).isoformat() == date_text
        except ValueError:
            valid = False
        expected = ". ".join(f'{row["label"]}: {row["count"]}' for row in snapshot) + "."
        valid = valid and body == expected
    canonical = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return {"audit": record.name, "matches_snapshot": bool(valid),
            "snapshot_sha256": sha256(canonical.encode()).hexdigest(), "recorded_at": record.creation}


@frappe.whitelist(methods=["GET"])
def get_cash_runway(company=None, scope="Company"):
    """Command Centre Cash runway indicator across latest budget scenarios."""
    companies = company_scope(company, scope)
    frappe.has_permission("Aintrix Budget Scenario", "read", throw=True)
    scenarios = frappe.get_list(
        "Aintrix Budget Scenario",
        filters={"company": ["in", companies]},
        fields=[
            "name",
            "company",
            "title",
            "scenario_type",
            "period_start",
            "period_end",
            "currency",
            "projected_closing_cash",
            "closing_cash_known",
            "cash_runway_status",
            "cash_runway_months",
            "previous_scenario",
        ],
        order_by="period_end desc, version_number desc",
        limit=1001,
    )
    superseded = {s.previous_scenario for s in scenarios if s.previous_scenario}
    latest = [s for s in scenarios if s.name not in superseded]
    return {
        "count": len(latest),
        "scenarios": [
            {
                "name": s.name,
                "company": s.company,
                "title": s.title,
                "scenario_type": s.scenario_type,
                "period_start": str(s.period_start),
                "period_end": str(s.period_end),
                "currency": s.currency,
                "closing_cash": s.projected_closing_cash if s.closing_cash_known else None,
                "closing_cash_known": bool(s.closing_cash_known),
                "cash_runway_status": s.cash_runway_status or ("Cash flow positive / Non-depleting" if s.closing_cash_known else "UNKNOWN (Closing cash unknown)"),
                "cash_runway_months": s.cash_runway_months,
            }
            for s in latest
        ],
    }


# Re-export Command Centre master APIs from command_centre.py
from aintrix_os.command_centre import (
    get_command_centre,
    get_financial_snapshot,
    get_venture_performance,
    get_risk_radar,
    get_attention_inbox,
    get_composite_health_score,
    export_command_centre,
    get_default_home_page,
)
