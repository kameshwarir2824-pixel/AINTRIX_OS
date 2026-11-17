"""Read authorization and bounded date helpers for synthetic lab reporting."""

import frappe
from frappe import _
from frappe.utils import getdate

from aintrix_os.lab_commercial import SITE


def require_lab_reporting():
    if frappe.local.site != SITE or frappe.session.user != "Administrator":
        raise frappe.PermissionError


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
