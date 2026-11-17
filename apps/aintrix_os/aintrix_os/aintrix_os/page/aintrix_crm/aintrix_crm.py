from decimal import Decimal

import frappe

from aintrix_os.lab_commercial import SITE
from aintrix_os.lab_reporting import company_scope, reporting_dates
from frappe.utils import getdate


@frappe.whitelist(methods=["GET"])
def get_pipeline(company, from_date=None, to_date=None):
    company_scope(company)
    frappe.has_permission("Opportunity", "read", throw=True)
    filters = {"company": company, "status": ["not in", ["Closed", "Converted", "Lost"]]}
    if from_date or to_date:
        filters["transaction_date"] = ["between", reporting_dates(from_date, to_date)]
    rows = frappe.get_list(
        "Opportunity", filters=filters,
        fields=["name", "contact_display", "sales_stage", "currency", "opportunity_amount", "probability"],
        order_by="modified desc, name desc", limit=200,
    )
    due_dates = {}
    if rows:
        tasks = frappe.get_list("ToDo", filters={
            "reference_type": "Opportunity", "reference_name": ["in", [row.name for row in rows]],
            "allocated_to": "Administrator", "status": "Open",
        }, fields=["reference_name", "date"], order_by="date asc, name asc", limit=0)
        for task in tasks:
            due_dates.setdefault(task.reference_name, task.date)
    for row in rows:
        row.weighted_estimate = Decimal(str(row.opportunity_amount or 0)) * Decimal(str(row.probability or 0)) / 100
        row.next_follow_up = due_dates.get(row.name)
    return {"count": frappe.db.count("Opportunity", filters), "rows": rows}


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
