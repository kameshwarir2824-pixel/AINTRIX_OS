import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import random_string


IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Project", "Employee", "Department"]


class TestAintrixCapacityAllocation(IntegrationTestCase):
    def test_inclusive_overlap_and_utilization(self):
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        project = frappe.get_doc(
            doctype="Project", project_name=f"Synthetic capacity Bench {random_string(10)}", company=company,
        ).insert()
        values = dict(
            doctype="Aintrix Capacity Allocation", company=company, project=project.name,
            capacity_pool="Synthetic pool", period_start="2026-11-17", period_end="2026-11-30",
            capacity_hours=40, allocated_hours=10,
        )
        self.assertEqual(frappe.get_doc(values).insert().utilization_percent, 25)
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({**values, "period_start": "2026-11-30", "period_end": "2026-12-02"}).insert()
