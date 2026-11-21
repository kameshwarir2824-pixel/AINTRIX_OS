"""Dedicated decision register for corporate and operational governance."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from aintrix_os.lab_commercial import SITE


class AintrixDecisionRecord(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            raise frappe.PermissionError
        if not (self.decision_maker or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic decision-maker."))
        if self.implementation_owner and not self.implementation_owner.endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic implementation owner."))
        if not (self.description or "").strip():
            frappe.throw(_("Enter a decision description."))
        if not (self.reason_for_decision or "").strip():
            frappe.throw(_("Enter the reason for this decision."))
        if not (self.alternatives_considered or "").strip():
            frappe.throw(_("Record the alternatives considered."))
        if self.review_date and self.date_approved and getdate(self.review_date) < getdate(self.date_approved):
            frappe.throw(_("Review date must be on or after approval date."))
        if self.meeting_record:
            meeting = frappe.get_doc("Aintrix Meeting Record", self.meeting_record)
            if meeting.company != self.company:
                frappe.throw(_("Meeting Record must belong to the affected Company."))
        if self.follow_up_task:
            task = frappe.get_doc("Task", self.follow_up_task)
            if task.company != self.company:
                frappe.throw(_("Follow-up Task must belong to the affected Company."))
        previous = self.get_doc_before_save()
        if previous and previous.company != self.company:
            frappe.throw(_("Affected Company is fixed after creation."))

    def before_insert(self):
        if not self.decision_id and self.name:
            self.decision_id = self.name

    def after_insert(self):
        if not self.decision_id:
            frappe.db.set_value(self.doctype, self.name, "decision_id", self.name, update_modified=False)
            self.decision_id = self.name

    def on_trash(self):
        frappe.throw(_("Decision records are retained for audit and cannot be deleted."))
