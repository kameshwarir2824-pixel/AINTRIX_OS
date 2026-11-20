import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.aintrix_os.page.aintrix_kpi_portfolio.aintrix_kpi_portfolio import get_portfolio

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Aintrix Strategic Goal", "Aintrix Goal Measurement"]


class TestAintrixGoalMeasurement(IntegrationTestCase):
    def test_correction_preserves_original_and_snapshot(self):
        frappe.set_user("Administrator")
        goal = frappe.get_doc(
            doctype="Aintrix Strategic Goal",
            title="Synthetic measurement integration fixture",
            company="Workflow Test Venture",
            goal_owner="phase2-workflow-restricted@example.invalid",
            metric="Activities",
            start_date="2026-11-17",
            end_date="2026-12-01",
            target=10,
            actual=1,
            progress_method="Actual / Target",
            measurement_unit="activities",
            target_direction="At Most",
        ).insert()
        values = dict(
            doctype="Aintrix Goal Measurement",
            goal=goal.name,
            company=goal.company,
            period_start="2026-11-17",
            period_end="2026-11-23",
            measured_on="2026-11-23",
            actual=4,
            unit="activities",
            evidence_reference="Synthetic fixture",
        )
        original = frappe.get_doc(values).insert()
        goal.target = 20
        goal.save()
        correction = frappe.get_doc(
            {**values, "actual": 6, "supersedes": original.name, "notes": "Corrected fixture count"}
        ).insert()
        self.assertEqual(correction.progress_percent, 60)
        self.assertEqual(original.reload().actual, 4)
        rows = get_portfolio(goal.company, "2026-11-17", "2026-12-01")
        row = next(row for row in rows if row.name == goal.name)
        self.assertEqual(row.current.name, correction.name)
        self.assertEqual(row.current.target_snapshot, 10)
        self.assertEqual(row.outcome, "Met")
        goal.metric = "Different KPI"
        with self.assertRaises(frappe.ValidationError):
            goal.save()
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(values).insert()
        with self.assertRaises(frappe.ValidationError):
            original.delete()
