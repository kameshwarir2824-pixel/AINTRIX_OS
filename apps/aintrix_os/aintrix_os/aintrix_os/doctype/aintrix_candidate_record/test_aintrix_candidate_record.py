import frappe
from frappe.tests import IntegrationTestCase

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Department", "Designation", "Employee", "User"]


class TestAintrixCandidateRecord(IntegrationTestCase):
    def test_candidate_record_pipeline_and_validation(self):
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        restricted_user = "phase2-workflow-restricted@example.invalid"

        # Valid candidate creation
        candidate = frappe.get_doc(
            doctype="Aintrix Candidate Record",
            candidate_name="Alex Rivera",
            company=company,
            hiring_stage="Applied",
            offer_status="Not Extended",
            onboarding_status="Pending",
        ).insert()

        self.assertTrue(candidate.name.startswith("CAND-"))
        self.assertEqual(candidate.candidate_name, "Alex Rivera")
        self.assertEqual(candidate.company, company)
        self.assertEqual(candidate.hiring_stage, "Applied")

        # Moving to Interview without interview_records is rejected
        candidate.hiring_stage = "Interview"
        candidate.interview_records = ""
        with self.assertRaises(frappe.ValidationError):
            candidate.save()

        # Reload, supply interview records and advance
        candidate.reload()
        candidate.hiring_stage = "Interview"
        candidate.interview_records = "Completed technical architecture panel; strong performance."
        candidate.save()
        self.assertEqual(candidate.hiring_stage, "Interview")

        # Offer without compensation is rejected
        candidate.hiring_stage = "Offer Extended"
        candidate.offer_status = "Pending Response"
        candidate.compensation_offered = 0
        with self.assertRaises(frappe.ValidationError):
            candidate.save()

        # Reload, valid offer with compensation
        candidate.reload()
        candidate.hiring_stage = "Offer Extended"
        candidate.offer_status = "Pending Response"
        candidate.compensation_offered = 120000
        candidate.save()
        self.assertEqual(candidate.offer_status, "Pending Response")

        # Accept offer and complete onboarding
        candidate.offer_status = "Accepted"
        candidate.onboarding_status = "Completed"
        candidate.onboarding_notes = "Equipment issued, accounts provisioned, team welcome completed."
        candidate.save()
        self.assertEqual(candidate.hiring_stage, "Onboarding Completed")

        # Cannot delete
        with self.assertRaises(frappe.ValidationError):
            candidate.delete()

        # Restricted user denial
        frappe.set_user(restricted_user)
        self.assertFalse(frappe.has_permission(candidate.doctype, "read", doc=candidate, user=restricted_user))
        self.assertFalse(frappe.has_permission(candidate.doctype, "write", doc=candidate, user=restricted_user))
