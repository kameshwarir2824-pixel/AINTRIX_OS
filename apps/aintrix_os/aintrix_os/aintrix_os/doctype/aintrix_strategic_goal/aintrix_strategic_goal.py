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

    def on_trash(self):
        frappe.throw(_("Strategic goals are retained with their measurement history."))
