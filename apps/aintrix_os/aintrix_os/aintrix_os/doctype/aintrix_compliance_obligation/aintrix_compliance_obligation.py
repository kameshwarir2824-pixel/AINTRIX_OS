"""Synthetic compliance reviews have no statutory effect."""

import frappe
from frappe import _
from frappe.model.document import Document

from aintrix_os.lab_commercial import SITE


class AintrixComplianceObligation(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            raise frappe.PermissionError
        if not (self.responsible_owner or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic review owner."))
        if self.status == "Reviewed" and not (self.notes or "").strip():
            frappe.throw(_("Record review notes before marking an obligation reviewed."))
        previous = self.get_doc_before_save()
        if previous and previous.company != self.company:
            frappe.throw(_("Obligation Company is fixed after creation."))

    def on_trash(self):
        frappe.throw(_("Compliance review history is retained for audit."))
