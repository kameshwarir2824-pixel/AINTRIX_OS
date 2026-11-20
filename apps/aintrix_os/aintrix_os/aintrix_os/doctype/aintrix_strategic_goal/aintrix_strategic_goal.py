"""Synthetic strategic goals for testing measurement and ownership in Desk."""

from math import isfinite

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class AintrixStrategicGoal(Document):
    def validate(self):
        if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
            frappe.throw(_("Strategic goals are restricted to the disposable lab."), frappe.PermissionError)
        if not (self.goal_owner or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic goal owner."))
        if getdate(self.end_date) < getdate(self.start_date):
            frappe.throw(_("End Date must be on or after Start Date."))
        if not all(isfinite(value) for value in (self.target, self.actual)):
            frappe.throw(_("Target and measurement must be finite numbers."))
        self.progress_percent = None
        if self.progress_method == "Actual / Target":
            if self.target <= 0:
                frappe.throw(_("Actual / Target requires a positive target."))
            progress = self.actual / self.target * 100
            if not isfinite(progress):
                frappe.throw(_("Calculated progress must be finite."))
            self.progress_percent = progress
        previous = self.get_doc_before_save()
        if previous and previous.metric != self.metric and frappe.db.exists("Aintrix Goal Measurement", {"goal": self.name}):
            frappe.throw(_("A measured KPI definition is fixed. Create a separate goal for a different metric."))
        if previous and (previous.company, previous.parent_goal or "") != (self.company, self.parent_goal or ""):
            frappe.throw(_("Company and parent goal are fixed after creation."))
        if self.parent_goal:
            parent_company = frappe.db.get_value(self.doctype, self.parent_goal, "company")
            if self.parent_goal == self.name or parent_company != self.company:
                frappe.throw(_("Select an existing parent goal in the same company."))

    def on_trash(self):
        frappe.throw(_("Strategic goals are retained with their measurement history."))
