import frappe
from frappe.tests import IntegrationTestCase


IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Task", "User"]


class TestAintrixOperationsIssue(IntegrationTestCase):
    def test_resolved_risk_requires_notes_and_retains_history(self):
        frappe.set_user("Administrator")
        issue = frappe.get_doc(
            doctype="Aintrix Operations Issue",
            title="Synthetic operations integration fixture",
            kind="Risk",
            company="Workflow Test Venture",
            responsible_owner="phase2-workflow-restricted@example.invalid",
            review_date="2026-12-01",
            description="Synthetic risk",
            likelihood="Low",
            impact="Medium",
            mitigation="Review the fixture",
        ).insert()
        issue.status = "Resolved"
        with self.assertRaises(frappe.ValidationError):
            issue.save()
        issue.reload()
        issue.status = "Resolved"
        issue.resolution_notes = "Reviewed synthetic evidence"
        issue.save()
        issue.status = "Open"
        with self.assertRaises(frappe.ValidationError):
            issue.save()
