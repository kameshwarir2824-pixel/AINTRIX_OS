"""Synthetic critical-process and exercise records."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from aintrix_os.lab_commercial import SITE


class AintrixContinuityRecord(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            raise frappe.PermissionError
        if not (self.recovery_owner or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic recovery owner."))
        previous = self.get_doc_before_save()
        if previous and previous.company != self.company:
            frappe.throw(_("Continuity Company is fixed after creation."))
        if self.project:
            project = frappe.get_doc("Project", self.project)
            project.check_permission("read")
            if project.company != self.company:
                frappe.throw(_("Project must belong to the continuity Company."))
        if self.exercise_date:
            exercised = getdate(self.exercise_date)
            if exercised > getdate() or exercised > getdate(self.review_date):
                frappe.throw(_("The exercise must be completed before or on the next review date."))
            if not (self.exercise_outcome or "").strip():
                frappe.throw(_("Record the exercise outcome."))

    def on_trash(self):
        frappe.throw(_("Continuity history is retained for audit."))
