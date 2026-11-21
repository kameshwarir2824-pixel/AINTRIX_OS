import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.aintrix_os.page.aintrix_kpi_portfolio.aintrix_kpi_portfolio import get_portfolio
from aintrix_os.aintrix_os.page.aintrix_kpi_portfolio.aintrix_kpi_portfolio import compare_periods, export_periods

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Aintrix Strategic Goal", "Aintrix Goal Measurement"]


class TestAintrixGoalMeasurement(IntegrationTestCase):
    def test_exact_period_comparison_missing_zero_corrections_and_exports(self):
        from aintrix_os.lab_reporting import environment_identity
        frappe.set_user("Administrator")
        environment_identity()
        goal = frappe.get_doc(doctype="Aintrix Strategic Goal", title="Synthetic exact periods",
            company="Workflow Test Venture", goal_owner="phase2-workflow-restricted@example.invalid",
            metric="Synthetic activities", start_date="2098-01-01", end_date="2098-01-31",
            target=10, actual=0, progress_method="Actual / Target", target_direction="At Least").insert()
        base=dict(doctype="Aintrix Goal Measurement", goal=goal.name, company=goal.company, unit="activities",
            evidence_reference="Synthetic exact comparison")
        prior=dict(period_start="2098-01-01",period_end="2098-01-07",measured_on="2098-01-07")
        current=dict(period_start="2098-01-08",period_end="2098-01-14",measured_on="2098-01-14")
        original=frappe.get_doc({**base,**prior,"actual":3}).insert()
        correction=frappe.get_doc({**base,**prior,"actual":0,"supersedes":original.name,"notes":"Synthetic corrected zero"}).insert()
        goal.target=20; goal.save()
        observation=frappe.get_doc({**base,**current,"actual":-2}).insert()
        args=dict(company=goal.company,from_date=current["period_start"],to_date=current["period_end"],
            previous_from=prior["period_start"],previous_to=prior["period_end"])
        def own(**changes):
            return next(row for row in compare_periods(**{**args,**changes})["comparisons"] if row["goal"]==goal.name)
        row=own()
        self.assertTrue(row["comparison_available"])
        self.assertEqual(row["actual_delta"],-2)
        self.assertEqual(row["previous"].name,correction.name)
        self.assertEqual(row["previous"].actual,0)
        self.assertEqual(row["previous"].target_snapshot,10)
        self.assertEqual(row["current"].target_snapshot,20)
        self.assertEqual(original.reload().actual,3)
        missing=own(from_date="2098-01-15",to_date="2098-01-21")
        self.assertFalse(missing["comparison_available"])
        self.assertIsNone(missing["actual_delta"])
        unequal=dict(period_start="2098-01-15",period_end="2098-01-22",measured_on="2098-01-22")
        frappe.get_doc({**base,**unequal,"actual":2}).insert()
        self.assertIn("different durations",own(from_date="2098-01-15",to_date="2098-01-22")["reason"])
        frappe.get_doc({**base,"period_start":"2098-01-23","period_end":"2098-01-29","measured_on":"2098-01-29","actual":2,"unit":"hours"}).insert()
        self.assertIn("Incompatible",own(from_date="2098-01-23",to_date="2098-01-29")["reason"])
        with self.assertRaises(frappe.ValidationError):
            compare_periods(**{**args,"previous_to":"2098-01-08"})
        for file_type in ("CSV","XLSX"):
            frappe.local.response=frappe._dict({"docs":[]})
            export_periods(**args,file_type=file_type)
            self.assertTrue(frappe.response.filecontent)
        self.assertNotIn(goal.name,{row["goal"] for row in compare_periods(**{**args,"company":"Workflow Setup Company"})["comparisons"]})
        for user in ("Guest","phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            for method in (compare_periods,export_periods):
                with self.assertRaises(frappe.PermissionError):method(**args)
        frappe.set_user("Administrator")

    def test_correction_preserves_original_and_snapshot(self):
        frappe.set_user("Administrator")
        from aintrix_os.lab_reporting import environment_identity
        environment_identity()
        goal = frappe.get_doc(
            doctype="Aintrix Strategic Goal",
            title="Synthetic measurement integration fixture",
            company="Workflow Test Venture",
            goal_owner="phase2-workflow-restricted@example.invalid",
            metric="Activities",
            start_date="2026-11-17",
            end_date="2026-12-01",
            target=10,
            actual=1,
            progress_method="Actual / Target",
            measurement_unit="activities",
            target_direction="At Most",
        ).insert()
        values = dict(
            doctype="Aintrix Goal Measurement",
            goal=goal.name,
            company=goal.company,
            period_start="2026-11-17",
            period_end="2026-11-23",
            measured_on="2026-11-23",
            actual=4,
            unit="activities",
            evidence_reference="Synthetic fixture",
        )
        original = frappe.get_doc(values).insert()
        goal.target = 20
        goal.save()
        correction = frappe.get_doc(
            {**values, "actual": 6, "supersedes": original.name, "notes": "Corrected fixture count"}
        ).insert()
        self.assertEqual(correction.progress_percent, 60)
        self.assertEqual(original.reload().actual, 4)
        rows = get_portfolio(goal.company, "2026-11-17", "2026-12-01")
        row = next(row for row in rows if row.name == goal.name)
        self.assertEqual(row.current.name, correction.name)
        self.assertEqual(row.current.target_snapshot, 10)
        self.assertEqual(row.outcome, "Met")
        goal.metric = "Different KPI"
        with self.assertRaises(frappe.ValidationError):
            goal.save()
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(values).insert()
        with self.assertRaises(frappe.ValidationError):
            original.delete()
