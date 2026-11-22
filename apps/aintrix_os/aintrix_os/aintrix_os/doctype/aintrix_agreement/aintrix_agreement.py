"""Draft agreement and template register for the isolated synthetic lab."""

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

STANDARD_AGREEMENT_TYPES = {
    "Inter-company",
    "Loan",
    "Service",
    "Employment",
    "Consultancy",
    "Client",
    "Vendor",
    "NDA",
    "Shareholder",
    "Board resolutions",
    "Governance documents",
}

VALID_TEMPLATE_STATUSES = {"Draft", "Approved", "Retired"}
VALID_AGREEMENT_STATUSES = {"Draft", "Executed", "Archived"}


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
        if self.agreement_type and self.agreement_type not in STANDARD_AGREEMENT_TYPES:
            frappe.throw(_("Select an authorized agreement type."))
        if self.agreement_status not in VALID_AGREEMENT_STATUSES:
            frappe.throw(_("Select an authorized agreement status."))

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

        # Template validations
        if self.is_template:
            if not self.template_status:
                self.template_status = "Draft"
            if self.template_status not in VALID_TEMPLATE_STATUSES:
                frappe.throw(_("Select an authorized template status."))
            if self.template_status == "Approved" and not (self.approval_record or "").strip():
                frappe.throw(_("Approved templates must record approval history."))

        previous = self.get_doc_before_save()
        if previous:
            if previous.company != self.company:
                frappe.throw(_("Company cannot change after an agreement is created."))

            # Template lifecycle immutability
            if previous.is_template and previous.template_status == "Retired" and self.template_status != "Retired":
                frappe.throw(_("Retired templates cannot be reinstated."))

            # Execution immutability
            if previous.agreement_status == "Executed":
                if self.agreement_status == "Draft":
                    frappe.throw(_("Executed agreements cannot be reverted to Draft."))
                if self.agreement_status != "Archived":
                    immutable_fields = [
                        "title",
                        "company",
                        "counterparty",
                        "effective_date",
                        "expiry_date",
                        "category",
                        "agreement_type",
                        "retention_classification",
                    ]
                    for field in immutable_fields:
                        if getattr(previous, field, None) != getattr(self, field, None):
                            frappe.throw(_("Executed agreements cannot be silently modified."))

    def on_trash(self):
        if self.retention_classification in {"Permanent Statutory", "7 Years Statutory"}:
            frappe.throw(_("Statutory and critical evidence agreements cannot be deleted."))
        frappe.throw(_("Archive agreements to retain their history."))


@frappe.whitelist()
def get_agreement_download_history(agreement):
    if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
        raise frappe.PermissionError
    from aintrix_os.aintrix_os.doctype.aintrix_agreement_revision.aintrix_agreement_revision import (
        get_download_history,
    )
    return get_download_history(agreement=agreement)
