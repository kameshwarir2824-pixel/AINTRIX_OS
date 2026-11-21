import frappe
from frappe.tests import IntegrationTestCase

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Department", "Designation", "Employee", "User"]


class TestAintrixPerformanceReview(IntegrationTestCase):
    def test_performance_review_lifecycle_and_validation(self):
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        reviewer = "phase2-workflow-restricted@example.invalid"

        employees = frappe.get_all("Employee", filters={"company": company}, fields=["name", "employee_name", "department"], limit=1)
        if employees:
            emp = employees[0]
            emp_name = emp.name
            emp_dept = emp.department
        else:
            new_emp = frappe.get_doc(
                doctype="Employee",
                first_name="Synthetic",
                last_name="Reviewee",
                company=company,
                status="Active",
            ).insert()
            emp_name = new_emp.name
            emp_dept = None

        # Valid Draft review creation
        review = frappe.get_doc(
            doctype="Aintrix Performance Review",
            employee=emp_name,
            company=company,
            department=emp_dept,
            reviewer=reviewer,
            review_period_start="2026-01-01",
            review_period_end="2026-12-31",
            performance_rating="4 - Exceeds Expectations",
            status="Draft",
            goals_achieved="Delivered automated testing suite and improved response latency.",
            development_plan="Deepen distributed caching architecture knowledge.",
        ).insert()

        self.assertTrue(review.name.startswith("PERF-"))
        self.assertEqual(review.company, company)
        self.assertEqual(review.status, "Draft")
        self.assertTrue(bool(review.employee_name))

        # Finalizing without review_notes is rejected
        review.status = "Finalized"
        review.review_notes = ""
        with self.assertRaises(frappe.ValidationError):
            review.save()

        # Reload, supply review notes and finalize
        review.reload()
        review.status = "Finalized"
        review.review_notes = "Consistently exceeded engineering and operational delivery targets."
        review.save()
        self.assertEqual(review.status, "Finalized")

        # Modifying a finalized review is rejected
        review.review_notes = "Attempting modification on finalized review."
        with self.assertRaises(frappe.ValidationError):
            review.save()

        # Deletion is rejected
        with self.assertRaises(frappe.ValidationError):
            review.delete()

        # Date order validation
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Performance Review",
                employee=emp_name,
                company=company,
                reviewer=reviewer,
                review_period_start="2026-12-31",
                review_period_end="2026-01-01",
                status="Draft",
            ).insert()

        # Restricted user denial
        frappe.set_user(reviewer)
        self.assertFalse(frappe.has_permission(review.doctype, "read", doc=review, user=reviewer))
        self.assertFalse(frappe.has_permission(review.doctype, "write", doc=review, user=reviewer))
