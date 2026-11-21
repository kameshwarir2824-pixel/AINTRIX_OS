"""Employee performance review records for synthetic HR governance."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from aintrix_os.lab_commercial import SITE


class AintrixPerformanceReview(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            raise frappe.PermissionError
        if not self.employee:
            frappe.throw(_("Select an Employee."))
        emp = frappe.get_doc("Employee", self.employee)
        self.employee_name = emp.employee_name
        if emp.company != self.company:
            frappe.throw(_("Employee must belong to the selected Company."))
        if self.department and frappe.db.get_value("Department", self.department, "company") != self.company:
            frappe.throw(_("Department must belong to the selected Company."))
        if not (self.reviewer or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic reviewer."))
        if not self.review_period_start or not self.review_period_end:
            frappe.throw(_("Review period start and end dates are required."))
        if getdate(self.review_period_end) < getdate(self.review_period_start):
            frappe.throw(_("Review period end date must be on or after start date."))
        if self.status == "Finalized" and not (self.review_notes or "").strip():
            frappe.throw(_("Review notes are required to finalize a performance review."))
        previous = self.get_doc_before_save()
        if previous and previous.company != self.company:
            frappe.throw(_("Company is fixed after creation."))
        if previous and previous.status == "Finalized":
            frappe.throw(_("Finalized performance reviews cannot be modified."))

    def on_trash(self):
        frappe.throw(_("Performance reviews are retained for audit and cannot be deleted."))
