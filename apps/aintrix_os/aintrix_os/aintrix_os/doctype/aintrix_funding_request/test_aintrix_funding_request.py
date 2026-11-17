import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.aintrix_os.doctype.aintrix_mock_signature.aintrix_mock_signature import request_name
from aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting import inspect_company


IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Currency"]


class TestAintrixFundingRequest(IntegrationTestCase):
    def test_review_ready_evidence_and_no_gl_write(self):
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        before = frappe.db.count("GL Entry", {"company": company})
        doc = frappe.get_doc(
            doctype="Aintrix Funding Request", source_company=company,
            destination_company="Workflow Setup Company", currency="INR", amount=125,
            purpose="Synthetic intake fixture",
        ).insert()
        doc.status = "Ready for Review"
        with self.assertRaises(frappe.ValidationError):
            doc.save()
        doc.reload()
        doc.status = "Ready for Review"
        doc.evidence_reference = "Synthetic fixture"
        doc.save()
        self.assertEqual(frappe.db.count("GL Entry", {"company": company}), before)

    def test_mock_sequence_identity_is_stable(self):
        self.assertEqual(request_name("AGR-REV-1", 1), request_name("AGR-REV-1", 1))
        self.assertNotEqual(request_name("AGR-REV-1", 1), request_name("AGR-REV-1", 2))

    def test_accounting_inspection_is_scoped_and_read_only(self):
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        before = frappe.db.count("GL Entry", {"company": company, "is_cancelled": 0})
        report = inspect_company(company)
        self.assertEqual(report["currency"], "INR")
        self.assertEqual(report["active_ledger_entry_count"], before)
        self.assertEqual(len(report["checks"]), 5)
        self.assertEqual(frappe.db.count("GL Entry", {"company": company, "is_cancelled": 0}), before)
