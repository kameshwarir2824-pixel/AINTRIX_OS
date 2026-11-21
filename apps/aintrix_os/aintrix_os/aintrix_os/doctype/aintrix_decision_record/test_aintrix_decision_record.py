import frappe
from frappe.tests import IntegrationTestCase

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "User", "Task", "Aintrix Meeting Record"]


class TestAintrixDecisionRecord(IntegrationTestCase):
    def test_decision_record_lifecycle_and_validation(self):
        frappe.set_user("Administrator")
        maker = "phase2-workflow-restricted@example.invalid"
        company = "Workflow Test Venture"

        # Create meeting record as source context
        meeting = frappe.get_doc(
            doctype="Aintrix Meeting Record",
            company=company,
            organizer=maker,
            title="Strategic decision meeting",
            meeting_date="2026-11-20",
            agenda="Review alternative operational vendors",
            participants=maker,
            status="Recorded",
            minutes="Agreed on vendor consolidation after reviewing cost alternatives.",
        ).insert()

        # Valid decision creation with all SRS §18.1 fields
        decision = frappe.get_doc(
            doctype="Aintrix Decision Record",
            title="Vendor Consolidation Decision",
            company=company,
            description="Consolidate office supply procurement with synthetic primary vendor",
            reason_for_decision="Reduce administrative overhead and negotiate volume discounts",
            decision_maker=maker,
            financial_implications="Estimated 12% annual procurement savings",
            alternatives_considered="1. Maintain decentralized purchasing; 2. Dual-vendor split model; 3. Sole-source contract",
            date_approved="2026-11-20",
            implementation_owner=maker,
            review_date="2027-05-20",
            outcome="Approved",
            meeting_record=meeting.name,
        ).insert()

        self.assertTrue(decision.name.startswith("DEC-"))
        self.assertEqual(decision.decision_id, decision.name)
        self.assertEqual(decision.company, company)
        self.assertEqual(decision.outcome, "Approved")
        self.assertIn("Dual-vendor", decision.alternatives_considered)

        # Deletion rejection (on_trash)
        with self.assertRaises(frappe.ValidationError):
            decision.delete()

        # Review date before approval date rejected
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Decision Record",
                title="Invalid date decision",
                company=company,
                description="Test description",
                reason_for_decision="Test reason",
                decision_maker=maker,
                alternatives_considered="None",
                date_approved="2026-11-20",
                review_date="2026-11-10",
                implementation_owner=maker,
            ).insert()

        # Missing alternatives considered rejected
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Decision Record",
                title="Missing alternatives",
                company=company,
                description="Test description",
                reason_for_decision="Test reason",
                decision_maker=maker,
                alternatives_considered="",
                date_approved="2026-11-20",
                implementation_owner=maker,
            ).insert()

        # Role denial
        frappe.set_user(maker)
        self.assertFalse(frappe.has_permission(decision.doctype, "read", doc=decision, user=maker))
        self.assertFalse(frappe.has_permission(decision.doctype, "write", doc=decision, user=maker))
