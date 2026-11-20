"""Supported native Journal Entry integration, confined to a third schema and rolled back."""
import json
from pathlib import Path
from decimal import Decimal
import frappe

TARGET = "aintrix-native-gl-test.localhost"
config = json.loads((Path(TARGET) / "site_config.json").read_text())
for protected in ("aintrix-phase2.localhost", "aintrix-phase2-workflow.localhost"):
    assert config["db_name"] != json.loads((Path(protected) / "site_config.json").read_text())["db_name"]
assert config.get("mute_emails") and config.get("pause_scheduler")
frappe.init(TARGET, sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
try:
    assert frappe.local.site == TARGET and frappe.conf.db_name == config["db_name"]
    assert not frappe.db.get_single_value("System Settings", "enable_mcp")
    assert frappe.db.count("GL Entry") == 0
    from aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection import expense_totals
    from aintrix_os.finance_diagnostics import expense_variance

    company = frappe.get_doc("Company", "Workflow Test Venture")
    expense = company.default_expense_account
    cash = company.default_cash_account
    cost_center = company.cost_center
    assert expense and cash and cost_center, "Native synthetic Company accounting defaults are required"
    assert frappe.db.get_value("Account", expense, "root_type") == "Expense"
    for amount, day in [(100.10, "2026-11-17"), (-20.05, "2026-11-18"), (5, "2026-11-16")]:
        # The installed make_journal_entry helper imports a global fixture bootstrap
        # whose fiscal years overlap this restored site's existing native chart.
        # Use the same supported Document lifecycle with existing Company defaults.
        entry = frappe.get_doc(doctype="Journal Entry", company=company.name, posting_date=day,
            user_remark="Synthetic isolated native GL integration", accounts=[
                {"account": expense, "cost_center": cost_center,
                 "debit_in_account_currency": max(amount, 0), "credit_in_account_currency": max(-amount, 0)},
                {"account": cash, "cost_center": cost_center,
                 "credit_in_account_currency": max(amount, 0), "debit_in_account_currency": max(-amount, 0)},
            ]).insert()
        entry.submit()
        assert entry.docstatus == 1
    totals = expense_totals(company.name, cost_center, "2026-11-17", "2026-11-18")
    assert totals.entries == 2 and Decimal(str(totals.amount)) == Decimal("80.05"), totals
    assert expense_variance(100, totals.amount, totals.entries)["variance"] == Decimal("-19.95")
    assert expense_variance(0, totals.amount, totals.entries)["variance_percent"] is None
    credit = expense_totals(company.name, cost_center, "2026-11-18", "2026-11-18")
    assert Decimal(str(credit.amount)) == Decimal("-20.05") and credit.entries == 1
    positive = expense_totals(company.name, cost_center, "2026-11-17", "2026-11-17")
    assert Decimal(str(positive.amount)) == Decimal("100.10") and positive.entries == 1
    balances = frappe.db.sql("select sum(debit), sum(credit) from `tabGL Entry` where company=%s", company.name)[0]
    assert Decimal(str(balances[0])) == Decimal(str(balances[1])) == Decimal("125.15")
    missing = expense_totals(company.name, cost_center, "2026-11-19", "2026-11-19")
    assert expense_variance(100, missing.amount, missing.entries)["actual"] is None
    for actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.set_user(actor)
        try:
            expense_totals(company.name, cost_center, "2026-11-17", "2026-11-18")
        except frappe.PermissionError:
            pass
        else:
            raise AssertionError("Non-Administrator must be denied")
    print("PASS native submitted Journal Entries: expense 100.10, credit 20.05, boundary exclusion 5; query actual 80.05; zero budget, missing actual and Guest denial")
finally:
    frappe.db.rollback()
    frappe.set_user("Administrator")
    assert frappe.db.count("GL Entry") == 0, "Test financial writes must roll back"
    assert frappe.db.count("Journal Entry", {"docstatus": 1}) == 0
    assert frappe.db.count("Email Queue") == 0
    frappe.destroy()
print("PASS rollback left no posted Journal Entries or GL Entries; isolated schema retained as test evidence")
