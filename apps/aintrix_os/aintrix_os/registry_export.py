"""Authorize registry background exports before submitting to the worker."""

import frappe
from frappe.desk import reportview
from frappe.utils import cint

PROFILE = "Aintrix Entity Profile"


@frappe.whitelist()
def export_query():
    params = frappe.form_dict
    if params.get("doctype") == PROFILE and cint(params.get("export_in_background")):
        frappe.has_permission(PROFILE, "read", throw=True)
        frappe.permissions.can_export(PROFILE, raise_exception=True)

    return reportview.export_query()
