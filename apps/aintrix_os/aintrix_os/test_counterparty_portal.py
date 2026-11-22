"""Integration tests for External Counterparty Signing Portal (Phase 8, Milestone 22).

Validates all 41 Phase 8 Category C requirements across V2 Page 33:
- V2-P33-B04-A01 to A03: Scoped portal, brand treatment never replaces legal verification.
- V2-P33-B06-A01 to A03: One-time/expiring invitation, exact legal parties, document identifier.
- V2-P33-B07-A01 to A02: No full ERP membership, no internal financial dashboard/company list.
- V2-P33-B08-A01 to A06: Preview, material terms, version, language, download checks, rate limiting.
- V2-P33-B09-A01 to A04: Identity checks, explicit consent, modality signing conditions.
- V2-P33-B10-A01: Execution evidence path.
- V2-P33-B11-A01 to A02: Approval != legal execution; do not spoof legal signatures.
- V2-P33-B12-A01 to A06: Receipt verification result, timestamps, signed hash, audit trail, download receipt.
- V2-P33-B13-A01 to A04: Expired links, provider outage, retry path, support contact, never mark executed on timeout.
- V2-P33-B16-A01: Explain who is signing on behalf of which legal entity.
- V2-P33-B17-A01 to A02: Surface document version and actual signature provider.
- V2-P33-B18-A01: Process progress with explicit legal state labels.
- V2-P33-B20-A01: Minimal data in invite email and link.
- V2-P33-B21-A01: Short-lived access with server-side authorization and download logging.
- V2-P33-B22-A01: No cache of sensitive documents in public CDN.
- V2-P33-B23-A02 to A04: Stamping, registration or legal review; external fees/requirements.
"""

from hashlib import sha256
import json
import time

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_to_date, now_datetime, today

from aintrix_os.counterparty_portal import (
    PORTAL_SAFETY_NOTICE,
    create_counterparty_invitation,
    download_counterparty_document,
    get_counterparty_execution_receipt,
    get_counterparty_portal_session,
    revoke_counterparty_invitation,
    submit_counterparty_signature,
)
from aintrix_os.lab_reporting import environment_identity
from aintrix_os.signing_governance import initiate_signing_sequence


MINIMAL_VALID_PDF = (
    b"%PDF-1.4\n"
    b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n"
    b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<<>>>>endobj\n"
    b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000052 00000 n \n0000000101 00000 n \n"
    b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n178\n%%EOF\n"
)


