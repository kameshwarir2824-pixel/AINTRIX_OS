import frappe
from frappe.tests import IntegrationTestCase
from aintrix_os.continuity import get_history
from aintrix_os.lab_reporting import environment_identity

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Project", "User"]


class TestAintrixContinuityRecord(IntegrationTestCase):
    def test_immutable_revision_history_and_scope(self):
        frappe.set_user("Administrator")
        environment_identity()
        data = dict(doctype="Aintrix Continuity Record", company="Workflow Test Venture", title="Synthetic plan revision",
            recovery_owner="phase2-workflow-restricted@example.invalid", dependencies="Synthetic storage", review_date="2026-12-15")
        original = frappe.get_doc(data).insert()
        snapshot = frappe.get_doc(original.doctype, original.name).as_dict()
        revised = frappe.get_doc({**data, "supersedes": original.name, "revision_reason": "Synthetic exercise recorded",
            "exercise_date": "2026-11-17", "exercise_outcome": "Synthetic recovery verified"}).insert()
        self.assertEqual(revised.version_number, 2)
        self.assertEqual(frappe.get_doc(original.doctype, original.name).as_dict(), snapshot)
        result = get_history(original.name)
        self.assertEqual([row.name for row in result["rows"]], [original.name, revised.name])
        self.assertTrue(result["exercise_evidence_recorded"])
        self.assertFalse(result["business_readiness_evaluated"])
        for changes in ({"supersedes": original.name, "revision_reason": "Duplicate"},
                        {"supersedes": revised.name, "revision_reason": "Wrong Company", "company": "Workflow Setup Company"},
                        {"supersedes": revised.name}):
            with self.assertRaises(frappe.ValidationError):
                frappe.get_doc({**data, **changes}).insert()
        revised.dependencies = "Silent edit"
        with self.assertRaises(frappe.ValidationError):
            revised.save()
        with self.assertRaises(frappe.ValidationError):
            frappe.delete_doc(revised.doctype, revised.name)
        for actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(actor)
            with self.assertRaises(frappe.PermissionError):
                get_history(original.name)
