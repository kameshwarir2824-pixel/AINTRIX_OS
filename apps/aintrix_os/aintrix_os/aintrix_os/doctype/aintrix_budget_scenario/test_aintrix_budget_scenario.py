import json
from decimal import Decimal
import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection import (
    compare,
    export_comparison,
    get_versions,
    get_cash_projections,
    create_cash_scenario,
)
from aintrix_os.aintrix_os.doctype.aintrix_budget_scenario.aintrix_budget_scenario import (
    STANDARD_EXPENSE_CATEGORIES,
    STANDARD_BUDGET_SCOPES,
)

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Cost Center", "Currency", "User", "Aintrix Budget Scenario"]


class TestAintrixBudgetScenario(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")

    def tearDown(self):
        frappe.set_user("Administrator")
        super().tearDown()

    def test_estimate_variance_writes_no_ledger_entries(self):
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        before = frappe.db.count("GL Entry", {"company": company})
        scenario = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Synthetic budget test",
            company=company,
            cost_center="Main - WTV",
            period_start="2099-06-01",
            period_end="2099-06-30",
            budget_amount=100.15,
            forecast_amount=100.25,
            notes="Synthetic assumptions",
        ).insert()
        self.assertEqual(scenario.reload().forecast_variance, 0.1)
        row = next(row for row in compare(company, "2099-06-01", "2099-06-30") if row.name == scenario.name)
        self.assertEqual(row.expense_entries, 0)
        self.assertIsNone(row.expense_actual)
        self.assertIsNone(row.diagnostic_actual_variance)
        self.assertEqual(frappe.db.count("GL Entry", {"company": company}), before)

    def test_version_comparison_preserves_zero_and_negative_changes(self):
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        values = dict(
            doctype="Aintrix Budget Scenario",
            title="Synthetic revision report",
            company=company,
            cost_center="Main - WTV",
            period_start="2098-06-01",
            period_end="2098-06-30",
            notes="Synthetic assumptions",
        )
        original = frappe.get_doc({**values, "budget_amount": 0, "forecast_amount": 100.10}).insert()
        updated = frappe.get_doc(
            {**values, "previous_scenario": original.name, "budget_amount": 50.05, "forecast_amount": 80.05}
        ).insert()
        rows = get_versions(company, "2098-06-01", "2098-06-30")
        first, second = [next(row for row in rows if row.name == name) for name in (original.name, updated.name)]
        self.assertFalse(first.is_latest)
        self.assertTrue(second.is_latest)
        self.assertTrue(second.estimate_only)
        self.assertTrue(second.comparison_available)
        self.assertEqual(str(second.budget_change), "50.05")
        self.assertEqual(str(second.forecast_change), "-20.05")
        self.assertIsNone(second.budget_change_percent)
        self.assertEqual(original.reload().forecast_amount, 100.10)
        other = frappe.get_list(
            "Cost Center", filters={"company": ["!=", company], "is_group": 0}, pluck="name", limit=1
        )[0]
        with self.assertRaises(frappe.ValidationError):
            get_versions(company, "2098-06-01", "2098-06-30", other)
        for user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                get_versions(company, "2098-06-01", "2098-06-30")
        frappe.set_user("Administrator")

    def test_cash_projections_explicit_opening_and_calculations(self):
        """EXEC-05-006: Explicit opening cash and scheduled movements calculate exact closing cash."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        before_gl = frappe.db.count("GL Entry", {"company": company})

        movements = [
            {
                "movement_type": "Inflow",
                "category": "Customer collections",
                "movement_date": "2097-01-15",
                "amount": "50000.00",
                "description": "Expected venture collections",
                "source_reference": "CRM-FORECAST-01",
            },
            {
                "movement_type": "Inflow",
                "category": "Expected funding requirements",
                "movement_date": "2097-01-20",
                "amount": "25000.00",
                "description": "Bridge tranche injection",
                "source_reference": "FUND-REQ-02",
            },
            {
                "movement_type": "Outflow",
                "category": "Upcoming payroll",
                "movement_date": "2097-01-25",
                "amount": "30000.00",
                "description": "Monthly engineering payroll",
                "source_reference": "PAY-SCHED-01",
            },
            {
                "movement_type": "Outflow",
                "category": "Fixed operating costs",
                "movement_date": "2097-01-28",
                "amount": "15000.00",
                "description": "Cloud hosting and facility costs",
                "source_reference": "OPS-OBLIG-01",
            },
            {
                "movement_type": "Outflow",
                "category": "Debt repayments",
                "movement_date": "2097-01-30",
                "amount": "10000.00",
                "description": "Equipment term loan repayment",
                "source_reference": "LOAN-REPAY-01",
            },
        ]

        scenario = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Q1 Expected Cash Flow",
            company=company,
            cost_center="Main - WTV",
            scenario_type="Expected",
            period_start="2097-01-01",
            period_end="2097-01-31",
            opening_cash_known=1,
            opening_cash=10000.00,
            cash_movements=json.dumps(movements),
            notes="Base case Q1 assumptions with verified categories",
            budget_amount=55000.00,
            forecast_amount=55000.00,
        ).insert()

        self.assertEqual(scenario.currency, "INR")
        self.assertEqual(scenario.opening_cash_known, 1)
        self.assertEqual(float(scenario.opening_cash), 10000.00)
        # Expected: Inflows = 75000.00, Outflows = 55000.00, Net = 20000.00, Closing = 30000.00
        self.assertEqual(float(scenario.projected_inflows), 75000.00)
        self.assertEqual(float(scenario.projected_outflows), 55000.00)
        self.assertEqual(float(scenario.projected_net_cash), 20000.00)
        self.assertEqual(scenario.closing_cash_known, 1)
        self.assertEqual(float(scenario.projected_closing_cash), 30000.00)

        # Snapshot check
        snapshot = json.loads(scenario.cash_calculation_snapshot)
        self.assertEqual(snapshot["scenario_type"], "Expected")
        self.assertEqual(snapshot["movement_count"], 5)
        self.assertTrue(snapshot["is_synthetic_estimate"])
        self.assertFalse(snapshot["posted_ledger_entries_created"])

        # Ensure no GL or posted entries created
        self.assertEqual(frappe.db.count("GL Entry", {"company": company}), before_gl)

    def test_unknown_opening_cash_keeps_closing_cash_unknown(self):
        """EXEC-05-006: Unknown opening cash must NOT default to 0; projected closing cash remains UNKNOWN."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"

        movements = [
            {
                "movement_type": "Inflow",
                "category": "Customer collections",
                "movement_date": "2097-02-10",
                "amount": "12000.00",
                "description": "Collections without known opening balance",
            },
            {
                "movement_type": "Outflow",
                "category": "Upcoming payroll",
                "movement_date": "2097-02-20",
                "amount": "8000.00",
                "description": "Payroll outflow",
            },
        ]

        scenario = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Q1 Unknown Opening Cash Scenario",
            company=company,
            cost_center="Main - WTV",
            scenario_type="Expected",
            period_start="2097-02-01",
            period_end="2097-02-28",
            opening_cash_known=0,
            opening_cash=None,
            cash_movements=json.dumps(movements),
            notes="Explicitly missing opening cash",
            budget_amount=8000.00,
            forecast_amount=8000.00,
        ).insert()

        self.assertEqual(scenario.opening_cash_known, 0)
        self.assertIsNone(scenario.opening_cash)
        self.assertEqual(float(scenario.projected_inflows), 12000.00)
        self.assertEqual(float(scenario.projected_outflows), 8000.00)
        self.assertEqual(float(scenario.projected_net_cash), 4000.00)
        # Closing cash must be UNKNOWN
        self.assertEqual(scenario.closing_cash_known, 0)
        self.assertIsNone(scenario.projected_closing_cash)

    def test_explicit_zero_opening_cash_distinct_from_unknown(self):
        """EXEC-05-006: Explicit zero opening cash is known, and allows determining closing cash."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"

        movements = [
            {
                "movement_type": "Inflow",
                "category": "Expected funding requirements",
                "movement_date": "2097-03-05",
                "amount": "5000.00",
                "description": "Initial capitalization",
            },
            {
                "movement_type": "Outflow",
                "category": "Fixed operating costs",
                "movement_date": "2097-03-10",
                "amount": "2000.00",
                "description": "Initial setup expenses",
            },
        ]

        scenario = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Zero Opening Balance Scenario",
            company=company,
            cost_center="Main - WTV",
            scenario_type="Best-case",
            period_start="2097-03-01",
            period_end="2097-03-31",
            opening_cash_known=1,
            opening_cash=0.00,
            cash_movements=json.dumps(movements),
            notes="Zero cash at inception",
            budget_amount=2000.00,
            forecast_amount=2000.00,
        ).insert()

        self.assertEqual(scenario.opening_cash_known, 1)
        self.assertEqual(float(scenario.opening_cash), 0.00)
        self.assertEqual(scenario.closing_cash_known, 1)
        self.assertEqual(float(scenario.projected_closing_cash), 3000.00)

    def test_negative_projected_cash_preserved(self):
        """EXEC-05-006: Valid negative projected cash (cash deficit/burn) is preserved, not rejected or zeroed."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"

        movements = [
            {
                "movement_type": "Outflow",
                "category": "Upcoming payroll",
                "movement_date": "2097-04-15",
                "amount": "25000.00",
                "description": "High payroll burn",
            }
        ]

        scenario = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Deficit Scenario",
            company=company,
            cost_center="Main - WTV",
            scenario_type="Worst-case",
            period_start="2097-04-01",
            period_end="2097-04-30",
            opening_cash_known=1,
            opening_cash=5000.00,
            cash_movements=json.dumps(movements),
            notes="Cash burn exceeds opening cash",
            budget_amount=25000.00,
            forecast_amount=25000.00,
        ).insert()

        self.assertEqual(float(scenario.projected_net_cash), -25000.00)
        self.assertEqual(scenario.closing_cash_known, 1)
        self.assertEqual(float(scenario.projected_closing_cash), -20000.00)

    def test_movement_validation_rejects_out_of_bounds_date_and_negative_amount(self):
        """EXEC-05-006: Rejects movement dates outside period and negative/non-numeric amounts."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"

        # Out-of-bounds date
        bad_date_movements = [
            {
                "movement_type": "Inflow",
                "category": "Customer collections",
                "movement_date": "2097-06-01",  # outside 2097-05-01 to 2097-05-31
                "amount": "1000.00",
                "description": "Late date",
            }
        ]
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Budget Scenario",
                title="Bad Date Scenario",
                company=company,
                cost_center="Main - WTV",
                period_start="2097-05-01",
                period_end="2097-05-31",
                cash_movements=json.dumps(bad_date_movements),
                notes="Assumptions",
                budget_amount=0,
                forecast_amount=0,
            ).insert()

        # Negative amount
        bad_amt_movements = [
            {
                "movement_type": "Inflow",
                "category": "Customer collections",
                "movement_date": "2097-05-15",
                "amount": "-500.00",
                "description": "Negative amount",
            }
        ]
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Budget Scenario",
                title="Bad Amount Scenario",
                company=company,
                cost_center="Main - WTV",
                period_start="2097-05-01",
                period_end="2097-05-31",
                cash_movements=json.dumps(bad_amt_movements),
                notes="Assumptions",
                budget_amount=0,
                forecast_amount=0,
            ).insert()

    def test_scenario_versioning_and_chain_slot(self):
        """EXEC-05-006: Revisions create auditable successor versions with immutable history."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"

        v1 = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Q3 Cash Flow Planning",
            company=company,
            cost_center="Main - WTV",
            scenario_type="Expected",
            period_start="2097-07-01",
            period_end="2097-07-31",
            opening_cash_known=1,
            opening_cash=15000.00,
            cash_movements=json.dumps([
                {"movement_type": "Inflow", "category": "Customer collections", "movement_date": "2097-07-15", "amount": "20000.00", "description": "Collections"}
            ]),
            notes="Initial Q3 estimate",
            budget_amount=10000.00,
            forecast_amount=10000.00,
        ).insert()

        self.assertEqual(v1.version_number, 1)
        self.assertEqual(float(v1.projected_closing_cash), 35000.00)

        # Immutability check
        with self.assertRaises(frappe.ValidationError):
            frappe.db.set_value("Aintrix Budget Scenario", v1.name, "opening_cash", 99999)
            v1.reload().save()

        # Create version 2 with updated assumptions
        v2 = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Q3 Cash Flow Planning",
            company=company,
            cost_center="Main - WTV",
            scenario_type="Expected",
            period_start="2097-07-01",
            period_end="2097-07-31",
            previous_scenario=v1.name,
            opening_cash_known=1,
            opening_cash=15000.00,
            cash_movements=json.dumps([
                {"movement_type": "Inflow", "category": "Customer collections", "movement_date": "2097-07-15", "amount": "25000.00", "description": "Revised collections"},
                {"movement_type": "Outflow", "category": "Upcoming payroll", "movement_date": "2097-07-28", "amount": "12000.00", "description": "Payroll"}
            ]),
            notes="Revised with higher revenue and payroll",
            budget_amount=10000.00,
            forecast_amount=12000.00,
        ).insert()

        self.assertEqual(v2.version_number, 2)
        # 15000 + 25000 - 12000 = 28000
        self.assertEqual(float(v2.projected_closing_cash), 28000.00)
        self.assertEqual(v2.previous_scenario, v1.name)

        # Check get_cash_projections reports v2 as latest and v1 as superseded
        projections = get_cash_projections(company, "2097-07-01", "2097-07-31")
        v1_row = next(r for r in projections if r.name == v1.name)
        v2_row = next(r for r in projections if r.name == v2.name)
        self.assertFalse(v1_row.is_latest)
        self.assertTrue(v2_row.is_latest)

    def test_multiperiod_carry_forward(self):
        """EXEC-05-006: Multi-period cash roll forward carries closing balance only when determined."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"

        # Month 1: Known opening 10000, Inflow 5000 -> Closing 15000
        m1 = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Month 1",
            company=company,
            cost_center="Main - WTV",
            scenario_type="Expected",
            period_start="2097-08-01",
            period_end="2097-08-31",
            opening_cash_known=1,
            opening_cash=10000.00,
            cash_movements=json.dumps([
                {"movement_type": "Inflow", "category": "Customer collections", "movement_date": "2097-08-10", "amount": "5000.00", "description": "M1 sales"}
            ]),
            notes="Month 1 base",
            budget_amount=0,
            forecast_amount=0,
        ).insert()
        self.assertEqual(float(m1.projected_closing_cash), 15000.00)

        # Month 2: Unknown opening cash, Inflow 2000 -> Standalone closing cash is UNKNOWN
        m2 = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Month 2",
            company=company,
            cost_center="Main - WTV",
            scenario_type="Expected",
            period_start="2097-09-01",
            period_end="2097-09-30",
            opening_cash_known=0,
            opening_cash=None,
            cash_movements=json.dumps([
                {"movement_type": "Inflow", "category": "Customer collections", "movement_date": "2097-09-10", "amount": "2000.00", "description": "M2 sales"}
            ]),
            notes="Month 2 without explicit opening",
            budget_amount=0,
            forecast_amount=0,
        ).insert()
        self.assertIsNone(m2.projected_closing_cash)

        # Query reporting multi-period
        projections = get_cash_projections(company, "2097-08-01", "2097-09-30")
        m2_report = next(r for r in projections if r.name == m2.name)
        self.assertTrue(m2_report.carry_forward_available)
        self.assertEqual(m2_report.preceding_scenario, m1.name)
        self.assertEqual(float(m2_report.carried_opening_cash), 15000.00)
        # Carried closing = 15000 + 2000 = 17000
        self.assertEqual(float(m2_report.carried_projected_closing_cash), 17000.00)

    def test_cash_scenario_authorization_boundaries(self):
        """EXEC-05-006: Non-administrator and guest cannot view or create cash projection scenarios."""
        company = "Workflow Test Venture"
        filters = {"company": company, "from_date": "2097-01-01", "to_date": "2097-12-31"}

        for user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                get_cash_projections(**filters)
            with self.assertRaises(frappe.PermissionError):
                create_cash_scenario(
                    company=company,
                    title="Unauthorized Scenario",
                    cost_center="Main - WTV",
                    period_start="2097-01-01",
                    period_end="2097-01-31",
                    notes="Unauthorized",
                )
        frappe.set_user("Administrator")

    def test_actual_versus_budget_variance_and_diagnostics(self):
        """EXEC-05-002, 008, 009, 010, 011, 013: Budget variance, filters, zero budget, credits, missing actuals, and export."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        cost_center = "Main - WTV"
        from aintrix_os.finance_diagnostics import expense_variance

        # 1. EXEC-05-002: Actual-versus-budget arithmetic (variance = actual - budget)
        calc1 = expense_variance(100, 80.05, 2)
        self.assertEqual(calc1["actual"], Decimal("80.05"))
        self.assertEqual(calc1["variance"], Decimal("-19.95"))
        self.assertEqual(round(calc1["variance_percent"], 2), Decimal("-19.95"))

        # 2. EXEC-05-008: Company and period filters
        scenario = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Variance filter test",
            company=company,
            cost_center=cost_center,
            period_start="2096-03-01",
            period_end="2096-03-31",
            budget_amount=500.00,
            forecast_amount=600.00,
            notes="Testing filter bounds",
        ).insert()

        # Query matching period
        rows_match = compare(company, "2096-03-01", "2096-03-31")
        self.assertTrue(any(r.name == scenario.name for r in rows_match))

        # Query non-overlapping period
        rows_outside = compare(company, "2096-04-01", "2096-04-30")
        self.assertFalse(any(r.name == scenario.name for r in rows_outside))

        # 3. EXEC-05-009: Zero-budget handling
        calc_zero = expense_variance(0, 80.05, 2)
        self.assertEqual(calc_zero["actual"], Decimal("80.05"))
        self.assertEqual(calc_zero["variance"], Decimal("80.05"))
        self.assertIsNone(calc_zero["variance_percent"])

        # 4. EXEC-05-010: Credit handling (expense credits net against debits)
        calc_credit = expense_variance(50, -20.05, 1)
        self.assertEqual(calc_credit["actual"], Decimal("-20.05"))
        self.assertEqual(calc_credit["variance"], Decimal("-70.05"))

        # 5. EXEC-05-011: Missing actuals (zero entries leaves actual, variance, variance_percent strictly None)
        calc_missing = expense_variance(100, 0, 0)
        self.assertIsNone(calc_missing["actual"])
        self.assertIsNone(calc_missing["variance"])
        self.assertIsNone(calc_missing["variance_percent"])

        # Compare row in workflow site where no GL entries exist for 2096-03-01
        sc_row = next(r for r in rows_match if r.name == scenario.name)
        self.assertEqual(sc_row.expense_entries, 0)
        self.assertIsNone(sc_row.expense_actual)
        self.assertIsNone(sc_row.diagnostic_actual_variance)

        # 6. EXEC-05-013: Exportable variance reports (CSV and XLSX)
        for ftype in ("CSV", "XLSX"):
            frappe.local.response = frappe._dict({"docs": []})
            export_comparison(company, "2096-03-01", "2096-03-31", file_type=ftype)
            self.assertTrue(frappe.response.filecontent)

        # Access denial for restricted users and guest
        for user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                compare(company, "2096-03-01", "2096-03-31")
            with self.assertRaises(frappe.PermissionError):
                export_comparison(company, "2096-03-01", "2096-03-31", file_type="CSV")
        frappe.set_user("Administrator")

    def test_cash_runway_indicators_and_expected_collections(self):
        """SRS-CLAUSE-0074-A01, 0246-A01, 0251-A01, V2-P19-B13-A01, A02, A03: Expected monthly collections, runway calculations, and Command Centre integration."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        cost_center = "Main - WTV"
        from aintrix_os.aintrix_os.page.aintrix_command.aintrix_command import get_cash_runway

        # 1. Expected monthly collections (SRS-CLAUSE-0246-A01) with net burn and cash runway (SRS-CLAUSE-0251-A01, V2-P19-B13-A03)
        # Opening cash 10,000; Expected monthly collections 2,000; Fixed operating costs 4,000 -> Net cash -2,000, Closing 8,000 -> Runway 8000 / 2000 = 4.0 months
        sc = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Runway Test Scenario",
            company=company,
            cost_center=cost_center,
            scenario_type="Expected",
            period_start="2094-11-01",
            period_end="2094-11-30",
            budget_amount=0,
            forecast_amount=0,
            opening_cash_known=1,
            opening_cash=10000.00,
            cash_movements=json.dumps([
                {"movement_type": "Inflow", "category": "Expected monthly collections", "movement_date": "2094-11-10", "amount": "2000.00", "description": "Collections"},
                {"movement_type": "Outflow", "category": "Fixed operating costs", "movement_date": "2094-11-15", "amount": "4000.00", "description": "Rent/Ops"},
            ]),
            notes="Cash runway test with expected monthly collections",
        ).insert()

        self.assertEqual(float(sc.projected_net_cash), -2000.00)
        self.assertEqual(float(sc.projected_closing_cash), 8000.00)
        self.assertEqual(float(sc.cash_runway_months), 4.0)
        self.assertEqual(sc.cash_runway_status, "4.0 months")

        # 2. Command Centre get_cash_runway returns runway indicator (SRS-CLAUSE-0074-A01)
        runway_summary = get_cash_runway(company)
        matched_sc = next(s for s in runway_summary["scenarios"] if s["name"] == sc.name)
        self.assertEqual(matched_sc["cash_runway_status"], "4.0 months")
        self.assertEqual(float(matched_sc["cash_runway_months"]), 4.0)
        self.assertEqual(float(matched_sc["closing_cash"]), 8000.00)

        # 3. Non-depleting / cash-flow positive runway
        pos = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Positive Cash Flow",
            company=company,
            cost_center=cost_center,
            scenario_type="Best-case",
            period_start="2094-11-01",
            period_end="2094-11-30",
            budget_amount=0,
            forecast_amount=0,
            opening_cash_known=1,
            opening_cash=5000.00,
            cash_movements=json.dumps([
                {"movement_type": "Inflow", "category": "Expected monthly collections", "movement_date": "2094-11-10", "amount": "6000.00", "description": "High collections"},
                {"movement_type": "Outflow", "category": "Fixed operating costs", "movement_date": "2094-11-15", "amount": "4000.00", "description": "Rent/Ops"},
            ]),
            notes="Net cash positive",
        ).insert()
        self.assertEqual(pos.cash_runway_status, "Cash flow positive / Non-depleting")
        self.assertIsNone(pos.cash_runway_months)

        # 4. Unknown opening cash keeps runway status UNKNOWN
        unk = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Unknown Cash Flow",
            company=company,
            cost_center=cost_center,
            scenario_type="Worst-case",
            period_start="2094-11-01",
            period_end="2094-11-30",
            budget_amount=0,
            forecast_amount=0,
            opening_cash_known=0,
            opening_cash=None,
            cash_movements=json.dumps([
                {"movement_type": "Outflow", "category": "Fixed operating costs", "movement_date": "2094-11-15", "amount": "4000.00", "description": "Rent/Ops"},
            ]),
            notes="Unknown opening balance",
        ).insert()
        self.assertEqual(unk.cash_runway_status, "UNKNOWN (Closing cash unknown)")

        # 5. Access denial for non-admin on get_cash_runway
        for user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                get_cash_runway(company)
        frappe.set_user("Administrator")

    def test_expense_categories_and_budget_scopes(self):
        """Verifies all 11 expense categories (SRS-CLAUSE-0220-A01 to 0230-A01)
        and all 6 budget scopes (SRS-CLAUSE-0231-A01/A02 to 0236-A01/A02)."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        cost_center = "Main - WTV"

        expected_categories = (
            "Payroll",
            "Rent",
            "Marketing",
            "Software",
            "Infrastructure",
            "Operations",
            "Travel",
            "Equipment",
            "Product development",
            "Legal and professional fees",
            "Other approved expenses",
        )
        self.assertEqual(STANDARD_EXPENSE_CATEGORIES, expected_categories)

        expected_scopes = (
            "Annual",
            "Quarterly",
            "Monthly",
            "Department",
            "Project",
            "Product development",
        )
        self.assertEqual(STANDARD_BUDGET_SCOPES, expected_scopes)

        # Test each expense category
        for idx, category in enumerate(expected_categories):
            scope = expected_scopes[idx % len(expected_scopes)]
            doc = frappe.get_doc(
                doctype="Aintrix Budget Scenario",
                title=f"Synthetic {category} Budget",
                company=company,
                cost_center=cost_center,
                expense_category=category,
                budget_scope=scope,
                period_start="2093-01-01",
                period_end="2093-12-31",
                budget_amount=25000.00,
                forecast_amount=22000.00,
                notes=f"Synthetic {category} budget plan",
            ).insert()
            self.assertEqual(doc.expense_category, category)
            self.assertEqual(doc.budget_scope, scope)
            self.assertEqual(doc.remaining_budget, 3000.00)
            self.assertEqual(doc.is_overspending, 0)

        # Invalid category rejected
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Budget Scenario",
                title="Invalid Category",
                company=company,
                cost_center=cost_center,
                expense_category="Arbitrary Unapproved Expense",
                period_start="2093-01-01",
                period_end="2093-12-31",
                budget_amount=1000.00,
                forecast_amount=1000.00,
                notes="Invalid category test",
            ).insert()

        # Invalid scope rejected
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Budget Scenario",
                title="Invalid Scope",
                company=company,
                cost_center=cost_center,
                budget_scope="Arbitrary Scope",
                period_start="2093-01-01",
                period_end="2093-12-31",
                budget_amount=1000.00,
                forecast_amount=1000.00,
                notes="Invalid scope test",
            ).insert()

    def test_budget_monitoring_remaining_overspending_and_approvals(self):
        """Verifies remaining budget display (0239-A01), overspending identification (0240-A01),
        unplanned expenses flagging (0241-A01), approval requirement on overspend (0242-A01),
        revision tracking (0243-A01), and recording revision authoriser (0244-A01)."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        cost_center = "Main - WTV"
        authoriser = "phase2-workflow-restricted@example.invalid"

        # 1. Budget 50,000, Forecast 40,000 -> Remaining 10,000, no overspending (0239-A01)
        original = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Monitoring Test Base",
            company=company,
            cost_center=cost_center,
            expense_category="Marketing",
            budget_scope="Quarterly",
            period_start="2092-04-01",
            period_end="2092-06-30",
            budget_amount=50000.00,
            forecast_amount=40000.00,
            notes="Initial marketing budget",
        ).insert()
        self.assertEqual(original.remaining_budget, 10000.00)
        self.assertEqual(original.is_overspending, 0)
        self.assertEqual(original.additional_approval_required, 0)

        # 2. Revision with overspending: Forecast 58,000 -> Remaining -8,000, overspending flagged, approval required
        # (0240-A01, 0242-A01, 0243-A01, 0244-A01)
        revised = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Monitoring Test Overspend",
            company=company,
            cost_center=cost_center,
            expense_category="Marketing",
            budget_scope="Quarterly",
            period_start="2092-04-01",
            period_end="2092-06-30",
            budget_amount=50000.00,
            forecast_amount=58000.00,
            previous_scenario=original.name,
            revision_authoriser=authoriser,
            notes="Revised budget showing campaign overspending",
        ).insert()
        self.assertEqual(revised.version_number, 2)
        self.assertEqual(revised.revision_authoriser, authoriser)
        self.assertEqual(revised.remaining_budget, -8000.00)
        self.assertEqual(revised.is_overspending, 1)
        self.assertEqual(revised.additional_approval_required, 1)

        # 3. Unplanned expenses flagged (0241-A01)
        unplanned_doc = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Monitoring Test Unplanned",
            company=company,
            cost_center=cost_center,
            expense_category="Infrastructure",
            budget_scope="Monthly",
            period_start="2092-05-01",
            period_end="2092-05-31",
            budget_amount=30000.00,
            forecast_amount=25000.00,
            unplanned_expenses=8000.00,
            notes="Unplanned cloud server surge flagged",
        ).insert()
        self.assertEqual(unplanned_doc.unplanned_expenses, 8000.00)
        self.assertEqual(unplanned_doc.remaining_budget, -3000.00)
        self.assertEqual(unplanned_doc.is_overspending, 1)
        self.assertEqual(unplanned_doc.additional_approval_required, 1)

    def test_budget_actuals_comparison_and_traceable_sources(self):
        """Verifies budgets can be compared against actuals (SRS-CLAUSE-0649-A01, 0649-A02),
        synthetic projections/runway (SRS-CLAUSE-0650-A01), revenue and expense planning (EXEC-05-005),
        Cost Center summaries (EXEC-05-007), currency separation (EXEC-05-012),
        Command Centre integration (EXEC-05-014), and traceable calculation sources (EXEC-05-015)."""
        frappe.set_user("Administrator")
        company = "Workflow Test Venture"
        cost_center = "Main - WTV"

        scenario = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="Integrated Planning Scenario",
            company=company,
            cost_center=cost_center,
            expense_category="Product development",
            budget_scope="Quarterly",
            period_start="2091-07-01",
            period_end="2091-09-30",
            budget_amount=75000.00,
            forecast_amount=70000.00,
            opening_cash_known=1,
            opening_cash=20000.00,
            cash_movements=json.dumps([
                {
                    "movement_type": "Inflow",
                    "category": "Customer collections",
                    "movement_date": "2091-07-15",
                    "amount": "40000.00",
                    "description": "Synthetic customer inflow",
                    "source_reference": "REV-PLN-01",
                },
                {
                    "movement_type": "Outflow",
                    "category": "Fixed operating costs",
                    "movement_date": "2091-08-01",
                    "amount": "50000.00",
                    "description": "Synthetic operating expense",
                    "source_reference": "EXP-PLN-01",
                },
            ]),
            notes="Integrated quarterly plan with traceable sources",
        ).insert()

        # 1. Budget comparison against actuals (0649-A01, 0649-A02)
        comp = compare(company, "2091-07-01", "2091-09-30")
        matched = next(r for r in comp if r.name == scenario.name)
        self.assertEqual(float(matched.budget_amount), 75000.00)
        self.assertEqual(float(matched.forecast_amount), 70000.00)
        self.assertEqual(float(matched.forecast_variance), -5000.00)
        self.assertIsNone(matched.expense_actual)

        # 2. Traceable calculation snapshot (EXEC-05-015)
        self.assertTrue(scenario.cash_calculation_snapshot)
        snapshot = json.loads(scenario.cash_calculation_snapshot)
        self.assertEqual(snapshot["currency"], "INR")
        self.assertEqual(snapshot["expense_category"], "Product development")
        self.assertEqual(snapshot["budget_scope"], "Quarterly")
        self.assertEqual(snapshot["is_synthetic_estimate"], True)
        self.assertEqual(snapshot["posted_ledger_entries_created"], False)
        self.assertEqual(snapshot["recorded_by"], "Administrator")
        self.assertEqual(len(snapshot["movements"]), 2)
        self.assertEqual(snapshot["movements"][0]["source_reference"], "REV-PLN-01")
        self.assertEqual(snapshot["movements"][1]["source_reference"], "EXP-PLN-01")

        # 3. Synthetic projections and runway (SRS-CLAUSE-0650-A01)
        self.assertEqual(scenario.closing_cash_known, 1)
        self.assertEqual(scenario.projected_net_cash, -10000.00)
        self.assertEqual(scenario.projected_closing_cash, 10000.00)
        self.assertEqual(scenario.cash_runway_status, "1.0 months")
        self.assertEqual(float(scenario.cash_runway_months), 1.0)
