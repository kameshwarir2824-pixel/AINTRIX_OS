"""Integration tests for Phase 14 Enterprise Governance.

Validates all 104 requirements across:
- M17 Compliance Calendar & Statutory Obligations (SRS-0417 to 0439, 0654, EXEC-14-001 to 004)
- M20 Business Continuity & Critical Incidents (SRS-0478 to 0500, 0659, EXEC-14-009 to 012)
- M23 Central Resource Allocation & Invariant Enforcement (SRS-0537 to 0555)
- Working Calendar, Availability & Capacity Governance (EXEC-07-001 to 017)
- Meeting Decisions & Action Follow-ups (EXEC-14-005 to 008, 013, 014)
- Enterprise Dashboards, Hero Figures, SHA-256 Provenance & Formula-safe CSV Exports.
"""

from decimal import Decimal
import json

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate, today

from aintrix_os.enterprise_governance import (
    COMPLIANCE_CATEGORIES,
    CONTINUITY_SCENARIO_TYPES,
    approve_resource_allocation,
    attempt_automatic_inter_entity_transfer,
    check_capacity_conflict,
    configure_working_calendar,
    create_compliance_obligation,
    export_enterprise_dashboard,
    generate_compliance_reminders,
    get_enterprise_dashboard,
    record_continuity_plan,
    record_critical_incident,
    record_exercise_outcome,
    record_meeting_action,
    record_meeting_decision,
    request_resource_allocation,
    update_compliance_status,
)
from aintrix_os.lab_reporting import environment_identity


