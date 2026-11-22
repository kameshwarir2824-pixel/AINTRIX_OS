import json
import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.registry_files import require_private_registry_file
from aintrix_os.aintrix_os.doctype.aintrix_agreement.aintrix_agreement import (
    VALID_RETENTION_CLASSIFICATIONS,
    STANDARD_DOCUMENT_CATEGORIES,
    STANDARD_AGREEMENT_TYPES,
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

    def test_all_standard_agreement_types(self):
        """Verifies SRS Section 11 all 11 agreement types (SRS-CLAUSE-0254-A01 to 0264-A01)."""
        frappe.set_user("Administrator")
        owner = "phase2-workflow-restricted@example.invalid"

        expected_types = {
            "Inter-company",
            "Loan",
            "Service",
            "Employment",
            "Consultancy",
            "Client",
            "Vendor",
            "NDA",
            "Shareholder",
            "Board resolutions",
            "Governance documents",
        }
        self.assertEqual(STANDARD_AGREEMENT_TYPES, expected_types)

        for agr_type in expected_types:
            doc = frappe.get_doc(
                doctype="Aintrix Agreement",
                title=f"Synthetic {agr_type} Agreement",
                category="Legal",
                agreement_type=agr_type,
                company="Workflow Test Venture",
                responsible_owner=owner,
                counterparty=f"Synthetic {agr_type} Party",
                effective_date="2026-11-01",
                expiry_date="2027-11-01",
            ).insert()
            self.assertEqual(doc.agreement_type, agr_type)

        # Invalid agreement type rejected
        invalid_type_doc = frappe.get_doc(
            doctype="Aintrix Agreement",
            title="Invalid type test",
            category="Legal",
            agreement_type="Arbitrary Non-Standard Type",
            company="Workflow Test Venture",
            responsible_owner=owner,
            counterparty="Party",
            effective_date="2026-11-01",
            expiry_date="2027-11-01",
        )
        with self.assertRaises(frappe.ValidationError):
            invalid_type_doc.insert()

    def test_template_lifecycle_and_approval_history(self):
        """Verifies template creation, maintenance, approval record requirement, retirement, and retained history

        (SRS-CLAUSE-0265-A01, 0266-A01, 0267-A01, 0268-A01, 0270-A01, 0271-A01, 0651-A01, 0651-A02)."""
        frappe.set_user("Administrator")
        owner = "phase2-workflow-restricted@example.invalid"

        # 1. Create draft template (0265-A01)
        template = frappe.get_doc(
            doctype="Aintrix Agreement",
            title="Standard NDA Template v1",
            category="Legal",
            agreement_type="NDA",
            company="Workflow Test Venture",
            responsible_owner=owner,
            counterparty="Standard Form Template",
            effective_date="2026-11-01",
            expiry_date="2028-11-01",
            is_template=1,
            template_status="Draft",
            notes="Initial draft of standard NDA template",
        ).insert()
        self.assertEqual(template.is_template, 1)
        self.assertEqual(template.template_status, "Draft")

        # 2. Maintain template (0266-A01)
        template.notes = "Updated template notes during legal drafting"
        template.save()
        template.reload()
        self.assertEqual(template.notes, "Updated template notes during legal drafting")

        # 3. Attach file and create revision / amendment (0267-A01, 0271-A01)
        file = frappe.get_doc(
            doctype="File",
            file_name=f"{template.name}-template-v1.txt",
            attached_to_doctype=template.doctype,
            attached_to_name=template.name,
            is_private=1,
            content=b"STANDARD NON-DISCLOSURE AGREEMENT TEMPLATE V1",
        ).insert()

        rev1 = frappe.get_doc(
            doctype="Aintrix Agreement Revision",
            agreement=template.name,
            document_file=file.name,
            reason="Initial legal drafting of NDA template",
        ).insert()
        self.assertEqual(rev1.version_number, 1)

        # 4. Approving template without approval record is rejected (0268-A01)
        template.template_status = "Approved"
        with self.assertRaises(frappe.ValidationError):
            template.save()

        # 5. Approving with approval record succeeds (0268-A01, 0271-A01, 0651-A01, 0651-A02)
        template.reload()
        template.approval_record = "Approved by General Counsel and Board Governance Committee on 2026-11-15"
        template.template_status = "Approved"
        template.save()
        template.reload()
        self.assertEqual(template.template_status, "Approved")
        self.assertIn("General Counsel", template.approval_record)

        # 6. Retiring obsolete version (0270-A01)
        template.template_status = "Retired"
        template.save()
        template.reload()
        self.assertEqual(template.template_status, "Retired")

        # 7. Retired templates cannot be reinstated (0270-A01 immutability)
        template.template_status = "Approved"
        with self.assertRaises(frappe.ValidationError):
            template.save()

        template.reload()
        template.template_status = "Draft"
        with self.assertRaises(frappe.ValidationError):
            template.save()

    def test_executed_agreement_immutability_and_evidence(self):
        """Verifies executed agreement cannot be silently modified, revisions are restricted,

        critical financial/legal evidence is retained, and private storage is enforced
        (SRS-CLAUSE-0652-A01, 0652-A02, 0499-A01, 0516-A01, 0517-A02)."""
        frappe.set_user("Administrator")
        owner = "phase2-workflow-restricted@example.invalid"

        agreement = frappe.get_doc(
            doctype="Aintrix Agreement",
            title="Strategic Vendor Agreement",
            category="Vendor",
            agreement_type="Vendor",
            company="Workflow Test Venture",
            responsible_owner=owner,
            counterparty="Key Hardware Supplier Inc",
            effective_date="2026-11-01",
            expiry_date="2027-11-01",
            retention_classification="Permanent Statutory",
            agreement_status="Draft",
            notes="Ready for execution",
        ).insert()

        # Attach private file
        file = frappe.get_doc(
            doctype="File",
            file_name=f"{agreement.name}-final.txt",
            attached_to_doctype=agreement.doctype,
            attached_to_name=agreement.name,
            is_private=1,
            content=b"Synthetic executed contract evidence",
        ).insert()

        rev = frappe.get_doc(
            doctype="Aintrix Agreement Revision",
            agreement=agreement.name,
            document_file=file.name,
            reason="Final executed contract document",
        ).insert()

        # Transition to Executed
        agreement.agreement_status = "Executed"
        agreement.save()
        agreement.reload()
        self.assertEqual(agreement.agreement_status, "Executed")

        # 1. Executed agreements cannot be reverted to Draft (0652-A02)
        agreement.agreement_status = "Draft"
        with self.assertRaises(frappe.ValidationError):
            agreement.save()
        agreement.reload()

        # 2. Executed agreements cannot be silently modified (0652-A02)
        agreement.title = "Altered Agreement Title"
        with self.assertRaises(frappe.ValidationError):
            agreement.save()
        agreement.reload()

        agreement.counterparty = "New Unknown Entity"
        with self.assertRaises(frappe.ValidationError):
            agreement.save()
        agreement.reload()

        agreement.expiry_date = "2029-01-01"
        with self.assertRaises(frappe.ValidationError):
            agreement.save()
        agreement.reload()

        # 3. Only draft agreements accept new revisions (0652-A02)
        file2 = frappe.get_doc(
            doctype="File",
            file_name=f"{agreement.name}-second.txt",
            attached_to_doctype=agreement.doctype,
            attached_to_name=agreement.name,
            is_private=1,
            content=b"Disallowed post-execution revision",
        ).insert()

        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Agreement Revision",
                agreement=agreement.name,
                document_file=file2.name,
                reason="Attempted stealth alteration",
            ).insert()

        # 4. Critical statutory evidence agreement cannot be deleted (0517-A02)
        with self.assertRaises(frappe.ValidationError):
            agreement.delete()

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
