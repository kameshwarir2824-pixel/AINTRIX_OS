"""Integration tests for Digital Signatures and Signing Workflows (Phase 8).

Verifies:
- SRS-CLAUSE-0274-A01 to 0283-A01: All 9 signing workflow stages.
- SRS-CLAUSE-0284-A01 to 0291-A01: All 8 mandatory audit trail fields.
- SRS-CLAUSE-0292-A01 to 0292-A05: Five execution modalities (Electronic, DSC, Physical, Witnessed, Stamped).
- SRS-CLAUSE-0653-A01, 0653-A02: Retention and immutability of digital signature evidence.
- EXEC-12-009 to EXEC-12-018: Mock provider lifecycle, HMAC, replay, cancellation, expiration, retries, audit report.
"""

from hashlib import sha256
import hmac
import json
import time

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate, today

from aintrix_os.signing_governance import (
    MANDATORY_AUDIT_TRAIL_FIELDS,
    SUPPORTED_SIGNING_MODALITIES,
    assemble_signing_audit_evidence,
    cancel_signing_request,
    dispatch_to_signing_provider,
    distribute_executed_agreement,
    execute_signature_completion,
    generate_signing_audit_report,
    generate_signing_package,
    initiate_signing_sequence,
    store_final_executed_document,
    validate_callback_timestamp,
    verify_approval_gate,
    verify_internal_review,
    verify_mock_callback_hmac,
)