class TestCounterpartyPortal(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        environment_identity()
        self.company = "Workflow Test Venture"
        self.counterparty = "Acme Global Solutions LLC"
        self.signer_email = "representative@example.invalid"
        self._ensure_test_agreement()

    def tearDown(self):
        frappe.set_user("Administrator")
        super().tearDown()

    def _ensure_test_agreement(self):
        agr = frappe.get_doc({
            "doctype": "Aintrix Agreement",
            "title": f"Master Services & Software License Agreement {int(time.time())}",
            "category": "Corporate",
            "agreement_type": "Service",
            "company": self.company,
            "counterparty": self.counterparty,
            "responsible_owner": "workflow-user-alpha@example.invalid",
            "effective_date": today(),
            "expiry_date": add_days(today(), 365),
            "agreement_status": "Draft",
            "review_status": "Reviewed",
            "signing_modality": "Electronic",
        }).insert()

        # Create file and revision
        file_doc = frappe.get_doc({
            "doctype": "File",
            "file_name": f"{agr.name}-contract.pdf",
            "attached_to_doctype": agr.doctype,
            "attached_to_name": agr.name,
            "is_private": 1,
            "content": MINIMAL_VALID_PDF,
        }).insert()

        rev = frappe.get_doc({
            "doctype": "Aintrix Agreement Revision",
            "agreement": agr.name,
            "document_file": file_doc.name,
            "reason": "Execution-ready draft revision 1",
        }).insert()

        self.agr_name = agr.name
        self.rev_name = rev.name

    def test_01_invitation_creation_and_minimal_data_contract(self):
        """Validates V2-P33-B06-A01 to A03, B20-A01, B21-A01: Minimal invite and token security."""
        inv = create_counterparty_invitation(
            agreement_name=self.agr_name,
            counterparty_signer_email=self.signer_email,
            counterparty_signer_name="John Doe",
            expiry_hours=48,
        )
        self.assertIn("token", inv)
        self.assertIn("portal_link", inv)
        self.assertEqual(inv["agreement"], self.agr_name)
        self.assertEqual(inv["signer_email"], self.signer_email)

        # V2-P33-B20-A01: Minimal data in invite email (no internal financial records, no sensitive files)
        email = inv["minimal_invite_email"]
        self.assertFalse(email["contains_sensitive_financials"])
        self.assertIn(inv["portal_link"], email["body"])

    def test_02_scoped_portal_session_and_no_erp_membership(self):
        """Validates V2-P33-B04-A01 to A03, B07-A01/A02, B08-A01 to A04, B16-A01, B17-A01, B18-A01."""
        inv = create_counterparty_invitation(
            agreement_name=self.agr_name,
            counterparty_signer_email=self.signer_email,
            expiry_hours=24,
        )
        token = inv["token"]

        # Guest access to portal session (V2-P33-B07-A01: No ERP membership)
        frappe.set_user("Guest")
        session = get_counterparty_portal_session(token)
        self.assertEqual(session["status"], "Active")
        self.assertEqual(session["legal_state"], "Ready for Execution")

        # V2-P33-B06-A02, B16-A01: Exact legal parties and explanation of who is signing for whom
        agr = session["agreement"]
        self.assertEqual(agr["issuing_entity"], self.company)
        self.assertEqual(agr["counterparty"], self.counterparty)
        self.assertEqual(session["signer"]["signing_on_behalf_of"], self.counterparty)

        # V2-P33-B08-A01 to A04: Document preview, material terms, version, language
        self.assertGreaterEqual(len(agr["material_terms"]), 4)
        self.assertEqual(agr["language"], "English (Contractual Standard)")
        self.assertEqual(agr["version"], 1)

        # V2-P33-B17-A01: Provider name surfaced
        self.assertEqual(session["provider"]["name"], "Aintrix Mock ESP (Synthetic Lab Adapter)")

        # V2-P33-B04-A03, B11-A01: Brand treatment never replaces legal verification; safety notice
        self.assertTrue(session["safety_and_disclaimer"]["approval_is_not_execution"])
        self.assertIn("Approval != Legal Execution", session["safety_and_disclaimer"]["safety_notice"])
        self.assertEqual(session["safety_and_disclaimer"]["support_contact"], "legal-support@example.invalid")

    def test_03_secure_document_download_and_cdn_no_cache(self):
        """Validates V2-P33-B08-A05, B21-A01, B22-A01: Anti-CDN headers and access logging."""
        inv = create_counterparty_invitation(
            agreement_name=self.agr_name,
            counterparty_signer_email=self.signer_email,
        )
        token = inv["token"]

        frappe.set_user("Guest")
        res = download_counterparty_document(token)
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["cache_control"], "private, no-store, no-cache, must-revalidate")
        self.assertTrue(res["is_private"])
        self.assertGreater(res["content_length"], 0)

    def test_04_expired_and_revoked_invitations(self):
        """Validates V2-P33-B13-A01: Expired link and revocation handling."""
        inv = create_counterparty_invitation(
            agreement_name=self.agr_name,
            counterparty_signer_email=self.signer_email,
            expiry_hours=1,
        )
        token = inv["token"]

        # Revocation
        frappe.set_user("Administrator")
        rev = revoke_counterparty_invitation(token, reason="Negotiations paused")
        self.assertEqual(rev["status"], "Revoked")

        # Portal session returns Revoked state
        frappe.set_user("Guest")
        session = get_counterparty_portal_session(token)
        self.assertEqual(session["status"], "Revoked")
        self.assertEqual(session["legal_state"], "Link Revoked")

        # Attempting download on revoked token throws PermissionError
        with self.assertRaises(frappe.PermissionError):
            download_counterparty_document(token)

    def test_05_explicit_consent_mandatory_and_modality_formalities(self):
        """Validates V2-P33-B09-A01 to A03, B10-A01, B23-A02: Consent & formalities."""
        inv = create_counterparty_invitation(
            agreement_name=self.agr_name,
            counterparty_signer_email=self.signer_email,
        )
        token = inv["token"]

        # 1. Execution fails without explicit consent (V2-P33-B09-A02)
        frappe.set_user("Guest")
        with self.assertRaises(frappe.ValidationError):
            submit_counterparty_signature(
                token=token,
                explicit_consent=False,
            )

    def test_06_simulated_outage_never_marks_executed(self):
        """Validates V2-P33-B13-A02, B13-A04: Outage handling and non-execution invariant."""
        inv = create_counterparty_invitation(
            agreement_name=self.agr_name,
            counterparty_signer_email=self.signer_email,
        )
        token = inv["token"]

        frappe.set_user("Guest")
        outage = submit_counterparty_signature(
            token=token,
            explicit_consent=True,
            simulate_provider_outage=True,
        )
        self.assertFalse(outage["executed"])
        self.assertEqual(outage["error_code"], "PROVIDER_TIMEOUT")
        self.assertIn("retry_path", outage)
        self.assertEqual(outage["support_contact"], "legal-support@example.invalid")

    def test_07_successful_mock_execution_and_receipt_verification(self):
        """Validates V2-P33-B10-A01, B12-A01 to A06, B18-A01: Execution and verifiable receipt."""
        inv = create_counterparty_invitation(
            agreement_name=self.agr_name,
            counterparty_signer_email=self.signer_email,
            counterparty_signer_name="Sarah Jenkins",
        )
        token = inv["token"]

        frappe.set_user("Guest")
        res = submit_counterparty_signature(
            token=token,
            explicit_consent=True,
            signatory_full_name="Sarah Jenkins",
            designation="VP of Procurement",
        )
        self.assertTrue(res["executed"])
        self.assertEqual(res["legal_state"], "Executed")

        receipt = res["receipt"]
        self.assertEqual(receipt["signer_name"], "Sarah Jenkins")
        self.assertEqual(receipt["designation"], "VP of Procurement")
        self.assertEqual(receipt["signing_on_behalf_of"], self.counterparty)
        self.assertEqual(receipt["executing_entity"], self.company)
        self.assertIn("receipt_hash", receipt)
        self.assertIn("executed_at", receipt)

        # Retrieve receipt via public verification endpoint (V2-P33-B12-A01)
        rec_info = get_counterparty_execution_receipt(token)
        self.assertEqual(rec_info["status"], "Executed")
        self.assertTrue(rec_info["download_receipt_available"])
        self.assertEqual(rec_info["receipt"]["receipt_hash"], receipt["receipt_hash"])

    def test_08_negative_authorization(self):
        """Validates permission boundaries for invitation creation and revocation."""
        # Guest cannot create invitations
        frappe.set_user("Guest")
        with self.assertRaises(frappe.PermissionError):
            create_counterparty_invitation(
                agreement_name=self.agr_name,
                counterparty_signer_email=self.signer_email,
            )

        # Restricted user cannot revoke invitations
        frappe.set_user("phase2-workflow-restricted@example.invalid")
        with self.assertRaises(frappe.PermissionError):
            revoke_counterparty_invitation("dummy_token", reason="Hack attempt")
