"""Synthetic access review records with no connection to permission grants."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime


def is_expired(valid_until, as_of=None):
    """Validity includes the stated end date in the site's calendar."""
    return getdate(valid_until) < getdate(as_of)


class AintrixAccessProposal(Document):
    def validate(self):
        if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
            frappe.throw(_("Access proposals are restricted to the disposable lab."), frappe.PermissionError)
        if not (self.principal or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic user."))
        if getdate(self.valid_until) < getdate(self.valid_from):
            frappe.throw(_("Valid Until must be on or after Valid From."))

        previous = self.get_doc_before_save()
        if previous and previous.withdrawn:
            frappe.throw(_("Withdrawn proposals cannot be edited."))
        if previous and is_expired(previous.valid_until):
            if getdate(previous.valid_until) != getdate(self.valid_until) or getdate(previous.valid_from) != getdate(self.valid_from):
                frappe.throw(_("Expired proposal dates cannot change. Create a new proposal instead."))
        if previous and previous.review_status == "Reviewed":
            fields = ("company", "principal", "purpose", "review_status")
            dates = ("valid_from", "valid_until")
            if any(self.get(field) != previous.get(field) for field in fields) or any(
                getdate(self.get(field)) != getdate(previous.get(field)) for field in dates
            ):
                frappe.throw(_("Reviewed proposals can only be withdrawn."))
            self.reviewed_at = previous.reviewed_at
        elif self.review_status == "Reviewed":
            if not previous or self.withdrawn or is_expired(self.valid_until):
                frappe.throw(_("Save a pending, unexpired proposal before reviewing it."))
            self.reviewed_at = now_datetime()
        else:
            self.review_status = "Pending"
            self.reviewed_at = None

    def on_trash(self):
        frappe.throw(_("Withdraw access proposals to retain their history."))
