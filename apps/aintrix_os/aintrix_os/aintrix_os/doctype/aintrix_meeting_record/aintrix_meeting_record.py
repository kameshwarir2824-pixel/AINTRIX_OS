"""Record synthetic meeting decisions and link native ERPNext follow-up Tasks."""

import frappe
from frappe import _
from frappe.model.document import Document

from aintrix_os.lab_commercial import SITE


class AintrixMeetingRecord(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            raise frappe.PermissionError
        if not (self.organizer or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic organizer."))
        for line in (self.participants or "").splitlines():
            user = line.strip()
            if user and (not user.endswith("@example.invalid") or not frappe.db.exists("User", user)):
                frappe.throw(_("Enter one existing synthetic participant login per line."))
        if self.status == "Recorded" and not (self.minutes or "").strip():
            frappe.throw(_("Enter minutes before recording the meeting."))
        if self.compliance_obligation:
            obligation = frappe.get_doc("Aintrix Compliance Obligation", self.compliance_obligation)
            obligation.check_permission("read")
            if obligation.company != self.company:
                frappe.throw(_("Compliance Obligation must belong to the meeting Company."))
        if self.follow_up_task:
            task = frappe.get_doc("Task", self.follow_up_task)
            task.check_permission("read")
            if task.company != self.company:
                frappe.throw(_("Follow-up Task must belong to the meeting Company."))
        previous = self.get_doc_before_save()
        if previous and previous.company != self.company:
            frappe.throw(_("Meeting Company is fixed after creation."))

    def on_trash(self):
        frappe.throw(_("Meeting records are retained for audit."))
