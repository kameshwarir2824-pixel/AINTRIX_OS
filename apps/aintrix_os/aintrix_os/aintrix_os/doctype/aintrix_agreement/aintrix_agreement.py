"""Draft agreement register for the isolated synthetic lab."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class AintrixAgreement(Document):
    def validate(self):
        if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
            frappe.throw(_("Agreements are restricted to the disposable lab."), frappe.PermissionError)
        if not (self.responsible_owner or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic agreement owner."))
        effective, expiry = getdate(self.effective_date), getdate(self.expiry_date)
        if expiry < effective:
            frappe.throw(_("Expiry Date must be on or after Effective Date."))
        if self.renewal_date and not effective <= getdate(self.renewal_date) <= expiry:
            frappe.throw(_("Renewal Review Date must fall within the agreement period."))
        previous = self.get_doc_before_save()
        if previous and previous.company != self.company:
            frappe.throw(_("Company cannot change after an agreement is created."))

    def on_trash(self):
        frappe.throw(_("Archive agreements to retain their history."))
