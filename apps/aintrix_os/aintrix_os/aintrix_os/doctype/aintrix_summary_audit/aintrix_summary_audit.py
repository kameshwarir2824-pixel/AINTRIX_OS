"""Immutable evidence for the local, count-only mock summary."""

import frappe
from frappe import _
from frappe.model.document import Document

from aintrix_os.lab_commercial import SITE


class AintrixSummaryAudit(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator" or not frappe.flags.aintrix_local_summary:
            raise frappe.PermissionError
        if not self.is_new():
            frappe.throw(_("Summary audit history is immutable."))

    def on_trash(self):
        frappe.throw(_("Summary audit history is retained."))