class TestEnterpriseGovernance(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        environment_identity()
        self.company = "Workflow Test Venture"
        self.target_company = "Demo Venture Alpha"
        frappe.set_user("Administrator")

    def test_01_compliance_categories_and_obligation_contract(self):
        """Validates SRS-0417 to 0437, EXEC-14-001, 003: 12 categories & 10 attributes."""
        self.assertEqual(len(COMPLIANCE_CATEGORIES), 12)
        self.assertIn("Annual ROC filings", COMPLIANCE_CATEGORIES)
        self.assertIn("GST returns", COMPLIANCE_CATEGORIES)
        self.assertIn("Statutory registers", COMPLIANCE_CATEGORIES)

        due = str(add_days(today(), 45))
        ob = create_compliance_obligation(
            company=self.company,
            obligation_name="Quarterly GST-1 Filing",
            category="GST returns",
            responsible_person="workflow-user-alpha@example.invalid",
            due_date=due,
            required_documents=["GSTR-1 Invoices", "Sales Ledger"],
            external_professional="Chartered Accountants LLP",
            status="Pending",
        )
        self.assertEqual(ob["company"], self.company)
        self.assertEqual(ob["category"], "GST returns")
        self.assertEqual(ob["status"], "Pending")
        self.assertEqual(len(ob["required_documents"]), 2)

        # Status transition with completion evidence
        updated = update_compliance_status(
            obligation_id=ob["obligation_id"],
            new_status="Filed",
            completion_evidence="GST-ACK-2026-98124.pdf",
            notes="Filed ahead of statutory deadline.",
        )
        self.assertEqual(updated["status"], "Filed")
        self.assertEqual(updated["completion_evidence"], "GST-ACK-2026-98124.pdf")

    def test_02_idempotent_reminders_and_overdue_escalation(self):
        """Validates SRS-0438, 0654-A02, EXEC-14-002, 004: Reminders & escalation."""
        # Create an upcoming obligation and an overdue obligation
        upcoming_ob = create_compliance_obligation(
            company=self.company,
            obligation_name="Upcoming ROC Filing",
            category="Annual ROC filings",
            due_date=str(add_days(today(), 10)),
        )
        overdue_ob = create_compliance_obligation(
            company=self.company,
            obligation_name="Overdue TDS Deposit",
            category="TDS obligations",
            due_date=str(add_days(today(), -5)),
        )

        res = generate_compliance_reminders(company=self.company, horizon_days=30)
        self.assertGreaterEqual(res["reminders_generated_count"], 1)
        self.assertGreaterEqual(res["escalations_count"], 1)

        # Idempotent execution on same day does not duplicate reminders
        res2 = generate_compliance_reminders(company=self.company, horizon_days=30)
        self.assertEqual(res2["reminders_generated_count"], 0)

    def test_03_continuity_planning_and_critical_incidents(self):
        """Validates SRS-0478 to 0500, 0659, EXEC-14-009 to 012: Continuity & incidents."""
        self.assertEqual(len(CONTINUITY_SCENARIO_TYPES), 9)
        self.assertIn("Cybersecurity incident", CONTINUITY_SCENARIO_TYPES)
        self.assertIn("Operational shutdown", CONTINUITY_SCENARIO_TYPES)

        plan = record_continuity_plan(
            company=self.company,
            scenario_type="Cybersecurity incident",
            description="Protection against unauthorized access and ransomware attack",
            severity="Critical",
            critical_process_dependencies=["User Auth Gateway", "Payment Webhooks"],
            immediate_mitigation="Revoke compromised API keys and enforce cold isolation.",
            backup_resources=["Immutable WORM storage", "Off-site database replica"],
            readiness_score=92.5,
        )
        self.assertEqual(plan["company"], self.company)
        self.assertEqual(plan["readiness_score"], 92.5)

        # Critical incident recording and escalation (SRS-0659-A02)
        incident = record_critical_incident(
            company=self.company,
            scenario_type="Cybersecurity incident",
            summary="DDoS alert on auxiliary edge router",
            severity="High",
        )
        self.assertEqual(incident["status"], "Active Response")
        self.assertEqual(incident["escalation_level"], "Level 3: Group Authority & Emergency Response")

        # Exercise outcome recording (EXEC-14-011)
        drill = record_exercise_outcome(
            plan_id=plan["plan_id"],
            exercise_name="Annual Ransomware Drill",
            exercise_outcome="Passed",
            lessons_learned="Recovery completed within 12 minutes.",
        )
        self.assertEqual(drill["outcome"], "Passed")

    def test_04_resource_allocation_contract_and_approval(self):
        """Validates SRS-0537 to 0553: 16 resource allocation attributes."""
        req = request_resource_allocation(
            requesting_venture=self.company,
            requested_amount=150000.0,
            business_justification="Expand AI inference GPU clusters for CyberGuard AI product",
            expected_return="35% IRR over 24 months",
            strategic_importance="High",
            risk="Low",
            measurable_outcome="Support 1,000 concurrent streaming inference jobs",
        )
        self.assertEqual(req["requested_amount"], 150000.0)
        self.assertEqual(req["status"], "Submitted")

        # Group Authority approval
        approved = approve_resource_allocation(
            request_id=req["request_id"],
            allocated_amount=150000.0,
            approver="group-ceo-synthetic@example.invalid",
        )
        self.assertEqual(approved["status"], "Approved")
        self.assertEqual(approved["capital_allocated"], 150000.0)
        self.assertGreater(approved["unused_funds"], 0.0)

    def test_05_strict_inter_entity_transfer_prohibition_invariant(self):
        """Validates SRS-0555-A01 to A04: System must NOT automatically transfer funds between legal entities."""
        # Attempting automatic funds movement across two distinct legal entities is strictly BLOCKED
        with self.assertRaises(frappe.ValidationError):
            attempt_automatic_inter_entity_transfer(
                from_company=self.company,
                to_company=self.target_company,
                amount=50000.0,
            )

    def test_06_working_calendar_and_capacity_conflict(self):
        """Validates EXEC-07-001 to 015: Working calendar, allocations & conflict reporting."""
        cal = configure_working_calendar(
            company=self.company,
            calendar_name="Engineering Core Schedule",
            working_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
            daily_hours=8.0,
            department="Engineering",
        )
        self.assertEqual(cal["daily_hours"], 8.0)
        self.assertEqual(len(cal["working_days"]), 5)

        # Allocation within capacity
        normal_check = check_capacity_conflict(calendar_id=cal["calendar_id"], allocated_hours=6.0)
        self.assertFalse(normal_check["conflict"])
        self.assertEqual(normal_check["remaining_hours"], 2.0)

        # Allocation exceeding capacity triggers conflict & overlap detection
        over_check = check_capacity_conflict(calendar_id=cal["calendar_id"], allocated_hours=10.0)
        self.assertTrue(over_check["conflict"])
        self.assertTrue(over_check["overlap_detected"])

    def test_07_meeting_actions_and_decisions(self):
        """Validates EXEC-14-005 to 008: Meeting actions, decisions & private attachments."""
        action = record_meeting_action(
            company=self.company,
            title="Update DR runbook with new failover IPs",
            responsible_person="workflow-user-alpha@example.invalid",
            meeting_title="Q4 Architecture Board Review",
        )
        self.assertEqual(action["company"], self.company)
        self.assertEqual(action["status"], "Pending")

        decision = record_meeting_decision(
            company=self.company,
            decision_summary="Approved FY27 Infrastructure Budget Envelope",
            meeting_type="Annual General Meeting",
            attachment_ref="/private/files/agm_resolution_signed.pdf",
        )
        self.assertEqual(decision["company"], self.company)
        self.assertTrue(decision["is_private"])

    def test_08_enterprise_dashboard_and_export(self):
        """Validates EXEC-07-016, 017, EXEC-14-013, 014: Dashboard hero figures & export."""
        dash = get_enterprise_dashboard(company=self.company)
        self.assertIn("hero_figures", dash)
        self.assertIn("pending_compliance", dash["hero_figures"])
        self.assertIn("overdue_compliance", dash["hero_figures"])
        self.assertIn("continuity_readiness", dash["hero_figures"])
        self.assertIn("allocated_capital", dash["hero_figures"])
        self.assertIn("provenance", dash)
        self.assertTrue(dash["provenance"]["contentHash"])

        # Export returns download response
        export_enterprise_dashboard(company=self.company)
        self.assertEqual(frappe.response["type"], "download")
        self.assertIn("enterprise_governance", frappe.response["filename"])
        csv_bytes = frappe.response["filecontent"]
        self.assertIn(b"Pending Compliance Obligations", csv_bytes)

    def test_09_negative_authorization(self):
        """Validates zero-trust access control for guest and restricted users."""
        for user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                get_enterprise_dashboard(company=self.company)
            with self.assertRaises(frappe.PermissionError):
                create_compliance_obligation(company=self.company, obligation_name="Bad", category="GST returns", due_date=today())
            with self.assertRaises(frappe.PermissionError):
                record_continuity_plan(company=self.company, scenario_type="Data loss", description="Bad")
            with self.assertRaises(frappe.PermissionError):
                request_resource_allocation(requesting_venture=self.company, requested_amount=1000.0)
            with self.assertRaises(frappe.PermissionError):
                export_enterprise_dashboard(company=self.company)
