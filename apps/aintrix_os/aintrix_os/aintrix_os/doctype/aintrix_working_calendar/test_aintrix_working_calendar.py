import frappe
from frappe.tests import IntegrationTestCase
from aintrix_os.lab_reporting import environment_identity
from aintrix_os.calendar_capacity import get_availability

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Employee", "Department"]


class TestAintrixWorkingCalendar(IntegrationTestCase):
    def test_recorded_unknown_zero_and_immutable_versions(self):
        frappe.set_user("Administrator")
        environment_identity()
        values = dict(doctype="Aintrix Working Calendar", calendar_identifier="LAB-BENCH-CALENDAR",
            company="Workflow Test Venture", effective_from="2099-01-01", effective_to="2099-01-04",
            days=[{"day": "2099-01-01", "capacity_hours": 32},
                  {"day": "2099-01-02", "capacity_hours": 0, "is_exception": 1, "note": "Synthetic closure"}])
        original = frappe.get_doc(values).insert()
        data = get_availability(original.company, original.name, "2099-01-01", "2099-01-04")
        self.assertEqual(data["known_days"], 2)
        self.assertEqual(data["unknown_days"], 2)
        self.assertEqual(data["days"][1]["capacity_hours"], 0)
        self.assertIsNone(data["days"][2]["capacity_hours"])
        self.assertIsNone(data["days"][2]["conflict"])
        original.notes = "Forbidden mutation"
        with self.assertRaises(frappe.ValidationError):
            original.save()
        child = frappe.get_doc("Aintrix Calendar Day", original.days[0].name)
        child.capacity_hours = 99
        with self.assertRaises(frappe.PermissionError):
            child.save()
        replacement = frappe.get_doc({**values, "supersedes": original.name}).insert()
        self.assertEqual(replacement.version_number, 2)
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({**values, "supersedes": original.name}).insert()
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({**values, "days": [values["days"][0], values["days"][0]]}).insert()
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({**values, "days": [{"day": "2099-01-01"}]}).insert()
        frappe.set_user("Guest")
        with self.assertRaises(frappe.PermissionError):
            get_availability(original.company, original.name, "2099-01-01", "2099-01-04")
