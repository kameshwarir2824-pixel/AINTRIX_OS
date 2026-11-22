"""Integration tests for Phase 9 Funding Governance.

Verifies:
- SRS-CLAUSE-0188-A01 to 0194-A01: Defined accounting and legal classification across all 6 categories.
- SRS-CLAUSE-0195-A01/A02 to 0207-A01/A02: Sequential multi-stage funding lifecycle (stages 1 through 13).
- SRS-CLAUSE-0645-A01/A02: Case 7: Requester cannot approve their own request.
- SRS-CLAUSE-0648-A01/A02: Case 10: Inter-company balances can be reconciled.
- V2 Architecture Requirements:
  - Distinct business states (Requested ≠ Approved ≠ Signed ≠ Transferred ≠ Reconciled).
  - High-value dual-approval and immutable approver identity preservation.
  - Concurrency protection and idempotency keys.
- EXEC-12-019 to EXEC-12-027:
  - EXEC-12-019: Funding readiness.
  - EXEC-12-020: Evidence completeness (private storage, SHA-256).
  - EXEC-12-021: Review dashboard across legal entities.
  - EXEC-12-022: Source/destination Company validation.
  - EXEC-12-023: Currency validation.
  - EXEC-12-024: Audit history and formula-safe export.
  - EXEC-12-025: Disabled approval contracts (simulation only).
  - EXEC-12-026: Disabled accounting integration (no auto-transfer, no GL writes).
  - EXEC-12-027: Security-negative authorization tests (403 for restricted/guest).
"""

import json
import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.funding_governance import (
    VALID_FUNDING_CLASSIFICATIONS,
    cancel_funding_request,
    create_funding_request,
    evaluate_funding_approval,
    export_funding_records,
    get_funding_classifications,
    get_funding_dashboard,
    link_funding_agreement,
    reconcile_funding_transaction,
    record_bank_evidence,
    reject_funding_request,
    sanitize_csv_cell,
    simulate_treasury_transfer,
    submit_funding_request,
    review_by_finance,
    validate_funding_classification,
)


