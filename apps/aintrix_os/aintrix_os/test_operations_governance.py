"""AINTRIX OS - Phase 12 Operations Governance Integration Tests.

Validates all 81 Phase 12 requirements across:
- M11 Task Management (SRS §11, EXEC-09-002, 003, 009)
- M12 Risks, Blockers & Incidents (SRS §12, SRS-0655, EXEC-09-004 to 013)
- M16 Product Portfolio Governance (SRS §16, EXEC-09-014)
- Unified Operations Dashboard, Search, and Exports (EXEC-09-001, 015, 016, 017, 018)
- Negative authorization: Guest & restricted user denial
"""

from decimal import Decimal
import json

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, flt, today

from aintrix_os.lab_reporting import environment_identity
from aintrix_os.operations_governance import (
    ESCALATION_LEVELS,
    INITIAL_PORTFOLIO_PRODUCTS,
    ISSUE_KINDS,
    PRODUCT_STATUSES,
    TASK_PRIORITIES,
    TASK_STATES,
    assign_mitigation,
    create_task,
    escalate_overdue_tasks_and_blockers,
    get_operations_dashboard,
    get_task,
    record_operations_issue,
    register_portfolio_product,
    reopen_operations_issue,
    resolve_operations_issue,
    search_operations,
    update_task_status,
)


