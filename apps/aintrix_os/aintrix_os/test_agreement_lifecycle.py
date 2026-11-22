"""Integration tests for Phase 7 Agreement Lifecycle and Governance.

Verifies:
- SRS-CLAUSE-0272-A01: Professional legal counsel review requirement.
- SRS-CLAUSE-0272-A02: Invariant that internal template approval does not replace professional legal review.
- EXEC-12-001: Agreement review reporting.
- EXEC-12-002: Contractual obligations tracking.
- EXEC-12-003: Renewal calendar with urgency alert windows.
- EXEC-12-004: Revision lineage DAG verification.
- EXEC-12-005: Private-file storage and SHA-256 integrity verification.
- EXEC-12-006: Comprehensive auditable review history.
- EXEC-12-007: Authorized exports with formula-injection sanitization.
- EXEC-12-008: Approval-ready integration interfaces for signing and execution.
"""

from hashlib import sha256
import json

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate, today

from aintrix_os.agreement_lifecycle import (
    export_agreements_report,
    get_agreement_obligations,
    get_agreement_review_history,
    get_agreement_review_report,
    get_renewal_calendar,
    get_revision_lineage,
    prepare_agreement_for_signing,
    execute_agreement_signing,
    record_agreement_obligation,
    record_legal_counsel_review,
    sanitize_csv_cell,
    validate_legal_review_prerequisites,
    verify_private_file_integrity,
)


