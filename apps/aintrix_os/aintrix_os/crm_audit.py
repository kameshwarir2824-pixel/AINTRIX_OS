"""Prospective native Lead change tracking in the disposable source only."""
import json
import frappe
from aintrix_os.lab_reporting import environment_identity, company_scope, reporting_dates
from aintrix_os.report_exports import download_report


def enable_source_history():
    if frappe.local.site != "aintrix-phase2-workflow.localhost":
        return
    previous_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        environment_identity()
        if not frappe.get_meta("Lead").track_changes:
            from frappe.custom.doctype.property_setter.property_setter import make_property_setter
            make_property_setter("Lead", None, "track_changes", "1", "Check", for_doctype=True)
    finally:
        frappe.set_user(previous_user)


@frappe.whitelist(methods=["GET"])
def get_history(company, from_date, to_date, owner=None):
    company_scope(company)
    start, end = reporting_dates(from_date, to_date)
    filters = {"company": company}
    if owner:
        filters["lead_owner"] = owner
    leads = frappe.get_list("Lead", filters=filters, fields=["name", "lead_owner"], limit=5001)
    if len(leads) > 5000:
        frappe.throw("Narrow the Company/owner to at most 5,000 Leads.")
    versions = frappe.get_list("Version", filters={"ref_doctype": "Lead", "docname": ["in", [row.name for row in leads]],
        "creation": ["between", [f"{start} 00:00:00", f"{end} 23:59:59.999999"]]},
        fields=["name", "docname", "owner", "creation", "data"], order_by="creation asc, name asc", limit=5001) if leads else []
    if len(versions) > 5000:
        frappe.throw("Narrow the reporting period to at most 5,000 Lead audit records.")
    rows, monthly = [], {}
    for version in versions:
        for field, previous, current in json.loads(version.data).get("changed", []):
            if field not in ("status", "lead_owner"):
                continue
            rows.append({"lead": version.docname, "version": version.name, "actor": version.owner,
                "recorded_at": version.creation, "field": field, "previous": previous, "current": current})
            if field == "status":
                month = str(version.creation)[:7]
                monthly[month] = monthly.get(month, 0) + 1
    enabled_at = frappe.db.get_value("Property Setter", {"doc_type": "Lead", "doctype_or_field": "DocType",
        "property": "track_changes", "value": "1"}, "creation")
    return {"rows": rows, "status_change_months": monthly, "company": company,
        "from_date": start, "to_date": end, "prospective_tracking_enabled": bool(frappe.get_meta("Lead").track_changes),
        "tracking_config_recorded_at": enabled_at, "historical_completeness_established": False,
        "owner_filter_meaning": "Current Lead owner; recorded actors are shown separately"}


@frappe.whitelist(methods=["GET"])
def export_history(company, from_date, to_date, owner=None, file_type="CSV"):
    result = get_history(company, from_date, to_date, owner)
    frappe.permissions.can_export("Lead", raise_exception=True)
    download_report("Recorded Lead Qualification Changes", ["Lead", "Version", "Recorded actor", "Recorded at", "Field", "Previous", "Current"],
        [[row["lead"], row["version"], row["actor"], row["recorded_at"], row["field"], row["previous"], row["current"]]
         for row in result["rows"]], file_type)
