"""Draft agreement register for the isolated synthetic lab."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, getdate

VALID_RETENTION_CLASSIFICATIONS = {
    "Permanent Statutory",
    "7 Years Statutory",
    "6 Years Contractual",
    "3 Years Operational",
    "1 Year Working",
    "Disposable Lab",
}

STANDARD_DOCUMENT_CATEGORIES = {
    "Corporate",
    "Finance",
    "HR",
    "Legal",
    "Operations",
    "Product",
    "Customer",
    "Vendor",
    "Compliance",
}


class AintrixAgreement(Document):
    def validate(self):
        if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
            frappe.throw(_("Agreements are restricted to the disposable lab."), frappe.PermissionError)
        if not (self.responsible_owner or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic agreement owner."))
        if not self.retention_classification:
            self.retention_classification = "7 Years Statutory"
        if self.retention_classification not in VALID_RETENTION_CLASSIFICATIONS:
            frappe.throw(_("Select an authorized retention classification."))
        effective, expiry = getdate(self.effective_date), getdate(self.expiry_date)
        if expiry < effective:
            frappe.throw(_("Expiry Date must be on or after Effective Date."))
        if self.renewal_date and not effective <= getdate(self.renewal_date) <= expiry:
            frappe.throw(_("Renewal Review Date must fall within the agreement period."))
        if self.renewal_owner and not self.renewal_owner.endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic renewal owner."))
        if self.renewal_reviewed and not self.renewal_date:
            frappe.throw(_("Set the renewal review date before marking the review complete."))
        days = self.notice_days or 0
        if not 0 <= days <= (expiry - effective).days:
            frappe.throw(_("Notice Period must fall within the agreement duration."))
        self.notice_due_date = add_days(expiry, -days) if days else None
        previous = self.get_doc_before_save()
        if previous and previous.company != self.company:
            frappe.throw(_("Company cannot change after an agreement is created."))

    def on_trash(self):
        frappe.throw(_("Archive agreements to retain their history."))


@frappe.whitelist()
def get_agreement_download_history(agreement):
    if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
        raise frappe.PermissionError
    from aintrix_os.aintrix_os.doctype.aintrix_agreement_revision.aintrix_agreement_revision import (
        get_download_history,
    )
    return get_download_history(agreement=agreement)

