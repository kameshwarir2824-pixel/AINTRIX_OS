"""Compare synthetic estimates with scoped native expense entries and manage cash projections."""

import json
from collections import defaultdict
from decimal import Decimal
import frappe
from frappe.query_builder.functions import Count, Sum

from aintrix_os.finance_diagnostics import expense_variance
from aintrix_os.lab_reporting import company_scope, reporting_dates
from aintrix_os.report_exports import download_report


def expense_totals(company, cost_center, start, end):
    """Internal native query shared by authorized reporting and isolated fixture tests."""
    if frappe.session.user != "Administrator" or frappe.local.site not in (
        "aintrix-phase2-workflow.localhost",
        "aintrix-native-gl-test.localhost",
    ):
        raise frappe.PermissionError
    for doctype in ("GL Entry", "Account", "Company", "Cost Center"):
        frappe.has_permission(doctype, "read", throw=True)
    if frappe.db.get_value("Cost Center", cost_center, "company") != company:
        frappe.throw("Select a Cost Center in the requested Company.")
    start, end = reporting_dates(start, end)
    entry = frappe.qb.DocType("GL Entry")
    account = frappe.qb.DocType("Account")
    return (
        frappe.qb.from_(entry)
        .join(account)
        .on(entry.account == account.name)
        .select(Count(entry.name).as_("entries"), Sum(entry.debit - entry.credit).as_("amount"))
        .where(
            (entry.company == company)
            & (account.company == company)
            & (account.root_type == "Expense")
            & (entry.cost_center == cost_center)
            & (entry.is_cancelled == 0)
            & entry.posting_date.between(start, end)
        )
    ).run(as_dict=True)[0]


@frappe.whitelist(methods=["GET"])
def compare(company, from_date, to_date):
    company_scope(company)
    start, end = reporting_dates(from_date, to_date)
    for doctype in ("Aintrix Budget Scenario", "GL Entry", "Account"):
        frappe.has_permission(doctype, "read", throw=True)

    rows = frappe.get_list(
        "Aintrix Budget Scenario",
        filters={"company": company, "period_start": [">=", start], "period_end": ["<=", end]},
        fields=[
            "name",
            "cost_center",
            "scenario_type",
            "period_start",
            "period_end",
            "currency",
            "version_number",
            "budget_amount",
            "forecast_amount",
            "forecast_variance",
            "previous_scenario",
        ],
        order_by="period_end desc, version_number desc, name asc",
        limit=0,
    )
    latest = {}
    for row in rows:
        latest.setdefault((row.cost_center, row.period_start, row.period_end), row)
    result = []
    for row in latest.values():
        totals = expense_totals(company, row.cost_center, row.period_start, row.period_end)
        row.expense_entries = totals.entries
        calculation = expense_variance(row.budget_amount, totals.amount, totals.entries)
        row.expense_actual = calculation["actual"]
        row.diagnostic_actual_variance = calculation["variance"]
        row.diagnostic_variance_percent = calculation["variance_percent"]
        result.append(row)
    return result


@frappe.whitelist(methods=["GET"])
def export_comparison(company, from_date, to_date, file_type="CSV"):
    rows = compare(company, from_date, to_date)
    for doctype in ("Aintrix Budget Scenario", "GL Entry"):
        frappe.permissions.can_export(doctype, raise_exception=True)
    download_report(
        "Budget Expense Comparison",
        [
            "Scenario",
            "Cost Center",
            "From",
            "To",
            "Currency",
            "Budget",
            "Forecast",
            "Expense rows",
            "Expense actual",
            "Actual variance",
        ],
        [
            [
                row.name,
                row.cost_center,
                row.period_start,
                row.period_end,
                row.currency,
                row.budget_amount,
                row.forecast_amount,
                row.expense_entries,
                row.expense_actual,
                row.diagnostic_actual_variance,
            ]
            for row in rows
        ],
        file_type,
    )


