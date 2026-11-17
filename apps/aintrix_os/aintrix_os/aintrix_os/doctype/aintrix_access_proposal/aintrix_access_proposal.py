"""Synthetic access review records with no connection to permission grants."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class AintrixAccessProposal(Document):
    def validate(self):
        if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
            frappe.throw(_("Access proposals are restricted to the disposable lab."), frappe.PermissionError)
        if self.principal == "Administrator" or not self.principal.endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic user."))
        if getdate(self.valid_until) < getdate(self.valid_from):
            frappe.throw(_("Valid Until must be on or after Valid From."))

        previous = self.get_doc_before_save()
        if previous and previous.withdrawn:
            frappe.throw(_("Withdrawn proposals cannot be edited."))

    def on_trash(self):
        frappe.throw(_("Withdraw access proposals to retain their history."))
