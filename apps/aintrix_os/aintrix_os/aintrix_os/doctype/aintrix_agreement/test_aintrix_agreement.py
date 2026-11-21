import json
import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.registry_files import require_private_registry_file
from aintrix_os.aintrix_os.doctype.aintrix_agreement.aintrix_agreement import (
    VALID_RETENTION_CLASSIFICATIONS,
    STANDARD_DOCUMENT_CATEGORIES,
    get_agreement_download_history,
)
from aintrix_os.aintrix_os.doctype.aintrix_agreement_revision.aintrix_agreement_revision import (
    record_revision_download,
    get_download_history,
    download_revision_document,
)

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "User"]


class TestAintrixAgreement(IntegrationTestCase):
    def test_rejects_public_file_link(self):
        file = frappe.new_doc("File")
        file.attached_to_doctype = "Aintrix Agreement"
        file.is_private = 0
        with self.assertRaises(frappe.ValidationError):
            require_private_registry_file(file)

    def test_allows_private_file_link(self):
        file = frappe.new_doc("File")
        file.attached_to_doctype = "Aintrix Agreement"
        file.is_private = 1
        require_private_registry_file(file)

    def test_retention_classification_and_categories(self):
        frappe.set_user("Administrator")
        owner = "phase2-workflow-restricted@example.invalid"
        # Default retention classification
        agreement = frappe.get_doc(
            doctype="Aintrix Agreement",
            title="Synthetic retention test",
            category="Legal",
            company="Workflow Test Venture",
            responsible_owner=owner,
            counterparty="Counterparty Corp",
            effective_date="2026-11-01",
            expiry_date="2027-11-01",
        ).insert()
        self.assertEqual(agreement.retention_classification, "7 Years Statutory")

        # Invalid retention classification
        invalid_agreement = frappe.get_doc(
            doctype="Aintrix Agreement",
            title="Invalid retention test",
            category="Finance",
            company="Workflow Test Venture",
            responsible_owner=owner,
            counterparty="Counterparty Corp",
            effective_date="2026-11-01",
            expiry_date="2027-11-01",
            retention_classification="Arbitrary Nonexistent",
        )
        with self.assertRaises(frappe.ValidationError):
            invalid_agreement.insert()

        # Valid standard categories and custom classifications
        for classification in VALID_RETENTION_CLASSIFICATIONS:
            agr = frappe.get_doc(
                doctype="Aintrix Agreement",
                title=f"Test {classification}",
                category="Corporate",
                company="Workflow Test Venture",
                responsible_owner=owner,
                counterparty="Counterparty Corp",
                effective_date="2026-11-01",
                expiry_date="2027-11-01",
                retention_classification=classification,
            ).insert()
            self.assertEqual(agr.retention_classification, classification)

    def test_agreement_revision_retention_and_download_history(self):
        frappe.set_user("Administrator")
        owner = "phase2-workflow-restricted@example.invalid"
        agreement = frappe.get_doc(
            doctype="Aintrix Agreement",
            title="Governed document with download history",
            category="Compliance",
            company="Workflow Test Venture",
            responsible_owner=owner,
            counterparty="Compliance Body",
            effective_date="2026-11-01",
            expiry_date="2027-11-01",
            retention_classification="Permanent Statutory",
        ).insert()

        # Attach private file
        file = frappe.get_doc(
            doctype="File",
            file_name=f"{agreement.name}-doc.txt",
            attached_to_doctype=agreement.doctype,
            attached_to_name=agreement.name,
            is_private=1,
            content=b"Synthetic agreement payload for download tracking",
        ).insert()

        # Create revision
        rev1 = frappe.get_doc(
            doctype="Aintrix Agreement Revision",
            agreement=agreement.name,
            document_file=file.name,
            reason="Initial synthetic document submission",
        ).insert()

        self.assertEqual(rev1.version_number, 1)
        self.assertEqual(rev1.retention_classification, "Permanent Statutory")
        self.assertEqual(json.loads(rev1.download_history or "[]"), [])

        # Record download
        res = record_revision_download(rev1.name)
        self.assertEqual(res["status"], "recorded")
        self.assertEqual(res["total_downloads"], 1)
        self.assertEqual(res["entry"]["user"], "Administrator")
        self.assertEqual(res["entry"]["integrity_sha256"], rev1.integrity_sha256)

        # Get history for revision
        hist = get_download_history(revision_name=rev1.name)
        self.assertEqual(len(hist), 1)
        self.assertEqual(hist[0]["user"], "Administrator")

        # Get download document metadata
        doc_meta = download_revision_document(rev1.name)
        self.assertEqual(doc_meta["integrity_sha256"], rev1.integrity_sha256)
        # Should have recorded second download
        hist2 = get_download_history(revision_name=rev1.name)
        self.assertEqual(len(hist2), 2)

        # Aggregated history on agreement
        agr_hist = get_agreement_download_history(agreement.name)
        self.assertEqual(len(agr_hist), 2)
        self.assertEqual(agr_hist[0]["revision"], rev1.name)
        self.assertEqual(agr_hist[0]["version_number"], 1)

        # Non-admin / restricted denial
        frappe.set_user(owner)
        with self.assertRaises(frappe.PermissionError):
            record_revision_download(rev1.name)
        with self.assertRaises(frappe.PermissionError):
            get_download_history(revision_name=rev1.name)
        with self.assertRaises(frappe.PermissionError):
            get_agreement_download_history(agreement.name)
        with self.assertRaises(frappe.PermissionError):
            download_revision_document(rev1.name)

