import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection import compare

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
