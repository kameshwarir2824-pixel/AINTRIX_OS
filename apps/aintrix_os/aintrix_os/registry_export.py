"""Authorize registry background exports before submitting to the worker."""

import frappe
from frappe.desk import reportview
from frappe.utils import cint

from aintrix_os.lab_commercial import SITE
from aintrix_os.registry_files import private_lab_record

PROFILE = "Aintrix Entity Profile"


@frappe.whitelist()
def export_query():
    params = frappe.form_dict
    doctype = params.get("doctype")
    if frappe.local.site == SITE and private_lab_record(doctype) and frappe.session.user != "Administrator":
        raise frappe.PermissionError
    if doctype == PROFILE and cint(params.get("export_in_background")):
        frappe.has_permission(PROFILE, "read", throw=True)
        frappe.permissions.can_export(PROFILE, raise_exception=True)

    return reportview.export_query()
