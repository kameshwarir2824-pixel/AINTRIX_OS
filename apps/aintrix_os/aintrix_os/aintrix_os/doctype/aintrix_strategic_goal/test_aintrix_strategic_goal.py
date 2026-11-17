import frappe
from frappe.tests import IntegrationTestCase

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "User", "Aintrix Strategic Goal"]


class TestAintrixStrategicGoal(IntegrationTestCase):
    def test_calculates_uncapped_synthetic_progress(self):
        frappe.set_user("Administrator")
        goal = frappe.get_doc(
            doctype="Aintrix Strategic Goal",
            goal_owner="phase2-workflow-restricted@example.invalid",
            start_date="2026-11-17",
            end_date="2026-12-01",
            target=20,
            actual=25,
            progress_method="Actual / Target",
        )
        goal.validate()
        self.assertEqual(goal.progress_percent, 125)
