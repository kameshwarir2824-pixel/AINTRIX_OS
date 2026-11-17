import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import random_string
from erpnext.crm.doctype.lead.lead import make_opportunity


IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Supplier", "Material Request", "User"]


class TestAintrixVendorReview(IntegrationTestCase):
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
