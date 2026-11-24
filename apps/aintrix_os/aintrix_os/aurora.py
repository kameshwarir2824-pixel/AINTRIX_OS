"""Presentation context. Existing lab and document permissions remain authoritative."""
import frappe
from aintrix_os.lab_reporting import require_lab_reporting


def has_app_permission():
    return (frappe.local.site == "aintrix-phase2-workflow.localhost"
            and frappe.session.user == "Administrator")


@frappe.whitelist(methods=["GET"])
def get_context():
    require_lab_reporting()
    from aintrix_os.aintrix_os.page.aintrix_home.aintrix_home import get_modules
    modules = get_modules()
    return {"modules": modules, "companies": frappe.get_list("Company", pluck="name", limit=0),
            "can_create_lead": bool(frappe.has_permission("Lead", "create")),
            "can_export_pipeline": bool(frappe.has_permission("Opportunity", "export")),
            "environment": "Isolated development · synthetic data"}