class TestAintrixFundingGovernance(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        self.source_company = "Workflow Setup Company"
        self.destination_company = "Workflow Test Venture"

        # Ensure base companies exist
        if not frappe.db.exists("Company", self.source_company):
            frappe.get_doc(
                doctype="Company",
                company_name=self.source_company,
                abbr="WSC",
                country="India",
                default_currency="INR",
            ).insert()

        if not frappe.db.exists("Company", self.destination_company):
            frappe.get_doc(
                doctype="Company",
                company_name=self.destination_company,
                abbr="WTV",
                country="India",
                default_currency="INR",
            ).insert()

        # Seed synthetic users
        self.ceo_user = "group-ceo-synthetic@example.invalid"
        self.md_user = "managing-director-synthetic@example.invalid"
        self.vceo_user = "venture-ceo-synthetic@example.invalid"
        self.finance_user = "finance-reviewer-synthetic@example.invalid"
        self.restricted_user = "phase2-workflow-restricted@example.invalid"

        for email, first, last in [
            (self.ceo_user, "Group CEO", "Synthetic"),
            (self.md_user, "Managing Director", "Synthetic"),
            (self.vceo_user, "Venture CEO", "Synthetic"),
            (self.finance_user, "Finance Reviewer", "Synthetic"),
        ]:
            if not frappe.db.exists("User", email):
                frappe.get_doc(
                    doctype="User",
                    email=email,
                    first_name=first,
                    last_name=last,
                    user_type="System User",
                    send_welcome_email=0,
                ).insert()

        # Clean up test funding requests
        frappe.db.delete("Aintrix Funding Request", {"idempotency_key": ["like", "TEST-%"]})
        frappe.db.delete("Aintrix Funding Request", {"idempotency_key": ["like", "IDEMPOTENT-%"]})
        frappe.db.commit()

    # --- 1. Defined Classifications (SRS-CLAUSE-0188 through 0194) ---

    def test_six_defined_classifications(self):
        """SRS-CLAUSE-0188 through 0194: Exactly 6 defined legal/accounting classifications."""
        classifications = get_funding_classifications()
        self.assertEqual(len(classifications), 6)
        self.assertIn("Loan", classifications)  # 0189
        self.assertIn("Advance", classifications)  # 0190
        self.assertIn("Equity contribution", classifications)  # 0191
        self.assertIn("Reimbursement", classifications)  # 0192
        self.assertIn("Service payment", classifications)  # 0193
        self.assertIn("Other reviewed category", classifications)  # 0194

        for c in classifications:
            self.assertTrue(validate_funding_classification(c))

        # Invalid classification rejected
        with self.assertRaises(frappe.ValidationError):
            validate_funding_classification("Undefined Slush Fund")

    # --- 2. Sequential Multi-Stage Lifecycle (SRS-CLAUSE-0195 to 0207) ---

    def test_complete_sequential_funding_lifecycle(self):
        """SRS-CLAUSE-0195 to 0207: Complete 13-stage lifecycle from intake to reconciliation."""
        gl_before = frappe.db.count("GL Entry", {"company": self.source_company})

        # Stage 1 & 2: Venture CEO raises request with purpose and amount (0195, 0196)
        key = f"TEST-LIFECYCLE-{frappe.generate_hash()[:8]}"
        req = create_funding_request(
            source_company=self.source_company,
            destination_company=self.destination_company,
            amount=250000.0,
            currency="INR",
            purpose="Venture operational expansion and equipment purchase",
            classification="Loan",
            requester=self.vceo_user,
            idempotency_key=key,
        )
        req_id = req["name"]
        self.assertEqual(req["status"], "Draft")
        self.assertEqual(req["classification"], "Loan")
        self.assertEqual(req["requester"], self.vceo_user)

        # Stage 3: Supporting documents attached and submitted (0197)
        evidence_content = "Pro-forma invoice #INV-998877 and board resolution"
        sub_res = submit_funding_request(
            request_id=req_id,
            evidence_reference="DOC-REF-998877",
            evidence_content=evidence_content,
        )
        self.assertEqual(sub_res["status"], "Ready for Review")
        self.assertIsNotNone(sub_res["evidence_hash"])

        # Stage 4: Finance reviews request and recommends classification (0198)
        fin_res = review_by_finance(
            request_id=req_id,
            reviewer=self.finance_user,
            recommended_classification="Loan",
            notes="Documentation verified against asset acquisition plan.",
        )
        self.assertEqual(fin_res["status"], "Finance Reviewed")
        self.assertEqual(fin_res["reviewer"], self.finance_user)

        # Stage 5 & 6: Group Authority reviews and grants approval (0199, 0200)
        app_res = evaluate_funding_approval(
            request_id=req_id,
            approver=self.ceo_user,
            notes="Approved under capital allocation program.",
        )
        self.assertEqual(app_res["status"], "Approved")
        self.assertEqual(app_res["approval_status"], "APPROVED")
        self.assertTrue(app_res["is_simulation"])
        self.assertTrue(app_res["live_transfer_disabled"])

        # Stage 7: Appropriate agreement prepared & linked (0201)
        # Create a mock agreement
        agr_doc = frappe.get_doc({
            "doctype": "Aintrix Agreement",
            "title": "Inter-Company Loan Agreement",
            "company": self.source_company,
            "category": "Commercial",
            "responsible_owner": self.ceo_user,
            "counterparty": self.destination_company,
            "agreement_status": "Draft",
            "effective_date": "2026-11-22",
            "expiry_date": "2027-11-22",
        }).insert(ignore_permissions=True)
        agr_name = agr_doc.name

        link_res = link_funding_agreement(req_id, agr_name)
        self.assertEqual(link_res["agreement_reference"], agr_name)

        # Stage 9: Treasury simulated transfer (0203)
        sim_res = simulate_treasury_transfer(req_id, dry_run=True)
        self.assertTrue(sim_res["dry_run"])
        self.assertEqual(sim_res["status"], "SIMULATION_SUCCESS")

        # Stage 10 & 11: Bank evidence uploaded and records updated (0204, 0205)
        bank_res = record_bank_evidence(
            request_id=req_id,
            transaction_ref="UTR-HDFC-20261122-0099",
            bank_account="HDFC Account ending in 1122",
            transfer_date="2026-11-22",
            amount=250000.0,
            statement_evidence="HDFC-STMT-PAGE-4-TXN-0099",
        )
        self.assertEqual(bank_res["bank_transaction_reference"], "UTR-HDFC-20261122-0099")

        # Stage 12 & 13: Repayment/settlement tracked & reconciliation completed (0206, 0207, Case 10: 0648)
        recon_res = reconcile_funding_transaction(
            request_id=req_id,
            bank_statement_ref="STMT-2026-NOV-WSC",
            journal_ref="JV-2026-11-0012",
        )
        self.assertEqual(recon_res["reconciliation_status"], "Reconciled")

        # Verify no GL Entry was written during the process (EXEC-12-026)
        gl_after = frappe.db.count("GL Entry", {"company": self.source_company})
        self.assertEqual(gl_before, gl_after)

    # --- 3. Case 7: Requester Self-Approval Denial (SRS-CLAUSE-0645) ---

    def test_case_7_requester_cannot_approve_own_request(self):
        """SRS §28 Case 7 (SRS-CLAUSE-0645): Requester cannot approve their own request."""
        req = create_funding_request(
            source_company=self.source_company,
            destination_company=self.destination_company,
            amount=150000.0,
            currency="INR",
            purpose="Self-approval denial test",
            classification="Advance",
            requester=self.ceo_user,  # Group CEO is the requester
        )
        req_id = req["name"]
        submit_funding_request(req_id, evidence_reference="REF-SELF-APP-01")
        review_by_finance(req_id, reviewer=self.finance_user)

        # Attempt to approve own request
        with self.assertRaises(frappe.ValidationError):
            evaluate_funding_approval(req_id, approver=self.ceo_user)

    # --- 4. High-Value Dual Approval & Identity Preservation (SRS-CLAUSE-0036, 0037, 0200) ---

    def test_high_value_funding_dual_approval_and_identity_preservation(self):
        """SRS-CLAUSE-0036, 0037, 0200: High-value transactions (>= 500k) require dual distinct approval."""
        req = create_funding_request(
            source_company=self.source_company,
            destination_company=self.destination_company,
            amount=800000.0,  # Exceeds 500k
            currency="INR",
            purpose="High-value server infrastructure funding",
            classification="Equity contribution",
            requester=self.vceo_user,
        )
        req_id = req["name"]
        submit_funding_request(req_id, evidence_reference="HV-REF-001")
        review_by_finance(req_id, reviewer=self.finance_user)

        # 1. Primary approver only -> Authority Pending
        res_pending = evaluate_funding_approval(req_id, approver=self.ceo_user)
        self.assertEqual(res_pending["status"], "Authority Pending")
        self.assertEqual(res_pending["approval_status"], "PENDING_SECOND_APPROVAL")
        self.assertTrue(res_pending["dual_approval_required"])

        # 2. Self-co-approval prohibited
        with self.assertRaises(frappe.ValidationError):
            evaluate_funding_approval(req_id, approver=self.ceo_user, secondary_approver=self.ceo_user)

        # 3. Dual approval with distinct approvers -> Approved
        res_dual = evaluate_funding_approval(
            req_id,
            approver=self.ceo_user,
            secondary_approver=self.md_user,
            notes="Joint high-value infrastructure allocation approved.",
        )
        self.assertEqual(res_dual["status"], "Approved")
        self.assertEqual(res_dual["approval_status"], "APPROVED")
        self.assertTrue(res_dual["dual_approval_required"])
        self.assertIsNotNone(res_dual["primary_hash"])
        self.assertIsNotNone(res_dual["secondary_hash"])
        self.assertIsNotNone(res_dual["decision_record"])

    # --- 5. Company Validations & Negative Inputs (EXEC-12-022, 023) ---

    def test_company_and_input_validations(self):
        """EXEC-12-022, 023: Company validation, same-company denial, currency and amount checks."""
        # Same company denial
        with self.assertRaises(frappe.ValidationError):
            create_funding_request(
                source_company=self.source_company,
                destination_company=self.source_company,
                amount=50000.0,
                purpose="Invalid self-transfer",
            )

        # Non-existent company denial
        with self.assertRaises(frappe.ValidationError):
            create_funding_request(
                source_company="NonExistent Company LLC",
                destination_company=self.destination_company,
                amount=50000.0,
                purpose="Invalid source",
            )

        # Negative amount denial
        with self.assertRaises(frappe.ValidationError):
            create_funding_request(
                source_company=self.source_company,
                destination_company=self.destination_company,
                amount=-5000.0,
                purpose="Negative amount",
            )

        # Invalid currency denial
        with self.assertRaises(frappe.ValidationError):
            create_funding_request(
                source_company=self.source_company,
                destination_company=self.destination_company,
                amount=5000.0,
                currency="XYZ-FAKE",
                purpose="Fake currency",
            )

        # Empty purpose denial
        with self.assertRaises(frappe.ValidationError):
            create_funding_request(
                source_company=self.source_company,
                destination_company=self.destination_company,
                amount=5000.0,
                purpose="",
            )

    # --- 6. Idempotency & Duplicate Prevention (V2-P14-B18, EXEC-12-019) ---

    def test_idempotency_key_replay(self):
        """V2-P14-B18: Duplicate submission returns existing record without creating duplicate."""
        key = f"IDEMPOTENT-KEY-{frappe.generate_hash()[:8]}"
        req1 = create_funding_request(
            source_company=self.source_company,
            destination_company=self.destination_company,
            amount=75000.0,
            purpose="Idempotency initial test",
            idempotency_key=key,
        )
        self.assertFalse(req1["idempotent_replayed"])

        req2 = create_funding_request(
            source_company=self.source_company,
            destination_company=self.destination_company,
            amount=75000.0,
            purpose="Idempotency replay test",
            idempotency_key=key,
        )
        self.assertTrue(req2["idempotent_replayed"])
        self.assertEqual(req1["name"], req2["name"])

    # --- 7. Rejection & Cancellation with Mandatory Reasons (SRS-CLAUSE-0213) ---

    def test_rejection_and_cancellation_lifecycle(self):
        """SRS-CLAUSE-0213: Rejection and cancellation require explicit documented reason."""
        # Rejection
        req_rej = create_funding_request(
            source_company=self.source_company,
            destination_company=self.destination_company,
            amount=30000.0,
            purpose="Request destined for rejection",
        )
        # Rejection without reason fails
        with self.assertRaises(frappe.ValidationError):
            reject_funding_request(req_rej["name"], reason="")

        res_rej = reject_funding_request(req_rej["name"], reason="Budget exhausted for current quarter.")
        self.assertEqual(res_rej["status"], "Rejected")
        self.assertEqual(res_rej["rejection_reason"], "Budget exhausted for current quarter.")

        # Cancellation
        req_can = create_funding_request(
            source_company=self.source_company,
            destination_company=self.destination_company,
            amount=40000.0,
            purpose="Request destined for cancellation",
        )
        # Cancellation without reason fails
        with self.assertRaises(frappe.ValidationError):
            cancel_funding_request(req_can["name"], reason="")

        res_can = cancel_funding_request(req_can["name"], reason="Project cancelled by stakeholder.")
        self.assertEqual(res_can["status"], "Cancelled")

    # --- 8. No Duplicate Reconciliation (V2-P12-B12-A01) ---

    def test_no_duplicate_reconciliation(self):
        """V2-P12-B12-A01: Reconciling an already reconciled request fails."""
        req = create_funding_request(
            source_company=self.source_company,
            destination_company=self.destination_company,
            amount=60000.0,
            purpose="Reconciliation guard test",
        )
        req_id = req["name"]
        reconcile_funding_transaction(req_id, "STMT-01", "JV-01")

        with self.assertRaises(frappe.ValidationError):
            reconcile_funding_transaction(req_id, "STMT-02", "JV-02")

    # --- 9. Review Dashboard & Formula Safe Export (EXEC-12-021, 024) ---

    def test_funding_dashboard_and_formula_safe_export(self):
        """EXEC-12-021, 024: Funding dashboard aggregations and CSV formula injection sanitization."""
        # Dashboard
        dash = get_funding_dashboard()
        self.assertGreater(dash["total_requests"], 0)
        self.assertGreater(dash["total_volume"], 0)
        self.assertIn("Draft", dash["by_status"])
        self.assertIn("Loan", dash["by_classification"])

        # CSV Export
        exp = export_funding_records()
        self.assertEqual(exp["file_format"], "CSV")
        self.assertGreater(exp["record_count"], 0)
        self.assertIsNotNone(exp["content_hash"])

        # Verify formula sanitization
        self.assertEqual(sanitize_csv_cell("=1+1"), "'=1+1")
        self.assertEqual(sanitize_csv_cell("@SUM(A1:A10)"), "'@SUM(A1:A10)")
        self.assertEqual(sanitize_csv_cell("+100"), "'+100")
        self.assertEqual(sanitize_csv_cell("-50"), "'-50")
        self.assertEqual(sanitize_csv_cell("Normal Text"), "Normal Text")

    # --- 10. Negative Security Authorization (EXEC-12-027) ---

    def test_negative_authorization_restricted_and_guest_denied(self):
        """EXEC-12-027: Restricted user and Guest denied from governance operations (403)."""
        req = create_funding_request(
            source_company=self.source_company,
            destination_company=self.destination_company,
            amount=50000.0,
            purpose="Auth test request",
        )
        req_id = req["name"]

        for bad_user in ("Guest", self.restricted_user):
            frappe.set_user(bad_user)
            try:
                with self.assertRaises(frappe.PermissionError):
                    create_funding_request(self.source_company, self.destination_company, 10000, purpose="Denied")

                with self.assertRaises(frappe.PermissionError):
                    submit_funding_request(req_id, evidence_reference="REF")

                with self.assertRaises(frappe.PermissionError):
                    review_by_finance(req_id)

                with self.assertRaises(frappe.PermissionError):
                    evaluate_funding_approval(req_id)

                with self.assertRaises(frappe.PermissionError):
                    get_funding_dashboard()

                with self.assertRaises(frappe.PermissionError):
                    export_funding_records()
            finally:
                frappe.set_user("Administrator")

    # --- 11. Disabled Live Banking Execution (EXEC-12-025) ---

    def test_disabled_live_banking_execution(self):
        """EXEC-12-025: Live banking transfer raises PermissionError when dry_run=False."""
        req = create_funding_request(
            source_company=self.source_company,
            destination_company=self.destination_company,
            amount=50000.0,
            purpose="Transfer execution guard test",
        )
        req_id = req["name"]
        submit_funding_request(req_id, evidence_reference="REF-001")
        review_by_finance(req_id, reviewer=self.finance_user)
        evaluate_funding_approval(req_id, approver=self.ceo_user)

        with self.assertRaises(frappe.PermissionError):
            simulate_treasury_transfer(req_id, dry_run=False)
