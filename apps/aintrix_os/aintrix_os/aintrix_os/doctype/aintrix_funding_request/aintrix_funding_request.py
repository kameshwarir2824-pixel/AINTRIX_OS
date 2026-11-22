"""Synthetic funding intake records with no approval or posting integration."""

from math import isfinite

import frappe
from frappe import _
from frappe.model.document import Document

from aintrix_os.lab_commercial import SITE


class AintrixFundingRequest(Document):
    def validate(self):
        if not getattr(frappe.flags, "in_funding_governance", False):
            if frappe.local.site != SITE or frappe.session.user != "Administrator":
                raise frappe.PermissionError
            if self.status not in ("Draft", "Ready for Review"):
                frappe.throw(_("Funding intake cannot approve, post or transfer funds."))
        if self.source_company == self.destination_company:
            frappe.throw(_("Source and destination Companies must differ."))
        if self.amount is None or not isfinite(self.amount) or self.amount <= 0:
            frappe.throw(_("Requested amount must be finite and positive."))
        if not (self.purpose or "").strip():
            frappe.throw(_("Enter the synthetic funding purpose."))
        previous = self.get_doc_before_save()
        if previous and previous.status == "Ready for Review" and not getattr(frappe.flags, "in_funding_governance", False):
            frappe.throw(_("Review-ready intake is retained for audit."))
        if not previous and self.status not in ("Draft",):
            frappe.throw(_("New funding intake must start Draft."))
        if self.status == "Ready for Review" and not (self.evidence_reference or "").strip():
            frappe.throw(_("Record an evidence reference before marking the intake ready."))

    def on_trash(self):
        frappe.throw(_("Funding intake history is retained for audit."))
