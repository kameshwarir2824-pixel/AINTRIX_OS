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
