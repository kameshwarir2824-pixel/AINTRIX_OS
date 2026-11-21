"""Bench-runtime compatibility and export-security regressions; no persisted writes."""
import unittest
from datetime import date
from decimal import Decimal
import frappe
from aintrix_os.aintrix_os.page.aintrix_kpi_portfolio.aintrix_kpi_portfolio import aggregate_children
from aintrix_os.report_exports import download_report


class ReportChecks(unittest.TestCase):
    def setUp(self):
        self.parent = frappe._dict(company="Synthetic", metric="Count", measurement_unit="units", target_direction="At Least")
        self.children = [frappe._dict(company="Synthetic", metric="Count", current=frappe._dict(company="Synthetic",
            name=str(index), actual=value, unit="units", period_start=date(2026, 1, 1),
            period_end=date(2026, 1, 31), direction_snapshot="At Least")) for index, value in enumerate([1.25, 2.5])]

    def test_explicit_compatible_sum(self):
        self.assertFalse(aggregate_children(self.parent, self.children, "Separate")["available"])
        result = aggregate_children(self.parent, self.children, "Synthetic Sum")
        self.assertEqual(result["actual"], Decimal("3.75"))
        self.assertEqual(result["sources"], ["0", "1"])

    def test_incompatible_and_missing(self):
        for key, value in [("unit", "hours"), ("period_end", date(2026, 2, 1)), ("direction_snapshot", "At Most")]:
            original = self.children[1].current[key]
            self.children[1].current[key] = value
            self.assertFalse(aggregate_children(self.parent, self.children, "Synthetic Sum")["available"])
            self.children[1].current[key] = original
        self.children[1].metric = "Other"
        self.assertFalse(aggregate_children(self.parent, self.children, "Synthetic Sum")["available"])
        self.children[1].current = None
        self.assertFalse(aggregate_children(self.parent, self.children, "Synthetic Sum")["available"])

    def test_formula_escape(self):
        download_report("Synthetic", ["Text"], [[" =1+1"], ["@command"], [-2]], "CSV")
        content = frappe.local.response.filecontent.decode("utf-8-sig")
        self.assertIn("' =1+1", content)
        self.assertIn("'@command", content)
        self.assertIn("-2", content)
        with self.assertRaises(frappe.ValidationError):
            download_report("Synthetic", [], [], "HTML")

    def test_cross_company_or_unknown_aggregation_denied(self):
        for company in ("Other synthetic", None):
            self.children[1].company = company
            self.assertFalse(aggregate_children(self.parent, self.children, "Synthetic Sum")["available"])
        self.children[1].company = "Synthetic"
        self.children[1].current.company = "Other synthetic"
        self.assertFalse(aggregate_children(self.parent, self.children, "Synthetic Sum")["available"])


frappe.init("aintrix-phase2-workflow.localhost", sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
try:
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ReportChecks))
finally:
    frappe.db.rollback()
    frappe.destroy()
if not result.wasSuccessful():
    raise SystemExit(1)
