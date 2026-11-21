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
    from aintrix_os.ledger_reconciliation import inspect_rows
    native_rows = frappe.get_list("GL Entry", filters={"company": company.name, "posting_date": ["between", ["2026-11-17", "2026-11-18"]]},
        fields=["name", "company", "account", "cost_center", "debit", "credit", "voucher_type", "voucher_no"], limit=0)
    inspected = inspect_rows(company.name, native_rows)
    assert inspected["entry_count"] == 4 and inspected["review_count"] == 0
    assert inspected["period_balanced"] and inspected["debit"] == inspected["credit"] == Decimal("120.15")
    assert not inspected["bank_reconciled"] and not inspected["accounting_policy_evaluated"]
    from erpnext.accounts.report.trial_balance.trial_balance import execute as native_trial_balance
    from erpnext.accounts.utils import get_fiscal_year
    fiscal_year = get_fiscal_year("2026-11-17", company=company.name)[0]
    _, native_trial_rows = native_trial_balance(frappe._dict(company=company.name, fiscal_year=fiscal_year,
        from_date="2026-11-17", to_date="2026-11-18", show_net_values=1, include_default_book_entries=1))
    expense_row = next(row for row in native_trial_rows if row.get("account") == expense)
    assert Decimal(str(expense_row["debit"])) == Decimal("100.10")
    assert Decimal(str(expense_row["credit"])) == Decimal("20.05")
    assert Decimal(str(expense_row["opening_debit"])) == Decimal("5")
    assert Decimal(str(expense_row["closing_debit"])) == Decimal("85.05")
    bad_reference = frappe._dict(dict(native_rows[0], account="AINTRIX-MISSING-SYNTHETIC-ACCOUNT"))
    assert inspect_rows(company.name, [bad_reference])["review_count"] == 1
    print("PASS actual native Trial Balance: opening 5 + debit 100.10 - credit 20.05 = closing 85.05; reference diagnostics period totals 120.15 each side")
    missing = expense_totals(company.name, cost_center, "2026-11-19", "2026-11-19")
    assert expense_variance(100, missing.amount, missing.entries)["actual"] is None
    # Supported native cancellation produces retained/reversing evidence. The
    # read-only diagnostic excludes cancelled entries; no silent GL deletion.
    cancelled = frappe.get_doc(doctype="Journal Entry", company=company.name, posting_date="2026-11-19",
        user_remark="Synthetic cancellation integration", accounts=[
            {"account": expense, "cost_center": cost_center, "debit_in_account_currency": 50.25},
            {"account": cash, "cost_center": cost_center, "credit_in_account_currency": 50.25},
        ]).insert()
    cancelled.submit()
    assert Decimal(str(expense_totals(company.name, cost_center, "2026-11-19", "2026-11-19").amount)) == Decimal("50.25")
    cancelled.cancel()
    assert cancelled.docstatus == 2
    assert frappe.db.count("GL Entry", {"voucher_no": cancelled.name}) > 0
    assert expense_totals(company.name, cost_center, "2026-11-19", "2026-11-19").entries == 0
    parent_center = frappe.db.get_value("Cost Center", {"company": company.name, "is_group": 1}, "name")
    second_center = frappe.get_doc(doctype="Cost Center", company=company.name,
        cost_center_name="Synthetic isolated second center", parent_cost_center=parent_center, is_group=0).insert()
    second = frappe.get_doc(doctype="Journal Entry", company=company.name, posting_date="2026-11-18",
        user_remark="Synthetic second Cost Center", accounts=[
            {"account": expense, "cost_center": second_center.name, "debit_in_account_currency": 3.75},
            {"account": cash, "cost_center": second_center.name, "credit_in_account_currency": 3.75},
        ]).insert()
    second.submit()
    assert Decimal(str(expense_totals(company.name, second_center.name, "2026-11-17", "2026-11-18").amount)) == Decimal("3.75")
    assert Decimal(str(expense_totals(company.name, cost_center, "2026-11-17", "2026-11-18").amount)) == Decimal("80.05")
    from aintrix_os.financial_import import match_rows
    matched_ledger = frappe.get_list("GL Entry", filters={"voucher_no": second.name, "account": expense},
        fields=["name", "posting_date", "account", "cost_center", "debit", "credit"], limit=0)
    source_values = dict(posting_date="2026-11-18", account=expense, cost_center=second_center.name, debit="3.75", credit="0")
    matched = match_rows({"rows": [{"source_row": 2, "valid": True, "values": source_values}]}, matched_ledger)
    assert matched["rows"][0]["status"] == "EXACT_FIELDS_MATCH" and not matched["reconciliation_established"]
    print("PASS native cancellation retains GL evidence, excludes cancelled actuals; second Cost Center 3.75 separate from main 80.05; exact source-field diagnostics")
    for actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.set_user(actor)
        try:
            inspect_rows(company.name, native_rows)
        except frappe.PermissionError:
            pass
        else:
            raise AssertionError("Unauthorized reconciliation must be denied")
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
