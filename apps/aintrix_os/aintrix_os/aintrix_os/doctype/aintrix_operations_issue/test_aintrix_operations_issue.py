import frappe
from frappe.tests import IntegrationTestCase


IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Task", "User"]


class TestAintrixOperationsIssue(IntegrationTestCase):
    def test_mitigation_transition_and_reopening(self):
        from aintrix_os.mitigation import transition
        frappe.set_user("Administrator")
        from aintrix_os.lab_reporting import environment_identity
        environment_identity()
        task = frappe.get_doc(doctype="Task", subject="Synthetic mitigation lifecycle", company="Workflow Test Venture").insert()
        issue = frappe.get_doc(doctype="Aintrix Operations Issue", title="Synthetic mitigation risk", kind="Risk",
            company=task.company, task=task.name, responsible_owner="phase2-workflow-restricted@example.invalid",
            review_date="2026-12-01", description="Synthetic risk", likelihood="Low", impact="Low", mitigation="Run synthetic check").insert()
        transition(issue.name, "Start", str(issue.modified))
        issue.reload()
        self.assertEqual(task.reload().status, "Working")
        with self.assertRaises(frappe.ValidationError):
            transition(issue.name, "Complete", str(issue.modified))
        transition(issue.name, "Complete", str(issue.modified), "Synthetic completion evidence")
        issue.reload()
        completed_notes = issue.resolution_notes
        self.assertEqual(task.reload().status, "Completed")
        self.assertEqual(issue.status, "Resolved")
        stale = str(issue.modified)
        transition(issue.name, "Reopen", stale, "Synthetic recurrence")
        issue.reload()
        self.assertIn(completed_notes, issue.resolution_notes)
        self.assertEqual(issue.status, "Monitoring")
        self.assertEqual(task.reload().status, "Open")
        with self.assertRaises(frappe.TimestampMismatchError):
            transition(issue.name, "Start", stale)
        self.assertEqual(frappe.db.count("Task", {"name": task.name}), 1)
        frappe.set_user("Guest")
        with self.assertRaises(frappe.PermissionError):
            transition(issue.name, "Start", str(issue.modified))

    def test_resolved_risk_requires_notes_and_retains_history(self):
        frappe.set_user("Administrator")
        from aintrix_os.lab_reporting import environment_identity
        environment_identity()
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
