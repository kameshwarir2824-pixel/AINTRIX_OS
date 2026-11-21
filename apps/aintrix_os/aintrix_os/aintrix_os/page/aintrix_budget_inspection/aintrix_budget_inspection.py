"""Compare synthetic estimates with scoped native expense entries, when available."""

import frappe
from decimal import Decimal
from frappe.query_builder.functions import Count, Sum

from aintrix_os.lab_reporting import company_scope, reporting_dates
from aintrix_os.finance_diagnostics import expense_variance
from aintrix_os.report_exports import download_report


def expense_totals(company, cost_center, start, end):
    """Internal native query shared by authorized reporting and isolated fixture tests."""
    if frappe.session.user != "Administrator" or frappe.local.site not in (
        "aintrix-phase2-workflow.localhost", "aintrix-native-gl-test.localhost",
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
        frappe.qb.from_(entry).join(account).on(entry.account == account.name)
        .select(Count(entry.name).as_("entries"), Sum(entry.debit - entry.credit).as_("amount"))
        .where((entry.company == company) & (account.company == company) & (account.root_type == "Expense")
               & (entry.cost_center == cost_center) & (entry.is_cancelled == 0)
               & entry.posting_date.between(start, end))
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
        fields=["name", "cost_center", "period_start", "period_end", "currency", "version_number",
                "budget_amount", "forecast_amount", "forecast_variance", "previous_scenario"],
        order_by="period_end desc, version_number desc, name asc", limit=0,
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
    download_report("Budget Expense Comparison", ["Scenario", "Cost Center", "From", "To", "Currency", "Budget", "Forecast", "Expense rows", "Expense actual", "Actual variance"],
                    [[row.name, row.cost_center, row.period_start, row.period_end, row.currency, row.budget_amount,
                      row.forecast_amount, row.expense_entries, row.expense_actual, row.diagnostic_actual_variance] for row in rows], file_type)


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
    rows = frappe.get_list("Aintrix Budget Scenario", filters=filters,
        fields=["name", "title", "company", "cost_center", "period_start", "period_end", "currency",
                "version_number", "previous_scenario", "budget_amount", "forecast_amount", "notes", "creation", "owner"],
        order_by="period_start asc, cost_center asc, version_number asc, name asc", limit=1001)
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
        if (previous.company, previous.cost_center, previous.currency, previous.period_start, previous.period_end) != (
                row.company, row.cost_center, row.currency, row.period_start, row.period_end):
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
    download_report("Synthetic Budget Versions", ["Scenario", "Predecessor", "Version", "Company", "Cost Center", "From", "To",
        "Currency", "Budget estimate", "Budget change", "Budget change percent", "Forecast estimate", "Forecast change", "Forecast change percent", "Latest", "Assumptions", "Recorded by", "Recorded at"],
        [[row.name, row.previous_scenario, row.version_number, row.company, row.cost_center, row.period_start, row.period_end,
          row.currency, row.budget_amount, row.budget_change, row.budget_change_percent, row.forecast_amount, row.forecast_change,
          row.forecast_change_percent, row.is_latest, row.notes, row.owner, row.creation] for row in rows], file_type)
