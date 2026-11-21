"""Candidate and hiring pipeline records for synthetic recruitment governance."""

import frappe
from frappe import _
from frappe.model.document import Document

from aintrix_os.lab_commercial import SITE


class AintrixCandidateRecord(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            raise frappe.PermissionError
        if not (self.candidate_name or "").strip():
            frappe.throw(_("Enter a candidate name."))
        if self.department and frappe.db.get_value("Department", self.department, "company") != self.company:
            frappe.throw(_("Department must belong to the Candidate Company."))
        if self.hiring_stage == "Interview" and not (self.interview_records or "").strip():
            frappe.throw(_("Record interview notes before moving candidate to Interview stage."))
        if self.offer_status in {"Accepted", "Pending Response"} and not self.compensation_offered:
            frappe.throw(_("Enter compensation offered before extending or accepting an offer."))
        if self.onboarding_status == "Completed":
            self.hiring_stage = "Onboarding Completed"
        if self.converted_employee:
            emp_co = frappe.db.get_value("Employee", self.converted_employee, "company")
            if emp_co != self.company:
                frappe.throw(_("Converted Employee must belong to the Candidate Company."))
        previous = self.get_doc_before_save()
        if previous and previous.company != self.company:
            frappe.throw(_("Candidate Company is fixed after creation."))

    def on_trash(self):
        frappe.throw(_("Recruitment history is retained for audit."))
