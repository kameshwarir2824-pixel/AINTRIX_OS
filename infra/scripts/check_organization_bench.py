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
        projects = [frappe.get_doc(
            doctype="Project", project_name=f"Synthetic person capacity {token}-{index}", company=company,
        ).insert() for index in range(3)]
        allocation = dict(
            doctype="Aintrix Capacity Allocation", company=company, employee=employee.name,
            period_start="2026-11-18", period_end="2026-11-20", daily_capacity=8, daily_allocated=3.5,
        )
        first = frappe.get_doc(project=projects[0].name, **allocation).insert()
        frappe.get_doc(project=projects[1].name, **{**allocation, "period_start": "2026-11-19",
            "period_end": "2026-11-21", "daily_allocated": 4}).insert()
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(project=projects[2].name, **{**allocation, "daily_allocated": 2}).insert()
        summary = get_directory(company, department.name, "2026-11-18", "2026-11-21")
        person = next(row for row in summary["person_capacity"] if row["employee"] == employee.name)
        self.assertEqual(person["summary"]["capacity_hours"], 32)
        self.assertEqual(person["summary"]["allocated_hours"], 22.5)
        self.assertEqual(person["summary"]["remaining_hours"], 9.5)
        self.assertEqual(summary["department_capacity"][department.name]["allocated_hours"], 22.5)
        unknown = next(row for row in summary["person_capacity"] if row["employee"] == manager.name)
        self.assertIsNone(unknown["summary"])
        transferred = frappe.get_doc(
            doctype="Department", department_name=f"Synthetic transfer {token}", company=company,
        ).insert()
        employee.department = transferred.name
        employee.save()
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(project=projects[2].name, **{**allocation, "daily_allocated": 1}).insert()
        historical = get_directory(company, from_date="2026-11-18", to_date="2026-11-21")
        self.assertEqual(historical["department_capacity"][department.name]["allocated_hours"], 22.5)
        self.assertNotIn(transferred.name, historical["department_capacity"])
        prior_department = get_directory(company, department.name, "2026-11-18", "2026-11-21")
        self.assertEqual(prior_department["department_capacity"][department.name]["allocated_hours"], 22.5)
        correction = frappe.copy_doc(first)
        correction.supersedes = first.name
        correction.daily_allocated = 2
        correction.correction_reason = "Synthetic corrected daily hours"
        correction.insert()
        self.assertEqual(first.reload().daily_allocated, 3.5)
        self.assertEqual(correction.department, department.name)
        self.assertTrue(correction.recorded_at)
        self.assertIn(first.name, correction.calculation_snapshot)
        corrected = get_directory(company, department.name, "2026-11-18", "2026-11-21")
        self.assertEqual(corrected["department_capacity"][department.name]["allocated_hours"], 18)
        self.assertNotIn(first.name, {row.name for row in corrected["project_allocations"]})
        self.assertIn(first.name, {row.name for row in corrected["allocation_history"]})
        with self.assertRaises(frappe.ValidationError):
            frappe.copy_doc(correction).insert()
        zero = frappe.copy_doc(correction)
        zero.supersedes = correction.name
        zero.daily_allocated = 0
        zero.correction_reason = "Synthetic cancelled allocation"
        zero.insert()
        current = get_directory(company, department.name, "2026-11-18", "2026-11-21")
        self.assertEqual(current["department_capacity"][department.name]["allocated_hours"], 12)
        self.assertEqual(current["department_capacity"][department.name]["capacity_hours"], 32)
        with self.assertRaises(frappe.ValidationError):
            first.daily_allocated = 1
            first.save()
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
