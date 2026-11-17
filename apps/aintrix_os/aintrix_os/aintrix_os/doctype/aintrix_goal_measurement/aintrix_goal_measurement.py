"""Append-only observations and corrections for synthetic goals."""

from hashlib import sha256
from math import isfinite

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class AintrixGoalMeasurement(Document):
    def validate(self):
        if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
            frappe.throw(_("Goal measurements are restricted to the disposable lab."), frappe.PermissionError)
        if not self.is_new():
            frappe.throw(_("Measurements are immutable. Record a correction instead."))
        if self.actual is None or not isfinite(self.actual):
            frappe.throw(_("A finite measurement is required."))

        goal = frappe.get_doc("Aintrix Strategic Goal", self.goal)
        goal.check_permission("read")
        if self.company != goal.company:
            frappe.throw(_("Measurement Company must match the goal Company."))
        self.unit = (self.unit or "").strip()
        if not self.unit:
            frappe.throw(_("Enter a measurement unit."))

        start, end, measured = map(getdate, (self.period_start, self.period_end, self.measured_on))
        if not getdate(goal.start_date) <= start <= measured <= end <= getdate(goal.end_date):
            frappe.throw(_("Measurement date and period must fall within the goal period."))

        if self.supersedes:
            previous = frappe.get_doc(self.doctype, self.supersedes)
            previous.check_permission("read")
            if (previous.goal, previous.company, previous.unit) != (self.goal, self.company, self.unit) or (
                getdate(previous.period_start), getdate(previous.period_end), getdate(previous.measured_on)
            ) != (start, end, measured):
                frappe.throw(_("A correction must match the goal, period, measurement date and unit."))
            if not (self.notes or "").strip():
                frappe.throw(_("Describe why the measurement is being corrected."))
            self.target_snapshot = previous.target_snapshot
            self.method_snapshot = previous.method_snapshot
            self.direction_snapshot = previous.direction_snapshot
            key = f"correction:{previous.name}"
        else:
            if goal.measurement_unit and self.unit != goal.measurement_unit.strip():
                frappe.throw(_("Measurement unit must match the goal unit."))
            self.target_snapshot = goal.target
            self.method_snapshot = goal.progress_method
            self.direction_snapshot = goal.target_direction
            key = f"period:{self.goal}:{start}:{end}"

        self.event_key = sha256(key.encode()).hexdigest()
        if frappe.db.exists(self.doctype, {"event_key": self.event_key}):
            frappe.throw(_("A measurement or correction already exists for this event."))
        self.progress_percent = None
        if self.method_snapshot == "Actual / Target":
            self.progress_percent = self.actual / self.target_snapshot * 100
            if not isfinite(self.progress_percent):
                frappe.throw(_("Calculated progress must be finite."))

    def on_trash(self):
        frappe.throw(_("Measurement history cannot be deleted."))