@frappe.whitelist(methods=["GET"])
def get_versions(company, from_date, to_date, cost_center=None):
    """Adjacent immutable estimate revisions, without calling an estimate approved."""
    company_scope(company)
    start, end = reporting_dates(from_date, to_date)
    frappe.has_permission("Aintrix Budget Scenario", "read", throw=True)
    filters = {"company": company, "period_start": [">=", start], "period_end": ["<=", end]}
    if cost_center:
        center = frappe.get_doc("Cost Center", cost_center)
        center.check_permission("read")
        if center.company != company:
            frappe.throw("Select a Cost Center in the requested Company.")
        filters["cost_center"] = cost_center
    rows = frappe.get_list(
        "Aintrix Budget Scenario",
        filters=filters,
        fields=[
            "name",
            "title",
            "company",
            "cost_center",
            "scenario_type",
            "period_start",
            "period_end",
            "currency",
            "version_number",
            "previous_scenario",
            "budget_amount",
            "forecast_amount",
            "opening_cash_known",
            "opening_cash",
            "projected_inflows",
            "projected_outflows",
            "projected_net_cash",
            "closing_cash_known",
            "projected_closing_cash",
            "notes",
            "creation",
            "owner",
        ],
        order_by="period_start asc, cost_center asc, version_number asc, name asc",
        limit=1001,
    )
    if len(rows) > 1000:
        frappe.throw("Narrow version reporting to at most 1,000 scenarios.")
    indexed = {row.name: row for row in rows}
    superseded = {row.previous_scenario for row in rows if row.previous_scenario}
    for row in rows:
        previous = indexed.get(row.previous_scenario)
        row.is_latest = row.name not in superseded
        row.comparison_available = not row.previous_scenario or bool(previous)
        row.budget_change = row.forecast_change = row.budget_change_percent = row.forecast_change_percent = None
        row.estimate_only = True
        if not previous:
            continue
        if (
            previous.company,
            previous.cost_center,
            previous.currency,
            previous.period_start,
            previous.period_end,
        ) != (
            row.company,
            row.cost_center,
            row.currency,
            row.period_start,
            row.period_end,
        ):
            row.comparison_available = False
            continue
        for field in ("budget", "forecast"):
            amount = Decimal(str(row[field + "_amount"]))
            original = Decimal(str(previous[field + "_amount"]))
            row[field + "_change"] = amount - original
            row[field + "_change_percent"] = (amount - original) / original * 100 if original else None
    return rows


@frappe.whitelist(methods=["GET"])
def export_versions(company, from_date, to_date, cost_center=None, file_type="CSV"):
    rows = get_versions(company, from_date, to_date, cost_center)
    frappe.permissions.can_export("Aintrix Budget Scenario", raise_exception=True)
    download_report(
        "Synthetic Budget Versions",
        [
            "Scenario",
            "Predecessor",
            "Version",
            "Company",
            "Cost Center",
            "From",
            "To",
            "Currency",
            "Budget estimate",
            "Budget change",
            "Budget change percent",
            "Forecast estimate",
            "Forecast change",
            "Forecast change percent",
            "Latest",
            "Assumptions",
            "Recorded by",
            "Recorded at",
        ],
        [
            [
                row.name,
                row.previous_scenario,
                row.version_number,
                row.company,
                row.cost_center,
                row.period_start,
                row.period_end,
                row.currency,
                row.budget_amount,
                row.budget_change,
                row.budget_change_percent,
                row.forecast_amount,
                row.forecast_change,
                row.forecast_change_percent,
                row.is_latest,
                row.notes,
                row.owner,
                row.creation,
            ]
            for row in rows
        ],
        file_type,
    )


@frappe.whitelist(methods=["GET"])
def get_cash_projections(company, from_date, to_date, scenario_type=None, cost_center=None):
    """Auditable synthetic cash-flow projections with explicit inputs and unknown data preservation."""
    company_scope(company)
    start, end = reporting_dates(from_date, to_date)
    frappe.has_permission("Aintrix Budget Scenario", "read", throw=True)

    filters = {"company": company, "period_start": [">=", start], "period_end": ["<=", end]}
    if cost_center:
        center = frappe.get_doc("Cost Center", cost_center)
        center.check_permission("read")
        if center.company != company:
            frappe.throw("Select a Cost Center in the requested Company.")
        filters["cost_center"] = cost_center
    if scenario_type and scenario_type != "All":
        filters["scenario_type"] = scenario_type

    rows = frappe.get_list(
        "Aintrix Budget Scenario",
        filters=filters,
        fields=[
            "name",
            "title",
            "company",
            "cost_center",
            "scenario_type",
            "period_start",
            "period_end",
            "currency",
            "version_number",
            "previous_scenario",
            "opening_cash_known",
            "opening_cash",
            "projected_inflows",
            "projected_outflows",
            "projected_net_cash",
            "closing_cash_known",
            "projected_closing_cash",
            "cash_runway_status",
            "cash_runway_months",
            "cash_movements",
            "notes",
            "creation",
            "owner",
        ],
        order_by="period_start asc, cost_center asc, scenario_type asc, version_number asc, name asc",
        limit=1001,
    )
    if len(rows) > 1000:
        frappe.throw("Narrow cash projection reporting to at most 1,000 scenarios.")

    superseded = {row.previous_scenario for row in rows if row.previous_scenario}
    all_scenarios = {row.name: row for row in rows}

    for row in rows:
        row.is_latest = row.name not in superseded
        row.is_synthetic_estimate = True
        row.posted_ledger_entries = 0

        # Parse movements and group by category
        movements = []
        if row.cash_movements:
            try:
                movements = json.loads(row.cash_movements) if isinstance(row.cash_movements, str) else row.cash_movements
            except Exception:
                movements = []

        categories = defaultdict(lambda: {"count": 0, "total": Decimal(0), "type": "Outflow"})
        for m in movements:
            cat = m.get("category", "Uncategorized")
            m_type = m.get("movement_type", "Outflow")
            amt = Decimal(str(m.get("amount", 0)))
            categories[cat]["count"] += 1
            categories[cat]["total"] += amt
            categories[cat]["type"] = m_type

        row.movement_count = len(movements)
        row.categories = {
            cat: {"count": data["count"], "total": format(data["total"], "f"), "type": data["type"]}
            for cat, data in categories.items()
        }

        # Multi-period carry forward check:
        # If opening cash is unknown, check whether an immediately prior period closing cash is known
        row.carry_forward_available = False
        row.carried_opening_cash = None
        row.carried_projected_closing_cash = None
        row.preceding_scenario = None

        if not row.opening_cash_known:
            # Look for an adjacent earlier scenario in the same company, cost_center and scenario_type
            candidates = [
                cand
                for cand in rows
                if cand.company == row.company
                and cand.cost_center == row.cost_center
                and (cand.scenario_type or "Expected") == (row.scenario_type or "Expected")
                and cand.period_end < row.period_start
                and cand.name != row.name
            ]
            if candidates:
                candidates.sort(key=lambda c: (c.period_end, c.version_number), reverse=True)
                prior = candidates[0]
                if prior.closing_cash_known:
                    row.carry_forward_available = True
                    row.preceding_scenario = prior.name
                    row.carried_opening_cash = prior.projected_closing_cash
                    row.carried_projected_closing_cash = (
                        Decimal(str(prior.projected_closing_cash)) + Decimal(str(row.projected_net_cash or 0))
                    )

    return rows


