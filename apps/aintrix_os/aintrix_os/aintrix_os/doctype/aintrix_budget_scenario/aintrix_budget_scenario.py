"""Synthetic cost-center estimates and versioned forecast comparisons."""

from decimal import Decimal
from hashlib import sha256
from math import isfinite

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate


class AintrixBudgetScenario(Document):
    def validate(self):
        if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
            frappe.throw(_("Budget scenarios are restricted to the disposable lab."), frappe.PermissionError)
        if not self.is_new():
            frappe.throw(_("Scenarios are immutable. Record a new version instead."))
        if not (self.notes or "").strip():
            frappe.throw(_("Record the assumptions for this scenario version."))

        start, end = getdate(self.period_start), getdate(self.period_end)
        if end < start:
            frappe.throw(_("Period End must be on or after Period Start."))
        cost_center = frappe.get_doc("Cost Center", self.cost_center)
        cost_center.check_permission("read")
        if cost_center.company != self.company or cost_center.is_group or cost_center.disabled:
            frappe.throw(_("Select an enabled leaf Cost Center in the scenario Company."))
        amounts = (self.budget_amount, self.forecast_amount)
        if any(value is None or not isfinite(value) or value < 0 for value in amounts):
            frappe.throw(_("Synthetic estimates must be finite and nonnegative."))

        self.currency = frappe.db.get_value("Company", self.company, "default_currency")
        self.version_number = 1
        if self.previous_scenario:
            previous = frappe.get_doc(self.doctype, self.previous_scenario)
            previous.check_permission("read")
            if (previous.company, previous.cost_center, previous.currency) != (
                self.company, self.cost_center, self.currency
            ) or (getdate(previous.period_start), getdate(previous.period_end)) != (start, end):
                frappe.throw(_("A new version must keep the Company, Cost Center, currency and period."))
            self.version_number = previous.version_number + 1
        self.chain_slot = sha256(
            f"{self.company}:{self.cost_center}:{start}:{end}:{self.previous_scenario or 'initial'}".encode()
        ).hexdigest()
        if frappe.db.exists(self.doctype, {"chain_slot": self.chain_slot}):
            frappe.throw(_("A scenario version already exists for this position."))

        self.budget_amount = flt(self.budget_amount, self.precision("budget_amount"))
        self.forecast_amount = flt(self.forecast_amount, self.precision("forecast_amount"))
        self.forecast_variance = Decimal(str(self.forecast_amount)) - Decimal(str(self.budget_amount))

    def on_trash(self):
        frappe.throw(_("Scenario versions are retained for audit."))
