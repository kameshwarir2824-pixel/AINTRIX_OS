"""Synthetic cost-center estimates, forecast comparisons and explicit cash projections."""

import json
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from math import isfinite

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, now_datetime

VALID_SCENARIO_TYPES = ("Expected", "Best-case", "Worst-case")
VALID_MOVEMENT_TYPES = ("Inflow", "Outflow")
STANDARD_OUTFLOW_CATEGORIES = (
    "Upcoming payroll",
    "Fixed operating costs",
    "Debt repayments",
    "Expected funding requirements",
    "Capital expenditure",
    "Other outflow",
)
STANDARD_INFLOW_CATEGORIES = (
    "Customer collections",
    "Expected monthly collections",
    "Expected funding injection",
    "Asset sale",
    "Other inflow",
)

STANDARD_EXPENSE_CATEGORIES = (
    "Payroll",
    "Rent",
    "Marketing",
    "Software",
    "Infrastructure",
    "Operations",
    "Travel",
    "Equipment",
    "Product development",
    "Legal and professional fees",
    "Other approved expenses",
)

STANDARD_BUDGET_SCOPES = (
    "Annual",
    "Quarterly",
    "Monthly",
    "Department",
    "Project",
    "Product development",
)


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

        self.scenario_type = (self.get("scenario_type") or "Expected").strip()
        if self.scenario_type not in VALID_SCENARIO_TYPES:
            frappe.throw(_("Scenario Type must be one of: {0}.").format(", ".join(VALID_SCENARIO_TYPES)))

        if self.get("expense_category") and self.expense_category not in STANDARD_EXPENSE_CATEGORIES:
            frappe.throw(_("Select an authorized expense category."))

        if self.get("budget_scope") and self.budget_scope not in STANDARD_BUDGET_SCOPES:
            frappe.throw(_("Select an authorized budget scope."))

        self.currency = frappe.db.get_value("Company", self.company, "default_currency")
        self.version_number = 1
        if self.get("previous_scenario"):
            previous = frappe.get_doc(self.doctype, self.previous_scenario)
            previous.check_permission("read")
            if (
                previous.company,
                previous.cost_center,
                previous.currency,
                previous.get("scenario_type") or "Expected",
                previous.get("expense_category") or "",
                previous.get("budget_scope") or "",
            ) != (
                self.company,
                self.cost_center,
                self.currency,
                self.scenario_type,
                self.get("expense_category") or "",
                self.get("budget_scope") or "",
            ) or (getdate(previous.period_start), getdate(previous.period_end)) != (start, end):
                frappe.throw(_("A new version must keep the Company, Cost Center, currency, category, scope, period and scenario type."))
            self.version_number = previous.version_number + 1

            if not self.revision_authoriser:
                self.revision_authoriser = frappe.session.user
            if self.revision_authoriser and not (
                self.revision_authoriser.endswith("@example.invalid") or self.revision_authoriser == "Administrator"
            ):
                frappe.throw(_("Select an authorized synthetic revision authoriser."))

        self.chain_slot = sha256(
            f"{self.company}:{self.cost_center}:{self.scenario_type}:{self.get('expense_category') or ''}:{self.get('budget_scope') or ''}:{start}:{end}:{self.get('previous_scenario') or 'initial'}".encode()
        ).hexdigest()
        if frappe.db.exists(self.doctype, {"chain_slot": self.chain_slot}):
            frappe.throw(_("A scenario version already exists for this position."))

        self.budget_amount = flt(self.budget_amount, self.precision("budget_amount"))
        self.forecast_amount = flt(self.forecast_amount, self.precision("forecast_amount"))
        self.forecast_variance = Decimal(str(self.forecast_amount)) - Decimal(str(self.budget_amount))

        # Budget monitoring, overspending and approval logic
        unplanned = flt(self.get("unplanned_expenses") or 0, self.precision("unplanned_expenses"))
        self.unplanned_expenses = unplanned
        effective_expense = Decimal(str(self.forecast_amount)) + Decimal(str(unplanned))
        self.remaining_budget = flt(Decimal(str(self.budget_amount)) - effective_expense, self.precision("remaining_budget"))

        if self.remaining_budget < 0:
            self.is_overspending = 1
            self.additional_approval_required = 1
        else:
            self.is_overspending = 0
            self.additional_approval_required = 1 if unplanned > 0 else 0

        self._validate_cash_projections(start, end)

    def _validate_cash_projections(self, start, end):
        # 1. Opening cash: Keep unknown values UNKNOWN. Distinguish unknown from zero.
        opening_cash_known = self.get("opening_cash_known")
        opening_cash = self.get("opening_cash")

        if opening_cash_known:
            if opening_cash is None:
                frappe.throw(_("Opening cash amount is required when opening cash is marked known."))
            try:
                opening_val = Decimal(str(opening_cash))
                if not opening_val.is_finite() or abs(opening_val) > Decimal("999999999999.999999"):
                    raise ValueError
                self.opening_cash = flt(opening_val, self.precision("opening_cash"))
                self.opening_cash_known = 1
            except (InvalidOperation, ValueError):
                frappe.throw(_("Opening cash must be a finite numeric amount."))
        else:
            self.opening_cash = None
            self.opening_cash_known = 0

        # 2. Cash movements (scheduled inflows and outflows)
        movements_raw = self.get("cash_movements")
        if isinstance(movements_raw, str) and movements_raw.strip():
            try:
                movements = json.loads(movements_raw)
            except Exception as exc:
                frappe.throw(_("Cash movements must be a valid JSON array."))
        elif isinstance(movements_raw, list):
            movements = movements_raw
        else:
            movements = []

        if not isinstance(movements, list):
            frappe.throw(_("Cash movements must be a list of scheduled movements."))

        validated_movements = []
        inflow_total = Decimal(0)
        outflow_total = Decimal(0)

        for index, item in enumerate(movements, 1):
            if not isinstance(item, dict):
                frappe.throw(_("Movement row {0} must be an object.").format(index))

            m_type = str(item.get("movement_type", "")).strip().capitalize()
            if m_type not in VALID_MOVEMENT_TYPES:
                frappe.throw(_("Movement row {0}: movement_type must be 'Inflow' or 'Outflow'.").format(index))

            category = str(item.get("category", "")).strip()
            if not category:
                frappe.throw(_("Movement row {0}: cash movement category is required.").format(index))

            raw_date = item.get("movement_date")
            try:
                m_date = getdate(raw_date)
                if not start <= m_date <= end:
                    frappe.throw(
                        _("Movement row {0}: date {1} must fall within scenario period {2} to {3}.").format(
                            index, m_date, start, end
                        )
                    )
            except Exception:
                frappe.throw(_("Movement row {0}: valid movement_date in YYYY-MM-DD required.").format(index))

            try:
                amt = Decimal(str(item.get("amount", "")))
                if not amt.is_finite() or amt <= 0 or amt > Decimal("999999999999.999999"):
                    raise ValueError
            except (InvalidOperation, ValueError):
                frappe.throw(_("Movement row {0}: amount must be a finite positive number.").format(index))

            desc = str(item.get("description", "")).strip()
            if not desc:
                frappe.throw(_("Movement row {0}: description is required.").format(index))

            source_ref = str(item.get("source_reference", "")).strip()

            cleaned = {
                "movement_type": m_type,
                "category": category,
                "movement_date": str(m_date),
                "amount": format(amt, "f"),
                "description": desc,
                "source_reference": source_ref,
            }
            validated_movements.append(cleaned)

            if m_type == "Inflow":
                inflow_total += amt
            else:
                outflow_total += amt

        net_cash = inflow_total - outflow_total
        self.projected_inflows = flt(inflow_total, self.precision("projected_inflows"))
        self.projected_outflows = flt(outflow_total, self.precision("projected_outflows"))
        self.projected_net_cash = flt(net_cash, self.precision("projected_net_cash"))

        if self.opening_cash_known:
            closing_cash = Decimal(str(self.opening_cash)) + net_cash
            self.projected_closing_cash = flt(closing_cash, self.precision("projected_closing_cash"))
            self.closing_cash_known = 1
        else:
            self.projected_closing_cash = None
            self.closing_cash_known = 0

        # Compute cash runway indicator
        if self.closing_cash_known and net_cash < 0:
            burn = abs(net_cash)
            closing = Decimal(str(self.projected_closing_cash))
            if closing <= 0:
                self.cash_runway_months = 0.0
                self.cash_runway_status = "Exhausted"
            else:
                months_val = round(float(closing / burn), 1)
                self.cash_runway_months = months_val
                self.cash_runway_status = f"{months_val} months"
        elif self.closing_cash_known and net_cash >= 0:
            self.cash_runway_months = None
            self.cash_runway_status = "Cash flow positive / Non-depleting"
        else:
            self.cash_runway_months = None
            self.cash_runway_status = "UNKNOWN (Closing cash unknown)"

        self.cash_movements = frappe.as_json(validated_movements)

        snapshot = {
            "scenario_type": self.scenario_type,
            "expense_category": self.get("expense_category"),
            "budget_scope": self.get("budget_scope"),
            "remaining_budget": format(Decimal(str(self.remaining_budget)), "f"),
            "is_overspending": bool(self.is_overspending),
            "unplanned_expenses": format(Decimal(str(self.unplanned_expenses)), "f"),
            "additional_approval_required": bool(self.additional_approval_required),
            "period_start": str(start),
            "period_end": str(end),
            "currency": self.currency,
            "opening_cash": format(Decimal(str(self.opening_cash)), "f") if self.opening_cash_known else None,
            "opening_cash_known": bool(self.opening_cash_known),
            "projected_inflows": format(inflow_total, "f"),
            "projected_outflows": format(outflow_total, "f"),
            "projected_net_cash": format(net_cash, "f"),
            "projected_closing_cash": format(Decimal(str(self.projected_closing_cash)), "f")
            if self.closing_cash_known
            else None,
            "closing_cash_known": bool(self.closing_cash_known),
            "cash_runway_status": self.cash_runway_status,
            "cash_runway_months": self.cash_runway_months,
            "movement_count": len(validated_movements),
            "movements": validated_movements,
            "is_synthetic_estimate": True,
            "posted_ledger_entries_created": False,
            "bank_reconciliation_established": False,
            "recorded_by": frappe.session.user,
            "recorded_at": str(now_datetime()),
        }
        self.cash_calculation_snapshot = frappe.as_json(snapshot)

    def on_trash(self):
        frappe.throw(_("Scenario versions are retained for audit."))
