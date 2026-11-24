"""Comprehensive verification of Access Governance, Delegation Models, and DoA Matrix."""

import json
from unittest.mock import MagicMock, patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate, nowdate

from .aintrix_access_proposal import is_expired, preview_access_change
from aintrix_os.aintrix_os.doctype.aintrix_delegation_authority.aintrix_delegation_authority import (
    evaluate_authority
)
from aintrix_os.aintrix_os.doctype.aintrix_proposal_expiry.aintrix_proposal_expiry import (
    record_expired_proposals
)
from aintrix_os.aintrix_os.page.aintrix_access_review.aintrix_access_review import get_review

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "User", "Aintrix Access Proposal"]

SYNTHETIC_PRINCIPAL_1 = "workflow-user-alpha@example.invalid"
SYNTHETIC_DELEGATE = "workflow-delegate@example.invalid"
RESTRICTED_USER = "phase2-workflow-restricted@example.invalid"
TEST_COMPANY = "Workflow Test Venture"


def ensure_synthetic_user(email, first_name):
    if not frappe.db.exists("User", email):
        user = frappe.get_doc({
            "doctype": "User",
            "email": email,
            "first_name": first_name,
            "send_welcome_email": 0
        })
        user.insert(ignore_permissions=True)
        frappe.db.commit()