@frappe.whitelist(methods=["GET"])
def export_cash_projections(company, from_date, to_date, scenario_type=None, cost_center=None, file_type="CSV"):
    rows = get_cash_projections(company, from_date, to_date, scenario_type, cost_center)
    frappe.permissions.can_export("Aintrix Budget Scenario", raise_exception=True)
    download_report(
        "Synthetic Cash Projections",
        [
            "Scenario",
            "Title",
            "Company",
            "Cost Center",
            "Scenario Type",
            "Version",
            "From",
            "To",
            "Currency",
            "Opening cash",
            "Opening known",
            "Projected inflows",
            "Projected outflows",
            "Projected net cash",
            "Closing cash",
            "Closing known",
            "Cash runway",
            "Movements count",
            "Assumptions",
            "Recorded by",
            "Recorded at",
        ],
        [
            [
                row.name,
                row.title,
                row.company,
                row.cost_center,
                row.scenario_type,
                row.version_number,
                row.period_start,
                row.period_end,
                row.currency,
                row.opening_cash if row.opening_cash_known else "UNKNOWN",
                bool(row.opening_cash_known),
                row.projected_inflows,
                row.projected_outflows,
                row.projected_net_cash,
                row.projected_closing_cash if row.closing_cash_known else "UNKNOWN",
                bool(row.closing_cash_known),
                row.cash_runway_status or "UNKNOWN",
                row.movement_count,
                row.notes,
                row.owner,
                row.creation,
            ]
            for row in rows
        ],
        file_type,
    )


@frappe.whitelist(methods=["POST"])
def create_cash_scenario(
    company,
    title,
    cost_center,
    period_start,
    period_end,
    scenario_type="Expected",
    opening_cash=None,
    opening_cash_known=0,
    cash_movements=None,
    notes="",
    previous_scenario=None,
    budget_amount=0,
    forecast_amount=0,
):
    """Authorized creation of synthetic cash projection scenario versions."""
    company_scope(company)
    if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
        raise frappe.PermissionError

    doc = frappe.get_doc(
        {
            "doctype": "Aintrix Budget Scenario",
            "company": company,
            "title": title,
            "cost_center": cost_center,
            "period_start": period_start,
            "period_end": period_end,
            "scenario_type": scenario_type or "Expected",
            "opening_cash": opening_cash if opening_cash_known in (1, "1", True) else None,
            "opening_cash_known": 1 if opening_cash_known in (1, "1", True) else 0,
            "cash_movements": cash_movements,
            "notes": notes,
            "previous_scenario": previous_scenario,
            "budget_amount": budget_amount or 0,
            "forecast_amount": forecast_amount or 0,
        }
    )
    doc.insert()
    return {
        "name": doc.name,
        "title": doc.title,
        "scenario_type": doc.scenario_type,
        "version_number": doc.version_number,
        "currency": doc.currency,
        "opening_cash": doc.opening_cash,
        "opening_cash_known": bool(doc.opening_cash_known),
        "projected_inflows": doc.projected_inflows,
        "projected_outflows": doc.projected_outflows,
        "projected_net_cash": doc.projected_net_cash,
        "projected_closing_cash": doc.projected_closing_cash,
        "closing_cash_known": bool(doc.closing_cash_known),
    }
