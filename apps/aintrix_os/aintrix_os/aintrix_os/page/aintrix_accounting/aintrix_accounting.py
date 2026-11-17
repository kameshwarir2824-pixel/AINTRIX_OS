"""Read-only inspection of ERPNext accounting configuration in the lab."""

import frappe

from aintrix_os.lab_commercial import SITE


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