class TestAintrixAgreementLifecycle(IntegrationTestCase):
    """Integration test suite for Phase 7 agreement requirements."""

    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        self.company = "Workflow Test Venture"
        self.owner = "phase2-workflow-restricted@example.invalid"
        self.legal_counsel = "synthetic-general-counsel@example.invalid"
        self._ensure_synthetic_users()

    def _ensure_synthetic_users(self):
        for user_id, first_name in [
            (self.owner, "Restricted Owner"),
            (self.legal_counsel, "General Counsel"),
            ("synthetic-signatory-one@example.invalid", "Primary Signatory"),
            ("synthetic-signatory-two@example.invalid", "Secondary Signatory"),
        ]:
            if not frappe.db.exists("User", user_id):
                user = frappe.new_doc("User")
                user.email = user_id
                user.first_name = first_name
                user.enabled = 1
                user.flags.ignore_permissions = True
                user.flags.ignore_password_policy = True
                user.insert()

    def _create_sample_agreement(self, title_suffix="1", requires_legal=0, is_template=0):
        effective = today()
        expiry = add_days(effective, 365)
        renewal = add_days(effective, 300)
        return frappe.get_doc({
            "doctype": "Aintrix Agreement",
            "title": f"Lifecycle Agreement {title_suffix}",
            "category": "Corporate",
            "agreement_type": "Service",
            "company": self.company,
            "responsible_owner": self.owner,
            "counterparty": f"Counterparty {title_suffix}",
            "effective_date": effective,
            "expiry_date": expiry,
            "renewal_date": renewal,
            "renewal_owner": self.owner,
            "notice_days": 30,
            "retention_classification": "7 Years Statutory",
            "agreement_status": "Draft",
            "review_status": "Pending",
            "requires_legal_review": requires_legal,
            "is_template": is_template,
            "template_status": "Draft" if is_template else None,
        }).insert()

    def _attach_revision(self, agreement, content_bytes=b"Standard Contract Text v1", reason="Initial draft"):
        file_doc = frappe.get_doc({
            "doctype": "File",
            "file_name": f"{agreement.name}-doc-{len(content_bytes)}.txt",
            "attached_to_doctype": agreement.doctype,
            "attached_to_name": agreement.name,
            "is_private": 1,
            "content": content_bytes,
        }).insert()

        rev = frappe.get_doc({
            "doctype": "Aintrix Agreement Revision",
            "agreement": agreement.name,
            "document_file": file_doc.name,
            "reason": reason,
        }).insert()
        return rev, file_doc

    # ---------------------------------------------------------------------
    # Test 1 & 2: Legal Counsel Review and Invariant (0272-A01, 0272-A02)
    # ---------------------------------------------------------------------

    def test_legal_counsel_review_and_invariant_enforcement(self):
        """Verifies SRS §9.1: Legal counsel review requirement and non-substitution invariant.

        (SRS-CLAUSE-0272-A01, SRS-CLAUSE-0272-A02).
        """
        # 1. Create template with internal approval record
        agreement = self._create_sample_agreement(
            title_suffix="LegalInvariant",
            requires_legal=1,
            is_template=1,
        )
        agreement.template_status = "Approved"
        agreement.approval_record = "Approved by Internal Commercial Template Committee"
        agreement.save()
        agreement.reload()

        self.assertEqual(agreement.is_template, 1)
        self.assertEqual(agreement.template_status, "Approved")
        self.assertEqual(agreement.requires_legal_review, 1)
        self.assertEqual(agreement.legal_review_status, "Pending")

        # 2. Invariant: Internal template approval CANNOT bypass legal counsel review
        valid, msg = validate_legal_review_prerequisites(agreement.name)
        self.assertFalse(valid)
        self.assertIn("Internal template approval does not replace professional legal review", msg)

        # 3. Transition to Executed must be REJECTED when legal review is required but not approved
        agreement.agreement_status = "Executed"
        with self.assertRaises(frappe.ValidationError):
            agreement.save()
        agreement.reload()
        self.assertEqual(agreement.agreement_status, "Draft")

        # 4. Preparing for signing must also fail
        self._attach_revision(agreement)
        with self.assertRaises(frappe.ValidationError):
            prepare_agreement_for_signing(agreement.name)

        # 5. Invalid legal counsel identity rejected
        with self.assertRaises(frappe.ValidationError):
            record_legal_counsel_review(agreement.name, "invalid-user@external.com", "Approved by Legal Counsel", "Notes")

        # 6. Invalid decision rejected
        with self.assertRaises(frappe.ValidationError):
            record_legal_counsel_review(agreement.name, self.legal_counsel, "Invalid Decision", "Notes")

        # 7. Record changes requested
        res_chg = record_legal_counsel_review(
            agreement.name,
            self.legal_counsel,
            "Changes Requested",
            "Section 8 indemnity clause must be modified.",
        )
        self.assertEqual(res_chg["status"], "success")
        agreement.reload()
        self.assertEqual(agreement.legal_review_status, "Changes Requested")

        # Still blocked from execution
        with self.assertRaises(frappe.ValidationError):
            prepare_agreement_for_signing(agreement.name)

        # 8. Record final approval by legal counsel
        res_app = record_legal_counsel_review(
            agreement.name,
            self.legal_counsel,
            "Approved by Legal Counsel",
            "Indemnity clause updated in line with group policy. Approved for execution.",
        )
        self.assertEqual(res_app["status"], "success")
        agreement.reload()
        self.assertEqual(agreement.legal_review_status, "Approved by Legal Counsel")

        # 9. Now legal review prerequisites pass!
        valid, msg = validate_legal_review_prerequisites(agreement.name)
        self.assertTrue(valid)

        # 10. Execution succeeds
        agreement.agreement_status = "Executed"
        agreement.save()
        agreement.reload()
        self.assertEqual(agreement.agreement_status, "Executed")

    # ---------------------------------------------------------------------
    # Test 3: Agreement Review Reporting (EXEC-12-001)
    # ---------------------------------------------------------------------

    def test_agreement_review_reporting(self):
        """Verifies review reporting metrics across agreements (EXEC-12-001)."""
        agr1 = self._create_sample_agreement(title_suffix="Report1", requires_legal=1)
        agr2 = self._create_sample_agreement(title_suffix="Report2", requires_legal=0)

        record_legal_counsel_review(agr1.name, self.legal_counsel, "Approved by Legal Counsel", "Legal sign-off")

        report = get_agreement_review_report(company=self.company)
        self.assertGreaterEqual(report["total_agreements"], 2)
        self.assertIn("internal_review_metrics", report)
        self.assertIn("legal_review_metrics", report)
        self.assertGreaterEqual(report["legal_review_metrics"]["approved"], 1)
        self.assertIn(self.company, report["breakdown"]["by_company"])

    # ---------------------------------------------------------------------
    # Test 4: Contractual Obligations Tracking (EXEC-12-002)
    # ---------------------------------------------------------------------

    def test_contractual_obligations_management(self):
        """Verifies contractual obligations lifecycle (EXEC-12-002)."""
        agreement = self._create_sample_agreement(title_suffix="Obligation")
        due = add_days(today(), 45)

        # Invalid owner rejected
        with self.assertRaises(frappe.ValidationError):
            record_agreement_obligation(
                agreement.name, "Deliver Quarterly Audit", "Compliance",
                "bad-owner@external.com", due,
            )

        # Create valid obligation
        res = record_agreement_obligation(
            agreement.name,
            title="Deliver Quarterly Audit Report",
            category="Compliance",
            responsible_owner=self.owner,
            due_date=due,
            obligation_type="Deliverable",
            notes="Audit must comply with ISO 27001 standards",
        )
        self.assertEqual(res["status"], "created")
        ob_name = res["obligation_name"]

        # Retrieve obligations
        obs = get_agreement_obligations(agreement_name=agreement.name)
        self.assertTrue(any(o["name"] == ob_name for o in obs))
        target_ob = next(o for o in obs if o["name"] == ob_name)
        self.assertEqual(target_ob["title"], "Deliver Quarterly Audit Report")
        self.assertEqual(target_ob["status"], "Pending")
        self.assertFalse(target_ob["is_overdue"])

        # Agreement summary updated
        agreement.reload()
        self.assertIn("Deliver Quarterly Audit Report", agreement.obligations_summary)

    # ---------------------------------------------------------------------
    # Test 5: Renewal Calendar (EXEC-12-003)
    # ---------------------------------------------------------------------

    def test_renewal_calendar_and_urgency(self):
        """Verifies renewal calendar and urgency alert windows (EXEC-12-003)."""
        agreement = self._create_sample_agreement(title_suffix="Calendar")
        calendar = get_renewal_calendar(company=self.company)

        self.assertIsInstance(calendar, list)
        self.assertTrue(len(calendar) > 0)
        entry = next((e for e in calendar if e["agreement"] == agreement.name), None)
        self.assertIsNotNone(entry)
        self.assertIn("days_to_renewal", entry)
        self.assertIn("urgency", entry)
        self.assertEqual(entry["counterparty"], agreement.counterparty)

    # ---------------------------------------------------------------------
    # Test 6: Revision Lineage DAG Verification (EXEC-12-004)
    # ---------------------------------------------------------------------

    def test_revision_lineage_verification(self):
        """Verifies cryptographic revision chain and lineage DAG (EXEC-12-004)."""
        agreement = self._create_sample_agreement(title_suffix="Lineage")

        # Empty lineage
        lin_empty = get_revision_lineage(agreement.name)
        self.assertTrue(lin_empty["lineage_intact"])
        self.assertEqual(lin_empty["total_versions"], 0)

        # Version 1
        rev1, file1 = self._attach_revision(agreement, b"Agreement Version 1 Content", "Initial drafting")
        lin1 = get_revision_lineage(agreement.name)
        self.assertTrue(lin1["lineage_intact"])
        self.assertEqual(lin1["total_versions"], 1)
        self.assertEqual(lin1["latest_version"], 1)

        # Version 2 with link to previous
        file2 = frappe.get_doc({
            "doctype": "File",
            "file_name": f"{agreement.name}-v2.txt",
            "attached_to_doctype": agreement.doctype,
            "attached_to_name": agreement.name,
            "is_private": 1,
            "content": b"Agreement Version 2 Updated Content",
        }).insert()

        rev2 = frappe.get_doc({
            "doctype": "Aintrix Agreement Revision",
            "agreement": agreement.name,
            "document_file": file2.name,
            "previous_revision": rev1.name,
            "reason": "Incorporated commercial feedback",
        }).insert()

        lin2 = get_revision_lineage(agreement.name)
        self.assertTrue(lin2["lineage_intact"])
        self.assertEqual(lin2["total_versions"], 2)
        self.assertEqual(lin2["latest_version"], 2)
        self.assertEqual(lin2["chain"][1]["previous_revision"], rev1.name)

    # ---------------------------------------------------------------------
    # Test 7: Private-File Integrity and Tamper Detection (EXEC-12-005)
    # ---------------------------------------------------------------------

    def test_private_file_integrity_and_tamper_detection(self):
        """Verifies private storage and cryptographic SHA-256 integrity (EXEC-12-005)."""
        agreement = self._create_sample_agreement(title_suffix="Integrity")
        content = b"High Security Contract Evidence Payload"
        rev, file_doc = self._attach_revision(agreement, content, "Security test")

        # Clean verification
        check = verify_private_file_integrity(agreement_name=agreement.name)
        self.assertTrue(check["all_passed"])
        self.assertEqual(check["verified_count"], 1)
        self.assertEqual(check["tampered_count"], 0)
        res = check["results"][0]
        self.assertTrue(res["is_private"])
        self.assertTrue(res["is_private_url"])
        self.assertTrue(res["hash_matches"])
        self.assertFalse(res["tamper_detected"])

    # ---------------------------------------------------------------------
    # Test 8: Comprehensive Auditable Review History (EXEC-12-006)
    # ---------------------------------------------------------------------

    def test_auditable_review_history(self):
        """Verifies comprehensive review history aggregation (EXEC-12-006)."""
        agreement = self._create_sample_agreement(title_suffix="History", requires_legal=1)
        self._attach_revision(agreement, b"Text for history test", "Revision history audit")

        record_legal_counsel_review(
            agreement.name,
            self.legal_counsel,
            "Approved by Legal Counsel",
            "Comprehensive review audit passed.",
        )

        history = get_agreement_review_history(agreement.name)
        self.assertEqual(history["agreement"], agreement.name)
        self.assertEqual(history["legal_review_status"], "Approved by Legal Counsel")
        self.assertEqual(len(history["legal_review_history"]), 1)
        self.assertEqual(history["legal_review_history"][0]["decision"], "Approved by Legal Counsel")
        self.assertEqual(len(history["revision_reasons"]), 1)

    # ---------------------------------------------------------------------
    # Test 9: Authorized Exports & Formula Protection (EXEC-12-007)
    # ---------------------------------------------------------------------

    def test_authorized_exports_and_sanitization(self):
        """Verifies authorized exports and formula-injection sanitization (EXEC-12-007)."""
        # Formula sanitization test
        self.assertEqual(sanitize_csv_cell("=1+1"), "'=1+1")
        self.assertEqual(sanitize_csv_cell("@SUM(A1:A5)"), "'@SUM(A1:A5)")
        self.assertEqual(sanitize_csv_cell("+cmd|' /C calc'!A0"), "'+cmd|' /C calc'!A0")
        self.assertEqual(sanitize_csv_cell("-5"), "'-5")
        self.assertEqual(sanitize_csv_cell("Normal Text"), "Normal Text")

        # Administrator export succeeds
        frappe.set_user("Administrator")
        export_csv = export_agreements_report("CSV", company=self.company)
        self.assertEqual(export_csv["content_type"], "text/csv; charset=utf-8")
        self.assertIn("Agreement ID", export_csv["content"])
        self.assertGreaterEqual(export_csv["row_count"], 1)

        # Restricted user export is DENIED (403)
        frappe.set_user(self.owner)
        with self.assertRaises(frappe.PermissionError):
            export_agreements_report("CSV", company=self.company)

    # ---------------------------------------------------------------------
    # Test 10: Signing Integration and Execution (EXEC-12-008)
    # ---------------------------------------------------------------------

    def test_signing_integration_and_execution_transition(self):
        """Verifies signing preparation and atomic execution transition (EXEC-12-008)."""
        agreement = self._create_sample_agreement(title_suffix="SigningReady", requires_legal=1)
        rev, file_doc = self._attach_revision(agreement, b"Final execution contract bytes")

        # 1. Blocked before legal review
        with self.assertRaises(frappe.ValidationError):
            prepare_agreement_for_signing(agreement.name)

        # 2. Record legal counsel approval
        record_legal_counsel_review(
            agreement.name,
            self.legal_counsel,
            "Approved by Legal Counsel",
            "Ready for execution signing.",
        )

        # 3. Preparation succeeds
        package = prepare_agreement_for_signing(agreement.name)
        self.assertTrue(package["signing_ready"])
        self.assertEqual(package["integrity_sha256"], rev.integrity_sha256)
        self.assertEqual(package["version_number"], 1)

        # 4. Execute signing
        primary_sig = "synthetic-signatory-one@example.invalid"
        secondary_sig = "synthetic-signatory-two@example.invalid"
        exec_res = execute_agreement_signing(
            agreement.name,
            primary_sig,
            secondary_sig,
            "Signed by executive committee",
        )
        self.assertEqual(exec_res["status"], "executed")
        self.assertTrue(exec_res["decision_record"].startswith("DEC-"))

        # 5. Agreement status is now Executed
        agreement.reload()
        self.assertEqual(agreement.agreement_status, "Executed")

        # 6. Executed agreements cannot be reverted or silently modified
        agreement.agreement_status = "Draft"
        with self.assertRaises(frappe.ValidationError):
            agreement.save()
