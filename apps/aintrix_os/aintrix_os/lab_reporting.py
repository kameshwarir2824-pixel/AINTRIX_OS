"""Read authorization and bounded date helpers for synthetic lab reporting."""

import frappe
import json
from hashlib import sha256
from pathlib import Path
from frappe import _
from frappe.utils import getdate

from aintrix_os.lab_commercial import SITE


def require_lab_reporting():
    if frappe.local.site != SITE or frappe.session.user != "Administrator":
        raise frappe.PermissionError


@frappe.whitelist(methods=["GET"])
def environment_identity():
    """Fail-closed preflight for browser tests before disposable-site writes."""
    require_lab_reporting()
    baseline = json.loads((Path(frappe.get_site_path()).parent / "aintrix-phase2.localhost/site_config.json").read_text())
    database = frappe.db.sql("select database()")[0][0]
    apps = frappe.get_installed_apps()
    if (database != frappe.conf.db_name or database == baseline["db_name"]
            or not {"frappe", "erpnext", "aintrix_os"}.issubset(apps) or not frappe.are_emails_muted()):
        frappe.throw("Disposable environment identity or isolation check failed.", frappe.PermissionError)
    return {"site": frappe.local.site, "role": "disposable-synthetic", "apps": apps,
            "database_fingerprint": sha256(database.encode()).hexdigest(), "baseline_distinct": True}


def company_scope(company, scope="Company"):
    require_lab_reporting()
    if scope == "Group" and not company:
        return ["in", frappe.get_list("Company", pluck="name", limit=0)]
    if scope != "Company" or not company:
        frappe.throw(_("Select a Company or the synthetic Group view."))
    frappe.get_doc("Company", company).check_permission("read")
    return company


def reporting_dates(from_date, to_date):
    if not from_date or not to_date:
        frappe.throw(_("Enter both reporting dates."))
    start, end = getdate(from_date), getdate(to_date)
    if start > end:
        frappe.throw(_("From Date must be on or before To Date."))
    return start, end
