"""Read-only inspection and governance of ERPNext accounting in the lab."""

import frappe

from aintrix_os.lab_commercial import SITE
from aintrix_os.lab_reporting import company_scope, reporting_dates
from aintrix_os.report_exports import download_report
from aintrix_os.finance_governance import (
    create_adjustment_entry,
    create_reversal_entry,
    export_financial_dashboard,
    get_company_financial_dashboard,
    get_financial_transaction,
    get_trial_balance_reconciliation,
    list_financial_transactions,
    record_financial_transaction,
)


@frappe.whitelist(methods=["GET"])
def inspect_company(company):
    if frappe.local.site != SITE or frappe.session.user != "Administrator":
        raise frappe.PermissionError
    configuration = frappe.get_doc("Company", company)
    configuration.check_permission("read")
    for doctype in ("Account", "Cost Center", "GL Entry"):
        frappe.has_permission(doctype, "read", throw=True)

    checks = []
    for label, field, doctype in (
        ("Default receivable account", "default_receivable_account", "Account"),
        ("Default payable account", "default_payable_account", "Account"),
        ("Default income account", "default_income_account", "Account"),
        ("Default expense account", "default_expense_account", "Account"),
        ("Default Cost Center", "cost_center", "Cost Center"),
    ):
        value = configuration.get(field)
        row = frappe.db.get_value(doctype, value, ["company", "is_group", "disabled"], as_dict=True) if value else None
        if not value:
            state = "Missing"
        elif row and row.company == company and not row.is_group and not row.disabled:
            state = "Valid Company link"
        else:
            state = "Review link"
        checks.append({"label": label, "doctype": doctype, "value": value, "state": state})

    return {
        "company": company,
        "currency": configuration.default_currency,
        "checks": checks,
        "account_count": frappe.db.count("Account", {"company": company}),
        "cost_center_count": frappe.db.count("Cost Center", {"company": company}),
        "active_ledger_entry_count": frappe.db.count("GL Entry", {"company": company, "is_cancelled": 0}),
    }


@frappe.whitelist(methods=["GET"])
def get_ledger(company, from_date, to_date, account=None, cost_center=None):
    company_scope(company)
    start, end = reporting_dates(from_date, to_date)
    frappe.has_permission("GL Entry", "read", throw=True)
    filters = {"company": company, "posting_date": ["between", [start, end]], "is_cancelled": 0}
    for field, doctype, value in (("account", "Account", account), ("cost_center", "Cost Center", cost_center)):
        if value:
            record = frappe.get_doc(doctype, value)
            record.check_permission("read")
            if record.company != company:
                frappe.throw("Account and Cost Center filters must belong to the selected Company.")
            filters[field] = value
    rows = frappe.get_list("GL Entry", filters=filters, fields=["name", "company", "posting_date", "account", "cost_center", "debit", "credit", "voucher_type", "voucher_no"],
                           order_by="posting_date asc, name asc", limit=1001)
    if len(rows) > 1000:
        frappe.throw("Narrow the period or account filters to at most 1,000 GL rows.")
    from decimal import Decimal
    debit = sum((Decimal(str(row.debit)) for row in rows), Decimal(0))
    credit = sum((Decimal(str(row.credit)) for row in rows), Decimal(0))
    return {"company": company, "currency": frappe.db.get_value("Company", company, "default_currency"),
            "from_date": start, "to_date": end, "rows": rows, "debit": debit, "credit": credit,
            "net": debit-credit if rows else None,
            "balance_check_applicable": bool(rows and not account and not cost_center)}


@frappe.whitelist(methods=["GET"])
def export_ledger(company, from_date, to_date, account=None, cost_center=None, file_type="CSV"):
    result = get_ledger(company, from_date, to_date, account, cost_center)
    frappe.permissions.can_export("GL Entry", raise_exception=True)
    download_report("Native General Ledger", ["GL Entry", "Posting date", "Account", "Cost Center", "Debit (Company currency)", "Credit (Company currency)", "Voucher type", "Voucher"],
                    [[row.name, row.posting_date, row.account, row.cost_center, row.debit, row.credit, row.voucher_type, row.voucher_no] for row in result["rows"]], file_type)


@frappe.whitelist(methods=["GET"])
def get_reconciliation(company, from_date, to_date):
    ledger = get_ledger(company, from_date, to_date)
    from aintrix_os.ledger_reconciliation import inspect_rows
    return {"company": company, "currency": ledger["currency"], "from_date": ledger["from_date"],
            "to_date": ledger["to_date"], **inspect_rows(company, ledger["rows"])}


@frappe.whitelist(methods=["GET"])
def export_reconciliation(company, from_date, to_date, file_type="CSV"):
    result = get_reconciliation(company, from_date, to_date)
    frappe.permissions.can_export("GL Entry", raise_exception=True)
    download_report("Read-only GL Reference Diagnostics", ["GL Entry", "Reference checks", "Cost Center unassigned"],
        [[row["entry"], "; ".join(row["issues"]) or "References found", row["cost_center_unassigned"]]
         for row in result["rows"]], file_type)


@frappe.whitelist(methods=["GET"])
def get_financial_dashboard_page(company=None, from_date=None, to_date=None, scope="Company"):
    """Exposes independent/consolidated financial dashboard to desk pages."""
    return get_company_financial_dashboard(company=company, from_date=from_date, to_date=to_date, scope=scope)


@frappe.whitelist(methods=["GET"])
def export_financial_dashboard_page(company=None, from_date=None, to_date=None, scope="Company", file_type="CSV"):
    """Exposes formula-safe financial dashboard exports to desk pages."""
    export_financial_dashboard(company=company, from_date=from_date, to_date=to_date, scope=scope, file_type=file_type)


@frappe.whitelist(methods=["GET"])
def get_trial_balance_page(company, from_date, to_date):
    """Exposes trial balance reconciliation to desk pages."""
    return get_trial_balance_reconciliation(company, from_date, to_date)


@frappe.whitelist(methods=["GET"])
def get_transactions_page(company=None, from_date=None, to_date=None, category=None):
    """Lists financial transactions."""
    return list_financial_transactions(company=company, from_date=from_date, to_date=to_date, category=category)