class TestAintrixSigningGovernance(IntegrationTestCase):
    """Integration test suite for Phase 8 digital signature and workflow requirements."""

    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        self.company = "Workflow Test Venture"
        self.owner = "phase2-workflow-restricted@example.invalid"
        self._ensure_synthetic_users()

    def _ensure_synthetic_users(self):
        for user_id in [
            self.owner,
            "signer-one@example.invalid",
            "signer-two@example.invalid",
            "witness@example.invalid",
        ]:
            if not frappe.db.exists("User", user_id):
                u = frappe.new_doc("User")
                u.email = user_id
                u.first_name = "Synthetic User"
                u.enabled = 1
                u.flags.ignore_permissions = True
                u.flags.ignore_password_policy = True
                u.insert()

    def _create_test_agreement_with_revision(self, title_suffix="1"):
        effective = today()
        expiry = add_days(effective, 365)
        agr = frappe.get_doc({
            "doctype": "Aintrix Agreement",
            "title": f"Signing Test Agreement {title_suffix}",
            "category": "Corporate",
            "agreement_type": "Service",
            "company": self.company,
            "responsible_owner": self.owner,
            "counterparty": f"Counterparty {title_suffix}",
            "effective_date": effective,
            "expiry_date": expiry,
            "retention_classification": "Permanent Statutory",
            "agreement_status": "Draft",
            "review_status": "Reviewed",
        }).insert()

        file_doc = frappe.get_doc({
            "doctype": "File",
            "file_name": f"{agr.name}-sign-doc.txt",
            "attached_to_doctype": agr.doctype,
            "attached_to_name": agr.name,
            "is_private": 1,
            "content": b"Synthetic agreement payload for signing tests",
        }).insert()

        rev = frappe.get_doc({
            "doctype": "Aintrix Agreement Revision",
            "agreement": agr.name,
            "document_file": file_doc.name,
            "reason": "Initial signing draft",
        }).insert()

        return agr, rev, file_doc

    # ---------------------------------------------------------------------
    # Test 1: All 9 Signing Workflow Stages (0274-A01 to 0283-A01)
    # ---------------------------------------------------------------------

    def test_complete_nine_stage_signing_workflow(self):
        """Verifies all 9 signing workflow stages from generation to distribution (SRS §10 p.10-11)."""
        agr, rev, file_doc = self._create_test_agreement_with_revision("Workflow9")

        # Stage 1: Agreement generation (0274-A01)
        pkg = generate_signing_package(agr.name, modality="Electronic")
        self.assertEqual(pkg["agreement_id"], agr.name)
        self.assertEqual(pkg["document_version"], 1)
        self.assertEqual(pkg["document_hash"], rev.integrity_sha256)

        # Stage 2: Internal review (0275-A01)
        rev_check = verify_internal_review(agr.name)
        self.assertTrue(rev_check["is_reviewed"])

        # Stage 3: Approval workflow (0276-A01)
        gate_check = verify_approval_gate(agr.name)
        self.assertTrue(gate_check["approval_ready"])

        # Stage 4: Signing sequence (0278-A01)
        signatories = [
            {"role": "Primary Signatory", "identity": "signer-one@example.invalid"},
            {"role": "Secondary Signatory", "identity": "signer-two@example.invalid"},
        ]
        seq_res = initiate_signing_sequence(agr.name, signatories, modality="Electronic")
        self.assertEqual(seq_res["total_signatories"], 2)
        req1 = seq_res["requests"][0]["request_name"]
        req2 = seq_res["requests"][1]["request_name"]

        # Stage 5: Provider integration (0279-A01, EXEC-12-009)
        disp1 = dispatch_to_signing_provider(req1)
        self.assertEqual(disp1["status"], "dispatched")
        self.assertEqual(disp1["provider"], "MockAdapter")

        # Sequence enforcement: Attempting to complete req2 before req1 fails (0278-A01)
        with self.assertRaises(frappe.ValidationError):
            execute_signature_completion(req2)

        # Stage 6: Signature verification (0280-A01, EXEC-12-017)
        comp1 = execute_signature_completion(req1)
        self.assertEqual(comp1["status"], "Mock Completed")
        self.assertRegex(comp1["receipt"], r"^[a-f0-9]{64}$")

        # Now req2 can be completed in order
        dispatch_to_signing_provider(req2)
        comp2 = execute_signature_completion(req2)
        self.assertEqual(comp2["status"], "Mock Completed")

        # Stage 7: Final PDF storage (0281-A01, 0291-A01)
        final_doc = store_final_executed_document(agr.name)
        self.assertEqual(final_doc["status"], "stored")
        self.assertTrue(final_doc["is_private"])
        self.assertRegex(final_doc["document_hash"], r"^[a-f0-9]{64}$")

        # Stage 8: Audit evidence (0282-A01, 0284-A01 to 0291-A01, 0653-A01/A02)
        evidence = assemble_signing_audit_evidence(agr.name)
        self.assertTrue(evidence["mandatory_fields_verified"])
        self.assertTrue(evidence["is_retained"])
        self.assertRegex(evidence["evidence_sha256"], r"^[a-f0-9]{64}$")

        # Stage 9: Distribution to parties (0283-A01)
        recipients = ["signer-one@example.invalid", "signer-two@example.invalid"]
        dist = distribute_executed_agreement(agr.name, recipients)
        self.assertEqual(dist["status"], "distributed")
        self.assertEqual(dist["total_recipients"], 2)
        self.assertEqual(len(dist["distributions"]), 2)
        self.assertTrue(all("access_token" in d for d in dist["distributions"]))

    # ---------------------------------------------------------------------
    # Test 2: All 8 Mandatory Audit Trail Fields (0284-A01 to 0291-A01)
    # ---------------------------------------------------------------------

    def test_eight_mandatory_signing_audit_trail_fields(self):
        """Verifies presence and validity of all 8 mandatory signing audit trail fields (SRS §10 p.11)."""
        agr, rev, file_doc = self._create_test_agreement_with_revision("Audit8")
        signatories = [{"role": "CEO Signatory", "identity": "signer-one@example.invalid"}]
        seq_res = initiate_signing_sequence(agr.name, signatories)
        req_name = seq_res["requests"][0]["request_name"]
        dispatch_to_signing_provider(req_name)
        execute_signature_completion(req_name)
        store_final_executed_document(agr.name)

        evidence = assemble_signing_audit_evidence(agr.name)
        trail = evidence["audit_trail"]

        # 1. Agreement ID (0284-A01)
        self.assertEqual(trail["1_agreement_id"], agr.name)

        # 2. Document version (0285-A01)
        self.assertEqual(trail["2_document_version"], rev.version_number)

        # 3. Document hash (0286-A01)
        self.assertEqual(trail["3_document_hash"], rev.integrity_sha256)

        # 4. Signatory identity (0287-A01)
        self.assertIn("signer-one@example.invalid", trail["4_signatory_identity"])

        # 5. Timestamps (0288-A01)
        self.assertIn("created", trail["5_timestamps"])
        self.assertIn("effective", trail["5_timestamps"])
        self.assertIn("completed", trail["5_timestamps"])

        # 6. Provider transaction ID (0289-A01)
        self.assertTrue(len(trail["6_provider_transaction_id"]) >= 1)
        self.assertTrue(trail["6_provider_transaction_id"][0].startswith("TXN-"))

        # 7. Signature evidence (0290-A01)
        sig_ev = trail["7_signature_evidence"][0]
        self.assertEqual(sig_ev["status"], "Mock Completed")
        self.assertRegex(sig_ev["receipt"], r"^[a-f0-9]{64}$")

        # 8. Final executed document (0291-A01)
        self.assertTrue(trail["8_final_executed_document"].endswith(".pdf"))

    # ---------------------------------------------------------------------
    # Test 3: Five Execution Modalities (0292-A01 to 0292-A05)
    # ---------------------------------------------------------------------

    def test_all_five_execution_modalities(self):
        """Verifies electronic, DSC, physical, witnessed, and stamped modalities (SRS §10 p.11)."""
        # 1. Electronic signing (0292-A01)
        agr1, _, _ = self._create_test_agreement_with_revision("ModalityESign")
        pkg1 = generate_signing_package(agr1.name, modality="Electronic")
        self.assertEqual(pkg1["signing_modality"], "Electronic")

        # 2. DSC (Digital Signature Certificate) (0292-A02)
        agr2, _, _ = self._create_test_agreement_with_revision("ModalityDSC")
        # Missing DSC serial fails
        with self.assertRaises(frappe.ValidationError):
            generate_signing_package(agr2.name, modality="DSC")
        # Valid DSC serial succeeds
        pkg2 = generate_signing_package(agr2.name, modality="DSC", dsc_serial="DSC-CERT-IN-2026-99214")
        self.assertEqual(pkg2["signing_modality"], "DSC")
        self.assertEqual(pkg2["dsc_certificate_serial"], "DSC-CERT-IN-2026-99214")

        # 3. Physical execution (0292-A03)
        agr3, _, _ = self._create_test_agreement_with_revision("ModalityPhysical")
        pkg3 = generate_signing_package(agr3.name, modality="Physical")
        self.assertEqual(pkg3["signing_modality"], "Physical")

        # 4. Witnessing (0292-A04)
        agr4, _, _ = self._create_test_agreement_with_revision("ModalityWitness")
        with self.assertRaises(frappe.ValidationError):
            generate_signing_package(agr4.name, modality="Witnessed")
        pkg4 = generate_signing_package(agr4.name, modality="Witnessed", witness_name="Advocate R. Sharma")
        self.assertEqual(pkg4["signing_modality"], "Witnessed")
        self.assertEqual(pkg4["witness_name"], "Advocate R. Sharma")

        # 5. Stamping / registration (0292-A05)
        agr5, _, _ = self._create_test_agreement_with_revision("ModalityStamp")
        with self.assertRaises(frappe.ValidationError):
            generate_signing_package(agr5.name, modality="Stamped")
        pkg5 = generate_signing_package(agr5.name, modality="Stamped", stamp_duty_ref="IN-DL12345678901234U")
        self.assertEqual(pkg5["signing_modality"], "Stamped")
        self.assertEqual(pkg5["stamp_duty_reference"], "IN-DL12345678901234U")

    # ---------------------------------------------------------------------
    # Test 4: Retention and Immutability of Signature Evidence (0653-A01/A02)
    # ---------------------------------------------------------------------

    def test_signature_evidence_retention_and_immutability(self):
        """Verifies SRS §28 Case 16: Signature evidence is retained and cannot be deleted or bypassed."""
        agr, rev, file_doc = self._create_test_agreement_with_revision("RetainEvidence")
        seq_res = initiate_signing_sequence(agr.name, [{"role": "Signer", "identity": "signer-one@example.invalid"}])
        req_name = seq_res["requests"][0]["request_name"]
        execute_signature_completion(req_name)

        doc = frappe.get_doc("Aintrix Mock Signature", req_name)
        self.assertEqual(doc.status, "Mock Completed")

        # Deletion of signature records prohibited (0653-A02)
        with self.assertRaises(frappe.ValidationError):
            doc.delete()

    # ---------------------------------------------------------------------
    # Test 5: EXEC Requirements (HMAC, Replay, Expiration, Cancellation, Retries, Audit Reports)
    # ---------------------------------------------------------------------

    def test_exec_callback_hmac_and_replay_protection(self):
        """Verifies HMAC signature verification and timestamp replay protection (EXEC-12-011, 012)."""
        key = "synthetic-test-callback-secret-key-32b"
        raw_payload = b'{"request": "MOCK-1", "revision": "REV-1", "timestamp": 1700000000}'
        valid_hmac = hmac.new(key.encode(), raw_payload, sha256).hexdigest()

        # Valid HMAC passes (EXEC-12-011)
        self.assertTrue(verify_mock_callback_hmac(raw_payload, valid_hmac, key))

        # Tampered HMAC rejected
        self.assertFalse(verify_mock_callback_hmac(raw_payload, "tampered-signature-hex", key))

        # Replay protection: Timestamp within 300 seconds passes (EXEC-12-012)
        current_ts = int(time.time())
        self.assertTrue(validate_callback_timestamp(current_ts - 100, max_window_seconds=300))

        # Expired timestamp (>300 seconds) rejected
        self.assertFalse(validate_callback_timestamp(current_ts - 500, max_window_seconds=300))

    def test_exec_cancellation_and_expiration(self):
        """Verifies request cancellation and expiration enforcement (EXEC-12-013, EXEC-12-014)."""
        agr, rev, file_doc = self._create_test_agreement_with_revision("CancelExpire")
        seq_res = initiate_signing_sequence(agr.name, [{"role": "CancelSigner", "identity": "signer-one@example.invalid"}])
        req_name = seq_res["requests"][0]["request_name"]

        # Cancellation (EXEC-12-013)
        cancel_res = cancel_signing_request(req_name, reason="Counterparty requested renegotiation")
        self.assertEqual(cancel_res["status"], "Cancelled")

        # Cancelled request cannot be completed
        with self.assertRaises(frappe.ValidationError):
            execute_signature_completion(req_name)

        # Expiration enforcement (EXEC-12-014): Request in the past cannot be completed
        agr_past, rev_past, _ = self._create_test_agreement_with_revision("PastExpiry")
        # Direct creation with past expiry date
        past_doc = frappe.get_doc({
            "doctype": "Aintrix Mock Signature",
            "revision": rev_past.name,
            "signer_role": "ExpiredSigner",
            "signer_identity": "signer-one@example.invalid",
            "sequence": 1,
            "expires_on": add_days(today(), -5),
            "status": "Pending",
        })
        # bypass initial validate date check to simulate expired record in DB
        past_doc.flags.ignore_validate = True
        past_doc.insert()

        with self.assertRaises(frappe.ValidationError):
            execute_signature_completion(past_doc.name)

    def test_exec_idempotent_retry_and_audit_report(self):
        """Verifies idempotent retries and signing audit reports (EXEC-12-015, EXEC-12-018, EXEC-12-009)."""
        agr, rev, file_doc = self._create_test_agreement_with_revision("RetryAudit")
        seq_res = initiate_signing_sequence(agr.name, [{"role": "RetrySigner", "identity": "signer-one@example.invalid"}])
        req_name = seq_res["requests"][0]["request_name"]

        # First completion
        comp1 = execute_signature_completion(req_name)
        receipt1 = comp1["receipt"]

        # Idempotent retry returns identical receipt (EXEC-12-015, EXEC-12-017)
        comp2 = execute_signature_completion(req_name)
        receipt2 = comp2["receipt"]
        self.assertEqual(receipt1, receipt2)

        # Signing audit report (EXEC-12-018, EXEC-12-009)
        report = generate_signing_audit_report(company=self.company)
        self.assertGreaterEqual(report["total_requests"], 1)
        self.assertIn("status_breakdown", report)
        self.assertIn("lifecycle_summary", report)
        self.assertEqual(report["lifecycle_summary"]["provider"], "MockAdapter")
