from decimal import Decimal

import frappe

from aintrix_os.lab_commercial import SITE


@frappe.whitelist(methods=["GET"])
def get_pipeline(company):
    if frappe.local.site != SITE or frappe.session.user != "Administrator":
        raise frappe.PermissionError
    frappe.get_doc("Company", company).check_permission("read")
    frappe.has_permission("Opportunity", "read", throw=True)
    filters = {"company": company, "status": ["not in", ["Closed", "Converted", "Lost"]]}
    rows = frappe.get_list(
        "Opportunity", filters=filters,
        fields=["name", "contact_display", "sales_stage", "currency", "opportunity_amount", "probability"],
        order_by="modified desc, name desc", limit=200,
    )
    for row in rows:
        row.weighted_estimate = Decimal(str(row.opportunity_amount or 0)) * Decimal(str(row.probability or 0)) / 100
    return {"count": frappe.db.count("Opportunity", filters), "rows": rows}
