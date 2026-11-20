from decimal import Decimal
from collections import Counter, defaultdict

import frappe

from aintrix_os.lab_commercial import SITE
from aintrix_os.lab_reporting import company_scope, reporting_dates
from frappe.utils import getdate
from aintrix_os.report_exports import download_report


@frappe.whitelist(methods=["GET"])
def get_pipeline(company, from_date=None, to_date=None, owner=None):
    company_scope(company)
    frappe.has_permission("Opportunity", "read", throw=True)
    filters = {"company": company}
    lead_filters = {"company": company}
    if owner:
        filters["opportunity_owner"] = owner
        lead_filters["lead_owner"] = owner
    if from_date or to_date:
        start, end = reporting_dates(from_date, to_date)
        filters["transaction_date"] = ["between", [start, end]]
        lead_filters["creation"] = ["between", [f"{start} 00:00:00", f"{end} 23:59:59.999999"]]
    opportunities = frappe.get_list(
        "Opportunity", filters=filters,
        fields=["name", "contact_display", "sales_stage", "currency", "opportunity_amount", "probability",
                "status", "opportunity_owner", "opportunity_from", "party_name", "transaction_date", "expected_closing"],
        order_by="modified desc, name desc", limit=5001,
    )
    leads = frappe.get_list("Lead", filters=lead_filters, fields=["name", "status"], limit=5001)
    if len(opportunities) > 5000 or len(leads) > 5000:
        frappe.throw("Narrow the Company, owner or date filters to at most 5,000 records.")
    rows = [row for row in opportunities if row.status not in ("Closed", "Converted", "Lost")]
    due_dates = {}
    tasks = []
    if opportunities:
        tasks = frappe.get_list("ToDo", filters={
            "reference_type": "Opportunity", "reference_name": ["in", [row.name for row in opportunities]],
            "allocated_to": "Administrator",
        }, fields=["name", "reference_name", "date", "status", "modified"], order_by="date asc, name asc", limit=10001)
        if len(tasks) > 10000:
            frappe.throw("Narrow the filters to at most 10,000 follow-up records.")
        for task in tasks:
            if task.status == "Open":
                due_dates.setdefault(task.reference_name, task.date)
    stage_totals = defaultdict(lambda: {"count": 0, "weighted_estimate": Decimal(0)})
    forecast_totals = defaultdict(lambda: {"count": 0, "weighted_estimate": Decimal(0)})
    for row in rows:
        row.weighted_estimate = Decimal(str(row.opportunity_amount or 0)) * Decimal(str(row.probability or 0)) / 100
        row.next_follow_up = due_dates.get(row.name)
        total = stage_totals[(row.sales_stage or "No stage", row.currency or "Unspecified currency")]
        total["count"] += 1
        total["weighted_estimate"] += row.weighted_estimate
        forecast = forecast_totals[(str(row.expected_closing)[:7] if row.expected_closing else "Closing date unknown", row.currency or "Unspecified currency")]
        forecast["count"] += 1
        forecast["weighted_estimate"] += row.weighted_estimate
    today = getdate()
    return {
        "count": len(rows), "rows": rows,
        "lead_statuses": dict(Counter(row.status for row in leads)),
        "linked_leads": len({row.party_name for row in opportunities if row.opportunity_from == "Lead"}),
        "opportunity_statuses": dict(Counter(row.status for row in opportunities)),
        "stages": [{"stage": stage, "currency": currency, **total} for (stage, currency), total in sorted(stage_totals.items())],
        "forecasts": [{"closing_month": month, "currency": currency, **total} for (month, currency), total in sorted(forecast_totals.items())],
        "qualification_history_available": bool(frappe.get_meta("Lead").track_changes),
        "follow_ups": tasks,
        "follow_up_counts": {
            "due_today": sum(bool(row.status == "Open" and row.date and getdate(row.date) == today) for row in tasks),
            "overdue": sum(bool(row.status == "Open" and row.date and getdate(row.date) < today) for row in tasks),
            "completed": sum(row.status == "Closed" for row in tasks),
        },
    }


@frappe.whitelist(methods=["GET"])
def export_pipeline(company, file_type="CSV", from_date=None, to_date=None, owner=None):
    result = get_pipeline(company, from_date, to_date, owner)
    frappe.permissions.can_export("Opportunity", raise_exception=True)
    download_report("CRM Pipeline", ["Opportunity", "Stage", "Owner", "Currency", "Value", "Probability", "Weighted estimate"],
                    [[row.name, row.sales_stage, row.opportunity_owner, row.currency, row.opportunity_amount,
                      row.probability, row.weighted_estimate] for row in result["rows"]], file_type)


@frappe.whitelist(methods=["POST"])
def record_follow_up(opportunity, due_date):
    if frappe.local.site != SITE or frappe.session.user != "Administrator" or not frappe.are_emails_muted():
        raise frappe.PermissionError
    record = frappe.get_doc("Opportunity", opportunity, for_update=True)
    record.check_permission("write")
    company_scope(record.company)
    if record.status in ("Lost", "Closed", "Converted"):
        frappe.throw("Only active opportunities accept follow-ups.")
    if not due_date or getdate(due_date) < getdate():
        frappe.throw("Enter a current or future follow-up date.")
    filters = {
        "reference_type": "Opportunity", "reference_name": opportunity, "allocated_to": "Administrator",
        "description": "AINTRIX synthetic follow-up", "date": getdate(due_date), "status": "Open",
    }
    existing = frappe.db.get_value("ToDo", filters, "name", for_update=True)
    return existing or frappe.get_doc(doctype="ToDo", **filters).insert().name
