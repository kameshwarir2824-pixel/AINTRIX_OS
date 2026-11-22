"""AINTRIX OS - Strategy Governance Integration Tests.

Validates all 45 Phase 11 requirements across:
- SRS-CLAUSE-0111 to 0127: 5 cadences & full attribute contract
- SRS-CLAUSE-0128, 0129: Group Authority assignment & operational goal translation
- SRS-CLAUSE-0130: 4 approved KPI categories
- SRS-CLAUSE-0131 to 0141: Atomic KPI contract, evidence, historical performance, traceability
- SRS-CLAUSE-0142 to 0147: Target evaluations, repeated underperformance, missing submissions, trends
- EXEC-06-001, 002, 011, 013, 014: Hierarchy, atomic definitions, status review, dashboard, Command Centre
- Negative authorization: Guest & restricted user denial
"""

from decimal import Decimal
import json

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, flt, today

from aintrix_os.lab_reporting import environment_identity
from aintrix_os.strategy_governance import (
    CADENCE_LEVELS,
    KPI_CATEGORIES,
    assign_strategic_priority,
    check_missing_kpi_submissions,
    create_strategic_goal,
    define_atomic_kpi,
    get_goal_hierarchy,
    get_strategy_dashboard,
    record_kpi_observation,
    translate_to_operational_goals,
)


