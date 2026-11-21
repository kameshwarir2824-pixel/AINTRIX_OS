import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import random_string
from erpnext.crm.doctype.lead.lead import make_opportunity


IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Supplier", "Material Request", "User"]


class TestAintrixVendorReview(IntegrationTestCase):
    def test_prospective_native_lead_qualification_history(self):
        from aintrix_os.crm_audit import get_history
        from frappe.utils import today
        frappe.set_user("Administrator")
        self.assertTrue(frappe.get_meta("Lead").track_changes)
        lead = frappe.get_doc(doctype="Lead", first_name="Synthetic qualification audit", company="Workflow Test Venture",
            email_id=f"audit-{random_string(12)}@example.invalid").insert()
        initial = lead.status
        lead.status = "Interested"
        lead.save(ignore_version=False)
        data = get_history(lead.company, today(), today())
        self.assertFalse(data["historical_completeness_established"])
        self.assertTrue(any(row["lead"] == lead.name and row["previous"] == initial and row["current"] == "Interested" for row in data["rows"]))
        for actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(actor)
            with self.assertRaises(frappe.PermissionError):
                get_history(lead.company, today(), today())

    def test_recorded_review_history_is_scoped_and_preserves_changes(self):
        from aintrix_os.aintrix_os.page.aintrix_procurement.aintrix_procurement import compare_request
        frappe.set_user("Administrator")
        request = frappe.get_all("Material Request", filters={"company": "Workflow Test Venture",
            "docstatus": 0, "material_request_type": "Purchase"}, pluck="name", limit=1)[0]
        supplier = frappe.get_doc(doctype="Supplier", supplier_name=f"Synthetic history vendor {random_string(12)}",
            supplier_group="Services", supplier_type="Company").insert()
        review = frappe.get_doc(doctype="Aintrix Vendor Review", company="Workflow Test Venture", supplier=supplier.name,
            purchase_request=request, review_owner="phase2-workflow-restricted@example.invalid", notes="Initial synthetic evidence").insert()
        review.review_status = "Reviewed"
        review.notes = "Updated synthetic evidence"
        review.save(ignore_version=False)
        result = compare_request(review.company, request)
        row = next(row for row in result["vendor_reviews"] if row.name == review.name)
        changes = [change for event in row.audit_events for change in event["changes"]]
        self.assertIn(["review_status", "Pending", "Reviewed"], changes)
        self.assertIn(["notes", "Initial synthetic evidence", "Updated synthetic evidence"], changes)
        self.assertIn(supplier.name, result["missing_responses"])
        for actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(actor)
            with self.assertRaises(frappe.PermissionError):
                compare_request(review.company, request)

    def test_native_lead_scope_and_probability(self):
        frappe.set_user("Administrator")
        lead = frappe.get_doc(
            doctype="Lead", first_name="Synthetic Bench prospect", company="Workflow Test Venture",
            email_id=f"lead-{random_string(12)}@example.invalid",
        ).insert()
        opportunity = make_opportunity(lead.name)
        opportunity.company = "Workflow Test Venture"
        opportunity.probability = 50
        opportunity.opportunity_amount = 1000
        opportunity.insert()
        self.assertEqual(opportunity.party_name, lead.name)
        opportunity.probability = 101
        with self.assertRaises(frappe.ValidationError):
            opportunity.save()

    def test_duplicate_company_vendor_review_is_rejected(self):
        frappe.set_user("Administrator")
        supplier = frappe.get_doc(
            doctype="Supplier", supplier_name=f"Synthetic Bench vendor {random_string(12)}",
            supplier_group="Services", supplier_type="Company",
        ).insert()
        data = dict(
            doctype="Aintrix Vendor Review", company="Workflow Test Venture", supplier=supplier.name,
            review_owner="phase2-workflow-restricted@example.invalid", notes="Synthetic verification",
        )
        frappe.get_doc(data).insert()
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(data).insert()
