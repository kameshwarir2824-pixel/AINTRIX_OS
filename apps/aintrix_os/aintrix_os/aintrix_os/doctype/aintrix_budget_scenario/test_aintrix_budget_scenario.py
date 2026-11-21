import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection import compare
from aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection import get_versions

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Cost Center", "Currency", "Aintrix Budget Scenario"]


class TestAintrixBudgetScenario(IntegrationTestCase):
    def test_estimate_variance_writes_no_ledger_entries(self):
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        before = frappe.db.count("GL Entry", {"company": company})
        scenario = frappe.get_doc(
            doctype="Aintrix Budget Scenario", title="Synthetic budget test", company=company,
            cost_center="Main - WTV", period_start="2099-06-01", period_end="2099-06-30",
            budget_amount=100.15, forecast_amount=100.25, notes="Synthetic assumptions",
        ).insert()
        self.assertEqual(scenario.reload().forecast_variance, 0.1)
        row = next(row for row in compare(company, "2099-06-01", "2099-06-30") if row.name == scenario.name)
        self.assertEqual(row.expense_entries, 0)
        self.assertIsNone(row.expense_actual)
        self.assertIsNone(row.diagnostic_actual_variance)
        self.assertEqual(frappe.db.count("GL Entry", {"company": company}), before)

    def test_version_comparison_preserves_zero_and_negative_changes(self):
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        values = dict(doctype="Aintrix Budget Scenario", title="Synthetic revision report", company=company,
            cost_center="Main - WTV", period_start="2098-06-01", period_end="2098-06-30", notes="Synthetic assumptions")
        original = frappe.get_doc({**values, "budget_amount": 0, "forecast_amount": 100.10}).insert()
        updated = frappe.get_doc({**values, "previous_scenario": original.name, "budget_amount": 50.05, "forecast_amount": 80.05}).insert()
        rows = get_versions(company, "2098-06-01", "2098-06-30")
        first, second = [next(row for row in rows if row.name == name) for name in (original.name, updated.name)]
        self.assertFalse(first.is_latest)
        self.assertTrue(second.is_latest)
        self.assertTrue(second.estimate_only)
        self.assertTrue(second.comparison_available)
        self.assertEqual(str(second.budget_change), "50.05")
        self.assertEqual(str(second.forecast_change), "-20.05")
        self.assertIsNone(second.budget_change_percent)
        self.assertEqual(original.reload().forecast_amount, 100.10)
        other = frappe.get_list("Cost Center", filters={"company": ["!=", company], "is_group": 0}, pluck="name", limit=1)[0]
        with self.assertRaises(frappe.ValidationError):
            get_versions(company, "2098-06-01", "2098-06-30", other)
        for user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                get_versions(company, "2098-06-01", "2098-06-30")
        frappe.set_user("Administrator")
