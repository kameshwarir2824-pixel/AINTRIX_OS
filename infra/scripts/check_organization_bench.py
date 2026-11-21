"""Run isolated native organization integration assertions with rollback."""

import unittest

import frappe
from frappe.utils import random_string

from aintrix_os.aintrix_os.page.aintrix_organization.aintrix_organization import get_directory
from aintrix_os.person_capacity import summarize_windows


class OrganizationChecks(unittest.TestCase):
    def test_inclusive_unknown_days_and_maximum_date(self):
        row = frappe._dict(name="original", period_start="9999-12-31", period_end="9999-12-31",
            daily_capacity="7.5", daily_allocated="1.25")
        summary = summarize_windows([row], "9999-12-30", "9999-12-31")
        self.assertEqual(summary["capacity_hours"], 7.5)
        self.assertEqual(summary["allocated_hours"], 1.25)
        self.assertEqual((summary["known_days"], summary["unknown_days"]), (1, 1))
        gap = summarize_windows([frappe._dict(**{**row, "period_start": "2026-11-18", "period_end": "2026-11-18"}),
            frappe._dict(**{**row, "name": "second", "period_start": "2026-11-20", "period_end": "2026-11-20"})], "2026-11-18", "2026-11-20")
        self.assertEqual((gap["known_days"], gap["unknown_days"]), (2, 1))
        corrected = frappe._dict(**{**row, "name": "correction", "supersedes": "original", "daily_allocated": 0})
        self.assertEqual(summarize_windows([row, corrected], "9999-12-31", "9999-12-31")["allocated_hours"], 0)

    def test_native_reporting_scope_and_cycle(self):
        from aintrix_os.lab_reporting import environment_identity
        environment_identity()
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
        self.assertEqual(person["summary"]["known_days"], 4)
        self.assertEqual(person["summary"]["unknown_days"], 0)
        self.assertEqual(summary["company_capacity"]["capacity_hours"], 32)
        self.assertEqual(summary["company_capacity"]["allocated_hours"], 22.5)
        self.assertEqual(summary["company_capacity"]["unknown_person_days"], 4)
        self.assertFalse(summary["company_capacity"]["complete_coverage"])
        project_totals = {row["project"]: row for row in summary["project_capacity"]}
        self.assertEqual(project_totals[projects[0].name]["allocated_person_hours"], 10.5)
        self.assertEqual(project_totals[projects[1].name]["allocated_person_hours"], 12)
        clipped = get_directory(company, department.name, "2026-11-19", "2026-11-19")
        self.assertEqual(clipped["company_capacity"]["capacity_hours"], 8)
        self.assertEqual(clipped["company_capacity"]["allocated_hours"], 7.5)
        pooled = frappe.get_doc(doctype="Aintrix Capacity Allocation", company=company,
            project=projects[2].name, capacity_pool=f"Synthetic pooled {token}", period_start="2026-11-18",
            period_end="2026-11-21", capacity_hours=100, allocated_hours=80).insert()
        scope = get_directory(company, from_date="2026-11-19", to_date="2026-11-19")
        pool_summary = next(row for row in scope["project_capacity"] if row["project"] == projects[2].name)
        self.assertEqual(pool_summary["pooled_window_count"], 1)
        self.assertEqual(pool_summary["allocated_person_hours"], 0)
        self.assertIn(pooled.name, pool_summary["source_names"])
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
        self.assertEqual(current["company_capacity"]["allocated_hours"], 12)
        self.assertEqual(next(row for row in current["project_capacity"] if row["project"] == projects[0].name)["allocated_person_hours"], 0)
        with self.assertRaises(frappe.ValidationError):
            first.daily_allocated = 1
            first.save()
        manager.reports_to = employee.name
        with self.assertRaises(frappe.ValidationError):
            manager.save()
        frappe.set_user("phase2-workflow-restricted@example.invalid")
        with self.assertRaises(frappe.PermissionError):
            get_directory(company)
        from aintrix_os.aintrix_os.page.aintrix_organization.aintrix_organization import export_capacity
        for user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                export_capacity(company, "2026-11-18", "2026-11-21")
        frappe.set_user("Administrator")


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