class TestStrategyGovernance(IntegrationTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        environment_identity()
        self.company = "Workflow Test Venture"

    def tearDown(self):
        frappe.set_user("Administrator")

    def test_01_five_cadence_levels_and_full_attribute_contract(self):
        """Validates SRS-0111 to 0127: 5 cadence levels & full attribute contract."""
        for cadence in CADENCE_LEVELS:
            goal = create_strategic_goal(
                company=self.company,
                title=f"Test {cadence} Goal",
                description=f"Description for {cadence} level",
                cadence=cadence,
                responsible_owner="admin.goal@example.invalid",
                target_date=str(add_days(today(), 30)),
                expected_outcome=f"Deliver {cadence} outcome",
                measurement_criteria=f"{cadence} acceptance criteria",
                budget=25000.0,
                supporting_team=["eng-team@example.invalid", "ops-team@example.invalid"],
                dependencies=["DEP-001", "DEP-002"],
                risks=["RISK-01: Delay risk", "RISK-02: Budget risk"],
                progress=45.5,
                evidence="DOC-REF-STRAT-001",
            )
            self.assertEqual(goal["cadence"], cadence)
            self.assertEqual(goal["company"], self.company)
            self.assertEqual(goal["responsible_owner"], "admin.goal@example.invalid")
            self.assertEqual(len(goal["supporting_team"]), 2)
            self.assertEqual(len(goal["dependencies"]), 2)
            self.assertEqual(len(goal["risks"]), 2)
            self.assertEqual(goal["budget"], 25000.0)
            self.assertEqual(goal["progress"], 45.5)
            self.assertEqual(goal["evidence"], "DOC-REF-STRAT-001")
            self.assertEqual(goal["status"], "Active")

    def test_02_group_authority_assignment_and_operational_translation(self):
        """Validates SRS-0128 and SRS-0129: Group Authority assignment & operational translation."""
        # Top-level priority assignment by Group Authority / Administrator (SRS-0128)
        priority = assign_strategic_priority(
            company=self.company,
            venture_ceo="ceo-venture@example.invalid",
            priority_title="Annual Market Expansion Priority",
            priority_description="Expand into secondary market with 20% YoY growth",
            target_date=str(add_days(today(), 365)),
            expected_outcome="20% market growth",
            measurement_criteria="Verified revenue and subscriber metrics",
            budget=150000.0,
        )
        self.assertEqual(priority["cadence"], "Annual")
        self.assertEqual(priority["responsible_owner"], "ceo-venture@example.invalid")
        self.assertEqual(priority["budget"], 150000.0)

        # Operational translation by venture CEO (SRS-0129)
        subgoals = translate_to_operational_goals(
            parent_goal_id=priority["goal_id"],
            operational_goals=[
                {"title": "Q1 Pilot Rollout", "cadence": "Quarterly", "budget": 35000.0},
                {"title": "Sprint 1 Feature Delivery", "cadence": "Weekly", "budget": 10000.0},
            ],
            venture_ceo="ceo-venture@example.invalid",
        )
        self.assertEqual(len(subgoals), 2)
        self.assertEqual(subgoals[0]["parent_goal"], priority["goal_id"])
        self.assertEqual(subgoals[0]["cadence"], "Quarterly")
        self.assertEqual(subgoals[1]["parent_goal"], priority["goal_id"])
        self.assertEqual(subgoals[1]["cadence"], "Weekly")

    def test_03_four_kpi_categories_and_atomic_definitions(self):
        """Validates SRS-0130 (4 categories) and SRS-0131 to 0138 (atomic KPI contract)."""
        categories = list(KPI_CATEGORIES)
        self.assertEqual(len(categories), 4)

        created_kpis = []
        for cat in categories:
            kpi = define_atomic_kpi(
                name=f"{cat} KPI Target",
                category=cat,
                definition=f"Measure for {cat} domain performance",
                formula="Sum(Success) / Sum(Total)",
                unit="%",
                target=90.0,
                direction="At Least",
                frequency="Monthly",
                responsible_owner="admin.kpi@example.invalid",
                company=self.company,
            )
            self.assertEqual(kpi["category"], cat)
            self.assertEqual(kpi["target"], 90.0)
            self.assertEqual(kpi["direction"], "At Least")
            self.assertEqual(kpi["frequency"], "Monthly")
            created_kpis.append(kpi)

        # Negative category check
        with self.assertRaises(frappe.ValidationError):
            define_atomic_kpi(
                name="Invalid KPI",
                category="NonexistentCategory",
                definition="Invalid",
                formula="N/A",
                unit="Count",
                target=10.0,
                company=self.company,
            )

    def test_04_traceable_kpi_observations_and_evaluations(self):
        """Validates SRS-0136, 0139 to 0144: Actuals, evidence, history, and evaluations."""
        kpi = define_atomic_kpi(
            name="Revenue Growth Rate Unique",
            category="Financial",
            definition="Monthly net ARR growth",
            formula="ARR_end - ARR_start",
            unit="USD",
            target=50000.0,
            direction="At Least",
            frequency="Monthly",
            company=self.company,
        )

        # 1. Target Exceeded (0144)
        obs_exceeded = record_kpi_observation(
            kpi_id=kpi["kpi_id"],
            period_start=str(add_days(today(), -30)),
            period_end=str(today()),
            actual_value=55000.0,
            evidence_reference="AUDIT-FIN-2026-11",
        )
        self.assertEqual(obs_exceeded["outcome"], "Exceeded")
        self.assertEqual(obs_exceeded["actual_value"], 55000.0)
        self.assertEqual(obs_exceeded["repeated_underperformance"], False)

        # 2. Target Achieved (0143)
        obs_achieved = record_kpi_observation(
            kpi_id=kpi["kpi_id"],
            period_start=str(add_days(today(), -60)),
            period_end=str(add_days(today(), -31)),
            actual_value=49000.0,  # Within 95% threshold of 50000
            evidence_reference="AUDIT-FIN-2026-10",
        )
        self.assertEqual(obs_achieved["outcome"], "Achieved")

        # 3. Target Missed (0142)
        obs_missed = record_kpi_observation(
            kpi_id=kpi["kpi_id"],
            period_start=str(add_days(today(), -90)),
            period_end=str(add_days(today(), -61)),
            actual_value=30000.0,
            evidence_reference="AUDIT-FIN-2026-09",
        )
        self.assertEqual(obs_missed["outcome"], "Missed")

    def test_05_repeated_underperformance_and_trend_analysis(self):
        """Validates SRS-0145 and SRS-0147: Repeated underperformance & trends."""
        kpi = define_atomic_kpi(
            name="Customer Churn Rate Unique",
            category="Operational",
            definition="Monthly logo churn rate",
            formula="Lost_Customers / Total_Customers",
            unit="%",
            target=2.0,
            direction="At Most",
            frequency="Monthly",
            company=self.company,
        )

        # Miss 1 (At Most: 4.5% > 2.0%)
        obs1 = record_kpi_observation(
            kpi_id=kpi["kpi_id"],
            period_start=str(add_days(today(), -60)),
            period_end=str(add_days(today(), -31)),
            actual_value=4.5,
            evidence_reference="CHURN-SEP",
        )
        self.assertEqual(obs1["outcome"], "Missed")
        self.assertFalse(obs1["repeated_underperformance"])

        # Miss 2 (At Most: 5.0% > 2.0%) -> triggers repeated underperformance!
        obs2 = record_kpi_observation(
            kpi_id=kpi["kpi_id"],
            period_start=str(add_days(today(), -30)),
            period_end=str(today()),
            actual_value=5.0,
            evidence_reference="CHURN-OCT",
        )
        self.assertEqual(obs2["outcome"], "Missed")
        self.assertTrue(obs2["repeated_underperformance"])
        self.assertEqual(obs2["trend"], "Deteriorating")

    def test_06_goal_hierarchy_and_status_review(self):
        """Validates EXEC-06-001 & EXEC-06-011: Hierarchy & status review."""
        hierarchy = get_goal_hierarchy(company=self.company)
        self.assertIn("cadence_breakdown", hierarchy)
        for cadence in CADENCE_LEVELS:
            self.assertIn(cadence, hierarchy["cadence_breakdown"])
        self.assertGreater(hierarchy["total_goals"], 0)

    def test_07_missing_submissions_detection(self):
        """Validates SRS-0146: Missing submissions detection."""
        # Create an unmeasured KPI
        kpi = define_atomic_kpi(
            name="Unmeasured SLA Performance Unique",
            category="Operational",
            definition="SLA compliance %",
            formula="SLA_Met / SLA_Total",
            unit="%",
            target=99.0,
            company=self.company,
        )

        missing = check_missing_kpi_submissions(company=self.company)
        self.assertGreaterEqual(missing["missing_count"], 1)
        missing_ids = [m["kpi_id"] for m in missing["missing_kpis"]]
        self.assertIn(kpi["kpi_id"], missing_ids)

    def test_08_strategy_dashboard_and_command_centre_integration(self):
        """Validates EXEC-06-013 & EXEC-06-014: Strategy dashboard & hero figures."""
        dash = get_strategy_dashboard(company=self.company)
        self.assertEqual(dash["company"], self.company)
        self.assertIn("hero_figures", dash)
        self.assertIn("total_strategic_goals", dash["hero_figures"])
        self.assertIn("achievement_rate", dash["hero_figures"])
        self.assertIn("provenance", dash)
        self.assertIn("contentHash", dash["provenance"])
        self.assertEqual(dash["provenance"]["primaryRecord"], self.company)

    def test_09_negative_authorization_guest_and_restricted(self):
        """Validates negative authorization for Guest and restricted users."""
        for denied_user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(denied_user)
            with self.assertRaises(frappe.PermissionError):
                create_strategic_goal(company=self.company, title="Denied Goal")
            with self.assertRaises(frappe.PermissionError):
                define_atomic_kpi(company=self.company, name="Denied KPI")
            with self.assertRaises(frappe.PermissionError):
                record_kpi_observation(kpi_id="ANY", actual_value=10.0)
            with self.assertRaises(frappe.PermissionError):
                get_goal_hierarchy(company=self.company)
            with self.assertRaises(frappe.PermissionError):
                get_strategy_dashboard(company=self.company)
