import frappe
from frappe.tests import IntegrationTestCase


IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Task", "User", "Aintrix Compliance Obligation"]


class TestAintrixMeetingRecord(IntegrationTestCase):
    def test_review_requires_notes_and_participant_has_no_permission(self):
        frappe.set_user("Administrator")
        participant = "phase2-workflow-restricted@example.invalid"
        obligation = frappe.get_doc(
            doctype="Aintrix Compliance Obligation", company="Workflow Test Venture",
            title="Synthetic compliance fixture", category="Synthetic", responsible_owner=participant,
            due_date="2026-12-01", status="Reviewed",
        )
        with self.assertRaises(frappe.ValidationError):
            obligation.insert()
        meeting = frappe.get_doc(
            doctype="Aintrix Meeting Record", company="Workflow Test Venture", organizer=participant,
            title="Synthetic meeting fixture", meeting_date="2026-11-17", agenda="Fixture review",
            participants=participant, status="Recorded", minutes="Synthetic minutes",
        ).insert()
        self.assertFalse(frappe.has_permission(meeting.doctype, "read", doc=meeting, user=participant))

    def test_meeting_decisions_and_alternatives_considered(self):
        frappe.set_user("Administrator")
        participant = "phase2-workflow-restricted@example.invalid"
        meeting = frappe.get_doc(
            doctype="Aintrix Meeting Record",
            company="Workflow Test Venture",
            organizer=participant,
            title="Operational Strategy Meeting",
            meeting_date="2026-11-20",
            agenda="Review capacity and operational architecture",
            participants=participant,
            status="Recorded",
            minutes="Reviewed operational alternatives.",
            decisions="Adopt dedicated decision register pattern.",
            decision_id="DEC-MTG-001",
            reason_for_decision="Standardize decision tracking across legal entities",
            decision_maker=participant,
            financial_implications="Zero incremental cost; improved accountability",
            alternatives_considered="1. Ad-hoc meeting notes; 2. Email threads; 3. Dedicated decision registry",
            date_approved="2026-11-20",
            implementation_owner=participant,
            review_date="2027-05-20",
            decision_outcome="Approved",
        ).insert()

        self.assertEqual(meeting.decision_id, "DEC-MTG-001")
        self.assertIn("Dedicated decision registry", meeting.alternatives_considered)
        self.assertEqual(meeting.decision_outcome, "Approved")
