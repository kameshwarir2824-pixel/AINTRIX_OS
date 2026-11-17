import json

import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.aintrix_os.page.aintrix_command.aintrix_command import summarize_company


IGNORE_TEST_RECORD_DEPENDENCIES = ["Company"]


class TestAintrixSummaryAudit(IntegrationTestCase):
    def test_mock_summary_contains_only_audited_company_counts(self):
        frappe.set_user("Administrator")
        result = summarize_company("Workflow Test Venture")
        audit = frappe.get_doc("Aintrix Summary Audit", result["audit"])
        panels = json.loads(audit.source_snapshot)
        self.assertEqual(audit.company, "Workflow Test Venture")
        self.assertEqual(audit.summary_text, result["summary"])
        self.assertEqual(next(row["count"] for row in panels if row["label"] == "Entity profiles"), 1)
        self.assertTrue(all(set(row) == {"label", "count"} for row in panels))
        frappe.set_user("phase2-workflow-restricted@example.invalid")
        with self.assertRaises(frappe.PermissionError):
            summarize_company("Workflow Test Venture")
