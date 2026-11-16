"""Keep restricted registry references out of publicly readable File records."""

import frappe
from frappe import _
from frappe.utils import cint


def require_private_registry_file(doc, method=None):
    if doc.attached_to_doctype == "Aintrix Entity Profile" and not cint(doc.is_private):
        frappe.throw(_("Attachments linked to an entity profile must be private."))