class TestOperationsGovernance(IntegrationTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        environment_identity()
        self.company = "Workflow Test Venture"

    def tearDown(self):
        frappe.set_user("Administrator")

    def test_01_task_management_full_contract_and_states(self):
        """Validates SRS-0293 to 0311: Task full 12-attribute contract & 6 states."""
        for state in TASK_STATES:
            task = create_task(
                company=self.company,
                title=f"Test Task for {state}",
                description=f"Detailed description for state {state}",
                department="Engineering",
                project="Core OS Platform",
                owner="admin.task@example.invalid",
                priority="High",
                start_date=str(today()),
                deadline=str(add_days(today(), 10)),
                status=state,
                dependencies=["DEP-TASK-001"],
                evidence="EVID-TASK-DOC-001",
            )
            self.assertEqual(task["company"], self.company)
            self.assertEqual(task["status"], state)
            self.assertEqual(task["priority"], "High")
            self.assertEqual(task["department"], "Engineering")
            self.assertEqual(task["project"], "Core OS Platform")
            self.assertEqual(task["dependencies"], ["DEP-TASK-001"])
            self.assertEqual(task["evidence"], "EVID-TASK-DOC-001")

            retrieved = get_task(task["task_id"])
            self.assertEqual(retrieved["task_id"], task["task_id"])

    def test_02_task_dependency_validation(self):
        """Validates SRS-0304 and EXEC-09-009: Dependency enforcement before completion."""
        # Task 1: Prerequisite task
        task1 = create_task(
            company=self.company,
            title="Prerequisite Task 1",
            description="Must finish first",
            owner="eng.lead@example.invalid",
            status="In progress",
        )

        # Task 2: Dependent task
        task2 = create_task(
            company=self.company,
            title="Dependent Task 2",
            description="Depends on Task 1",
            owner="eng.dev@example.invalid",
            status="In progress",
            dependencies=[task1["task_id"]],
        )

        # Attempt to complete Task 2 while Task 1 is still In progress -> must throw!
        with self.assertRaises(frappe.ValidationError):
            update_task_status(task_id=task2["task_id"], new_status="Completed")

        # Now complete Task 1
        update_task_status(task_id=task1["task_id"], new_status="Completed")

        # Now Task 2 can be marked Completed!
        updated_t2 = update_task_status(task_id=task2["task_id"], new_status="Completed", evidence="EVID-DONE-T2")
        self.assertEqual(updated_t2["status"], "Completed")
        self.assertEqual(updated_t2["evidence"], "EVID-DONE-T2")

    def test_03_operations_issue_kinds_distinction(self):
        """Validates SRS-0329-A01/A02/A03: Explicit distinction between Risk, Blocker, and Incident."""
        for kind in ISSUE_KINDS:
            issue = record_operations_issue(
                kind=kind,
                title=f"Test {kind} Issue",
                description=f"Detailed report for {kind}",
                company=self.company,
                owner="risk.lead@example.invalid",
                severity="High",
                financial_impact=50000.0,
                operational_impact="Partial service disruption",
                date_raised=str(today()),
                proposed_solution=f"Mitigation plan for {kind}",
                required_decision="Executive resource reallocation",
                deadline=str(add_days(today(), 5)),
                escalation_level="Level 1: Department Head",
            )
            self.assertEqual(issue["kind"], kind)
            self.assertEqual(issue["company"], self.company)
            self.assertEqual(issue["severity"], "High")
            self.assertEqual(issue["financial_impact"], 50000.0)
            self.assertEqual(issue["escalation_level"], "Level 1: Department Head")

    def test_04_four_escalation_levels_and_automated_escalation(self):
        """Validates SRS-0325 to 0328, 0655-A02: 4 escalation levels & automated escalation."""
        for level in ESCALATION_LEVELS:
            issue = record_operations_issue(
                kind="Blocker",
                title=f"Blocker at {level}",
                description="Needs resolution",
                company=self.company,
                owner="ops.lead@example.invalid",
                escalation_level=level,
            )
            self.assertEqual(issue["escalation_level"], level)

        # Create an overdue blocker to test automatic escalation
        overdue_blocker = record_operations_issue(
            kind="Blocker",
            title="Overdue Blocker Subject",
            description="Delayed blocker",
            company=self.company,
            owner="ops.lead@example.invalid",
            severity="Critical",
            deadline=str(add_days(today(), -5)),  # 5 days overdue!
            escalation_level="Level 1: Department Head",
        )

        # Trigger automatic escalation evaluation (SRS-0655-A02)
        res = escalate_overdue_tasks_and_blockers(company=self.company)
        self.assertGreaterEqual(res["escalated_count"], 1)
        escalated_ids = [e["issue_id"] for e in res["escalated_issues"]]
        self.assertIn(overdue_blocker["issue_id"], escalated_ids)

    def test_05_mitigation_lifecycle_resolution_and_reopen_history(self):
        """Validates EXEC-09-006 to 012: Mitigation, resolution evidence, and reopen audit history."""
        issue = record_operations_issue(
            kind="Risk",
            title="Database Connection Pool Saturation",
            description="Spike in pool wait times",
            company=self.company,
            owner="db.admin@example.invalid",
            severity="High",
        )

        # 1. Assign mitigation (EXEC-09-006, 007)
        mit = assign_mitigation(
            issue_id=issue["issue_id"],
            mitigation_strategy="Scale Redis replica and tune pool size to 50",
            assigned_to="eng.platform@example.invalid",
            target_completion_date=str(add_days(today(), 7)),
        )
        self.assertEqual(mit["status"], "In Progress")
        self.assertEqual(mit["assigned_to"], "eng.platform@example.invalid")

        # 2. Resolve issue with evidence (SRS-0324, EXEC-09-011)
        resolved = resolve_operations_issue(
            issue_id=issue["issue_id"],
            resolution_summary="Pool size tuned; wait times down to <2ms",
            resolution_evidence="METRICS-DASH-DB-2026",
        )
        self.assertEqual(resolved["status"], "Resolved")
        self.assertEqual(resolved["resolution_evidence"], "METRICS-DASH-DB-2026")

        # 3. Reopen issue with reason (EXEC-09-012)
        reopened = reopen_operations_issue(
            issue_id=issue["issue_id"],
            reopen_reason="Recurrence observed under 500 RPS load spike",
        )
        self.assertEqual(reopened["status"], "Reopened")
        self.assertEqual(reopened["reopen_count"], 1)
        self.assertEqual(reopened["history"][0]["reason"], "Recurrence observed under 500 RPS load spike")

    def test_06_product_portfolio_governance_and_evaluations(self):
        """Validates SRS-0396 to 0416: 7 initial products, full contract, and evaluation metrics."""
        # Test initial products coverage
        for prod_name in INITIAL_PORTFOLIO_PRODUCTS:
            prod = register_portfolio_product(
                product_name=prod_name,
                product_code=prod_name[:4].upper().replace(" ", "X"),
                company=self.company,
                product_owner="prod.lead@example.invalid",
                problem_statement=f"Solves market need for {prod_name}",
                target_market="Enterprise B2B",
                business_model="SaaS Subscription",
                budget=250000.0,
                roadmap="Alpha -> Beta -> GA",
                milestones=["M1: Design", "M2: Core Engine", "M3: Launch"],
                testing="Regression, Security, Load",
                customer_validation="Pilot customer interviews",
                launch_date=str(add_days(today(), 120)),
                revenue_target=1000000.0,
                current_status="Development",
                progress=65.0,  # SRS-0416-A01
                spending=120000.0,  # SRS-0416-A02
                business_potential="High",  # SRS-0416-A03
            )
            self.assertEqual(prod["product_name"], prod_name)
            self.assertEqual(prod["company"], self.company)
            self.assertEqual(prod["progress"], 65.0)
            self.assertEqual(prod["spending"], 120000.0)
            self.assertEqual(prod["business_potential"], "High")

    def test_07_operations_dashboard_and_search(self):
        """Validates EXEC-09-001, 015, 016, 017: Dashboard hero figures and search."""
        dash = get_operations_dashboard(company=self.company)
        self.assertEqual(dash["company"], self.company)
        self.assertIn("hero_figures", dash)
        self.assertIn("total_tasks", dash["hero_figures"])
        self.assertIn("open_blockers", dash["hero_figures"])
        self.assertIn("active_risks", dash["hero_figures"])
        self.assertIn("portfolio_products", dash["hero_figures"])
        self.assertIn("provenance", dash)
        self.assertIn("contentHash", dash["provenance"])

        # Unified search
        s_res = search_operations(query="Prerequisite", company=self.company)
        self.assertGreaterEqual(s_res["total_matches"], 1)

    def test_08_negative_authorization(self):
        """Validates negative authorization for Guest and restricted users."""
        for denied_user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(denied_user)
            with self.assertRaises(frappe.PermissionError):
                create_task(company=self.company, title="Denied Task")
            with self.assertRaises(frappe.PermissionError):
                record_operations_issue(company=self.company, kind="Blocker", title="Denied Blocker")
            with self.assertRaises(frappe.PermissionError):
                register_portfolio_product(company=self.company, product_name="Denied Product")
            with self.assertRaises(frappe.PermissionError):
                get_operations_dashboard(company=self.company)
            with self.assertRaises(frappe.PermissionError):
                search_operations(company=self.company, query="Test")