class TestAintrixAccessProposal(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ensure_synthetic_user(SYNTHETIC_PRINCIPAL_1, "Alpha")
        ensure_synthetic_user(SYNTHETIC_DELEGATE, "Delegate")
        frappe.set_user("Administrator")
        from aintrix_os.lab_reporting import environment_identity
        environment_identity()
        purpose = "Synthetic retained access-test evidence sentinel"
        if not frappe.db.exists("Aintrix Access Proposal", {"purpose": purpose}):
            frappe.get_doc(doctype="Aintrix Access Proposal", company=TEST_COMPANY,
                           principal=SYNTHETIC_PRINCIPAL_1, purpose=purpose,
                           valid_from="2000-01-01", valid_until="2099-12-31").insert()
        frappe.db.commit()
        cls.retained_proposals = tuple(frappe.get_all("Aintrix Access Proposal", pluck="name"))

    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        # Isolate each case without deleting retained evidence from previous runs.
        frappe.db.savepoint("aintrix_access_case")
        self.addCleanup(self.rollback_case)

    def rollback_case(self):
        frappe.set_user("Administrator")
        frappe.db.rollback(save_point="aintrix_access_case")

    def tearDown(self):
        frappe.set_user("Administrator")
        super().tearDown()

    def test_existing_proposal_evidence_is_preserved(self):
        for name in self.retained_proposals:
            self.assertTrue(frappe.db.exists("Aintrix Access Proposal", name))

    def create_proposal(self, **kwargs):
        payload = {
            "doctype": "Aintrix Access Proposal",
            "company": TEST_COMPANY,
            "requester": "Administrator",
            "principal": SYNTHETIC_PRINCIPAL_1,
            "access_category": "Operational",
            "purpose": "Synthetic access evaluation",
            "valid_from": nowdate(),
            "valid_until": add_days(nowdate(), 30),
            "review_status": "Pending",
            "is_delegation": 0,
            "withdrawn": 0
        }
        payload.update(kwargs)
        doc = frappe.get_doc(payload)
        doc.insert()
        return doc

    def test_expiry_includes_last_valid_day(self):
        """Preserve existing test: validity includes the stated end date."""
        self.assertFalse(is_expired("2026-11-17", "2026-11-16"))
        self.assertFalse(is_expired("2026-11-17", "2026-11-17"))
        self.assertTrue(is_expired("2026-11-17", "2026-11-18"))

    def test_proposal_lifecycle_and_creation(self):
        """EXEC-10-001: Access proposal lifecycle support with full audit metadata."""
        proposal = self.create_proposal(
            access_category="Financial",
            purpose="Financial reporting review"
        )
        self.assertTrue(proposal.name.startswith("ACC-PROP-"))
        self.assertEqual(proposal.review_status, "Pending")
        self.assertIsNone(proposal.reviewed_at)
        self.assertIsNone(proposal.review_owner)

    def test_validation_rejects_non_synthetic_user_and_requester(self):
        """SRS §3.4: Enforce synthetic user requirements."""
        with self.assertRaises(frappe.ValidationError):
            self.create_proposal(principal="Administrator")  # Does not end with @example.invalid

        with self.assertRaises(frappe.ValidationError):
            self.create_proposal(requester="Guest")  # Guest is not Administrator or @example.invalid

    def test_validation_rejects_invalid_date_range(self):
        """Proposal dates must be chronologically valid."""
        with self.assertRaises(frappe.ValidationError):
            self.create_proposal(
                valid_from="2026-12-01",
                valid_until="2026-11-30"
            )

    def test_review_transition_and_history(self):
        """EXEC-10-002, SRS-CLAUSE-0214-A01: Review status transitions and audit history."""
        proposal = self.create_proposal()
        proposal.review_status = "Reviewed"
        proposal.save()

        proposal.reload()
        self.assertEqual(proposal.review_status, "Reviewed")
        self.assertEqual(proposal.review_owner, "Administrator")
        self.assertIsNotNone(proposal.reviewed_at)

        # Core fields cannot change once reviewed
        proposal.purpose = "Attempted tampering after review"
        with self.assertRaises(frappe.ValidationError):
            proposal.save()

    def test_rejection_requires_reason_and_is_terminal(self):
        """SRS-CLAUSE-0213-A01: Rejection requires non-empty reason and is terminal."""
        proposal = self.create_proposal()

        # Rejection without reason fails
        proposal.review_status = "Rejected"
        proposal.rejection_reason = ""
        with self.assertRaises(frappe.ValidationError):
            proposal.save()

        # Reload document before reapplying valid change to prevent timestamp mismatch
        proposal.reload()
        proposal.review_status = "Rejected"
        proposal.rejection_reason = "Insufficient business justification provided for operational access."
        proposal.save()

        proposal.reload()
        self.assertEqual(proposal.review_status, "Rejected")
        self.assertEqual(proposal.review_owner, "Administrator")
        self.assertIsNotNone(proposal.reviewed_at)

        # Terminal state: cannot edit rejected proposal
        proposal.purpose = "Trying to change purpose of rejected proposal"
        with self.assertRaises(frappe.ValidationError):
            proposal.save()

    def test_withdrawal_is_terminal(self):
        """Withdrawn proposals are retained and cannot be reopened or edited."""
        proposal = self.create_proposal()
        proposal.withdrawn = 1
        proposal.save()

        proposal.reload()
        self.assertEqual(proposal.withdrawn, 1)

        # Cannot edit or reopen
        proposal.withdrawn = 0
        with self.assertRaises(frappe.ValidationError):
            proposal.save()

    def test_proposal_deletion_denied(self):
        """Proposals cannot be deleted to preserve immutable audit trail."""
        proposal = self.create_proposal()
        with self.assertRaises(frappe.ValidationError):
            proposal.delete()

    def test_scheduled_expiry_idempotency_and_recording(self):
        """EXEC-10-005: Scheduled expiry evaluator records expired proposals idempotently."""
        # Create an expired proposal
        proposal = self.create_proposal(
            valid_from="2020-01-01",
            valid_until="2020-01-05"
        )
        self.assertTrue(is_expired(proposal.valid_until, nowdate()))

        # Simulate scheduled daily job in disposable lab
        mock_job = MagicMock()
        mock_job.frequency = "Daily Long"
        with patch.object(frappe, "job", mock_job):
            # First execution
            record_expired_proposals()
            expiry_count = frappe.db.count("Aintrix Proposal Expiry", {"proposal": proposal.name})
            self.assertEqual(expiry_count, 1)

            # Replay / idempotent execution
            record_expired_proposals()
            expiry_count_replay = frappe.db.count("Aintrix Proposal Expiry", {"proposal": proposal.name})
            self.assertEqual(expiry_count_replay, 1)

    def test_delegation_model_and_self_delegation_denial(self):
        """EXEC-10-006, SRS-CLAUSE-0215-A01: Delegation model with self-delegation prohibition."""
        # Self-delegation should fail
        with self.assertRaises(frappe.ValidationError):
            self.create_proposal(
                is_delegation=1,
                delegator=SYNTHETIC_PRINCIPAL_1,
                delegate=SYNTHETIC_PRINCIPAL_1,
                delegated_capability="Operational Approval"
            )

        # Valid delegation across distinct synthetic users
        delegation = self.create_proposal(
            is_delegation=1,
            delegator=SYNTHETIC_PRINCIPAL_1,
            delegate=SYNTHETIC_DELEGATE,
            delegated_capability="Operational Approval"
        )
        self.assertEqual(delegation.is_delegation, 1)
        self.assertEqual(delegation.delegator, SYNTHETIC_PRINCIPAL_1)
        self.assertEqual(delegation.delegate, SYNTHETIC_DELEGATE)
        self.assertEqual(delegation.delegated_capability, "Operational Approval")

    def test_access_review_queues_and_aging(self):
        """EXEC-10-003, EXEC-10-004, EXEC-10-008: Review dashboard queues, proposal age, and export."""
        p_pending = self.create_proposal(purpose="Pending queue test")
        p_reviewed = self.create_proposal(purpose="Reviewed queue test")
        p_reviewed.review_status = "Reviewed"
        p_reviewed.save()

        p_rejected = self.create_proposal(purpose="Rejected queue test")
        p_rejected.review_status = "Rejected"
        p_rejected.rejection_reason = "Rejected due to lack of policy compliance."
        p_rejected.save()

        p_withdrawn = self.create_proposal(purpose="Withdrawn queue test")
        p_withdrawn.withdrawn = 1
        p_withdrawn.save()

        review = get_review(TEST_COMPANY)
        counts = review["counts"]
        self.assertGreaterEqual(counts["Pending"], 1)
        self.assertGreaterEqual(counts["Reviewed"], 1)
        self.assertGreaterEqual(counts["Rejected"], 1)
        self.assertGreaterEqual(counts["Withdrawn"], 1)

        # Verify age_days calculation
        for row in review["rows"]:
            self.assertIsNotNone(row.age_days)
            self.assertGreaterEqual(row.age_days, 0)

    def test_dry_run_permission_preview_blocks_and_zero_mutation(self):
        """EXEC-10-012, EXEC-10-013, EXEC-10-014: Dry-run preview guarantees ZERO permission mutations."""
        proposal = self.create_proposal(
            access_category="Operational",
            purpose="Dry run verification"
        )

        initial_roles_count = frappe.db.count("Has Role")
        initial_perm_count = frappe.db.count("User Permission")

        preview = preview_access_change(proposal.name)

        self.assertEqual(preview["status"], "BLOCKED_PENDING_ADR0002")
        self.assertEqual(preview["disclaimer"], "PREVIEW ONLY — NO ACCESS GRANTED")
        self.assertEqual(preview["simulated_mutations"]["user_permissions_added"], 0)
        self.assertEqual(preview["simulated_mutations"]["roles_added"], 0)

        # Database must not have mutated
        self.assertEqual(frappe.db.count("Has Role"), initial_roles_count)
        self.assertEqual(frappe.db.count("User Permission"), initial_perm_count)

    def test_central_doa_matrix_creation_and_dimensions(self):
        """SRS-CLAUSE-0463 through 0477: Central DoA matrix across 3 authority dimensions."""
        dimensions = ["Operational Approval", "Financial Approval", "Legal Signing Authority"]
        for dim in dimensions:
            doa = frappe.get_doc({
                "doctype": "Aintrix Delegation Authority",
                "company": TEST_COMPANY,
                "role_title": f"Business Manager {dim}",
                "department": "Operations",
                "authority_dimension": dim,
                "transaction_category": "Operational Expense",
                "risk_level": "Medium",
                "can_request": 1,
                "can_review": 1,
                "can_recommend": 1,
                "can_approve": 1,
                "can_sign": 1 if dim == "Legal Signing Authority" else 0,
                "can_release_funds": 1 if dim == "Financial Approval" else 0,
                "min_amount": 100,
                "max_amount": 10000,
                "currency": "USD",
                "two_person_required": 1 if dim != "Operational Approval" else 0,
                "escalation_hours": 24,
                "delegation_permitted": 1,
                "is_active": 1
            })
            doa.insert()
            self.assertTrue(doa.name.startswith("DOA-"))

    def test_central_doa_segregation_of_duties_technical_admin(self):
        """SRS-CLAUSE-0058-A01, SRS-CLAUSE-0059-A01/A02: Technical admin cannot hold financial/legal authority."""
        # Technical administrator attempting financial authority fails
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({
                "doctype": "Aintrix Delegation Authority",
                "company": TEST_COMPANY,
                "role_title": "System Manager",
                "authority_dimension": "Financial Approval",
                "transaction_category": "Advance",
                "can_approve": 1
            }).insert()

        # Developer attempting legal signing authority fails
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({
                "doctype": "Aintrix Delegation Authority",
                "company": TEST_COMPANY,
                "role_title": "Lead Developer",
                "authority_dimension": "Legal Signing Authority",
                "transaction_category": "Service payment",
                "can_sign": 1
            }).insert()

    def test_central_doa_evaluation_and_thresholds(self):
        """SRS-CLAUSE-0210-A01, SRS-CLAUSE-0211-A01: Evaluate authority within and beyond threshold."""
        frappe.get_doc({
            "doctype": "Aintrix Delegation Authority",
            "company": TEST_COMPANY,
            "role_title": "Procurement Lead",
            "department": "Procurement",
            "authority_dimension": "Operational Approval",
            "transaction_category": "Operational Expense",
            "min_amount": 0,
            "max_amount": 5000,
            "currency": "USD",
            "can_approve": 1,
            "is_active": 1
        }).insert()

        # Within threshold: authorized
        eval_ok = evaluate_authority(
            company=TEST_COMPANY,
            role_title="Procurement Lead",
            authority_dimension="Operational Approval",
            transaction_category="Operational Expense",
            amount=4500
        )
        self.assertTrue(eval_ok["authorized"])

        # Beyond threshold: not authorized
        eval_exceeded = evaluate_authority(
            company=TEST_COMPANY,
            role_title="Procurement Lead",
            authority_dimension="Operational Approval",
            transaction_category="Operational Expense",
            amount=6000
        )
        self.assertFalse(eval_exceeded["authorized"])

    def test_boundary_isolation_venture_and_self_approval(self):
        """SRS-CLAUSE-0051 through 0056: Negative boundary tests for venture CEOs."""
        # Requester cannot self-approve proposal
        proposal = self.create_proposal(
            requester=SYNTHETIC_PRINCIPAL_1,
            principal=SYNTHETIC_PRINCIPAL_1
        )
        preview = preview_access_change(proposal.name)
        self.assertTrue(any("Self-approval conflict" in c for c in preview["conflicts_detected"]))

    def test_denied_access_and_security_controls(self):
        """SRS-CLAUSE-0051-A01, EXEC-10-010: Unauthorized users cannot access proposals or review."""
        proposal = self.create_proposal()
        frappe.set_user(RESTRICTED_USER)

        # Non-admin user has no read or write permissions
        self.assertFalse(frappe.has_permission("Aintrix Access Proposal", "read", user=RESTRICTED_USER))
        self.assertFalse(frappe.has_permission("Aintrix Access Proposal", "write", user=RESTRICTED_USER))
        self.assertFalse(frappe.has_permission("Aintrix Delegation Authority", "read", user=RESTRICTED_USER))
        self.assertFalse(frappe.has_permission("Aintrix Delegation Authority", "write", user=RESTRICTED_USER))

        # Direct save attempt throws PermissionError
        with self.assertRaises(frappe.PermissionError):
            proposal.purpose = "Unauthorized modification"
            proposal.save()

        # Calling get_review API throws PermissionError
        with self.assertRaises(frappe.PermissionError):
            get_review(TEST_COMPANY)

    def test_administrative_audit_logging(self):
        """SRS-CLAUSE-0060-A01: All administrative actions on proposals are versioned."""
        proposal = self.create_proposal()
        proposal.review_status = "Reviewed"
        proposal.save(ignore_version=False)

        versions = frappe.get_all(
            "Version",
            filters={"ref_doctype": "Aintrix Access Proposal", "docname": proposal.name}
        )
        self.assertGreaterEqual(len(versions), 1)
