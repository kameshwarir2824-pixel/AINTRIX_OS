"""Run isolated native organization integration assertions with rollback."""

import unittest

import frappe
from frappe.utils import random_string

from aintrix_os.aintrix_os.page.aintrix_organization.aintrix_organization import get_directory


class OrganizationChecks(unittest.TestCase):
    def test_native_reporting_scope_and_cycle(self):
        token = random_string(10)
        company = "Workflow Test Venture"
        department = frappe.get_doc(
            doctype="Department", department_name=f"Synthetic Bench {token}", company=company,
        ).insert()
        values = dict(
            doctype="Employee", company=company, department=department.name, gender="Male",
            date_of_birth="1990-01-01", date_of_joining="2026-01-01", status="Active",
        )
        manager = frappe.get_doc(first_name=f"Synthetic Manager {token}", **values).insert()
        employee = frappe.get_doc(first_name=f"Synthetic Staff {token}", reports_to=manager.name, **values).insert()
        rows = get_directory(company, department.name)["employees"]
        self.assertEqual({row.name for row in rows}, {manager.name, employee.name})
        manager.reports_to = employee.name
        with self.assertRaises(frappe.ValidationError):
            manager.save()
        frappe.set_user("phase2-workflow-restricted@example.invalid")
        with self.assertRaises(frappe.PermissionError):
            get_directory(company)


frappe.init("aintrix-phase2-workflow.localhost", sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
try:
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(OrganizationChecks))
finally:
    frappe.db.rollback()
    frappe.destroy()
if not result.wasSuccessful():
    raise SystemExit(1)
