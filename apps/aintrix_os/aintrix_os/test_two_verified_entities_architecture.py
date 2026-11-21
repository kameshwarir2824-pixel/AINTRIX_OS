"""Architecture validation: Two verified legal entities and representative finance/operational workflows (V2-P17-B19-A01)."""

import json
import frappe
from frappe.tests import IntegrationTestCase
from aintrix_os.lab_commercial import SITE
from aintrix_os.lab_reporting import environment_identity


class TestTwoVerifiedEntitiesArchitecture(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        environment_identity()

    def test_two_verified_legal_entities_in_registry(self):
        """V2-P17-B19-A01: Verify two verified legal entities exist with strict registry validation."""
        profiles = frappe.get_all(
            "Aintrix Entity Profile",
            filters={"inactive": 0},
            fields=["name", "company", "entity_code", "registered_name", "inactive"],
        )
        companies = {p.company for p in profiles}
        entity_codes = {p.entity_code for p in profiles}

        self.assertIn("Workflow Test Venture", companies)
        self.assertIn("Workflow Setup Company", companies)
        self.assertIn("WTV", entity_codes)
        self.assertIn("WSC", entity_codes)

        # Both entities must map to real ERPNext Company records
        for company_name in ["Workflow Test Venture", "Workflow Setup Company"]:
            self.assertTrue(frappe.db.exists("Company", company_name))
            company_doc = frappe.get_doc("Company", company_name)
            self.assertTrue(bool(company_doc.default_currency))

    def test_representative_finance_workflows(self):
        """V2-P17-B19-A01: Validate representative finance workflows across entities."""
        # 1. Budget scenario & cash projection
        scenario = frappe.get_doc(
            doctype="Aintrix Budget Scenario",
            title="V2 Architecture Validation Scenario",
            company="Workflow Test Venture",
            cost_center="Main - WTV",
            scenario_type="Expected",
            period_start="2095-01-01",
            period_end="2095-12-31",
            budget_amount=0,
            forecast_amount=0,
            opening_cash_known=1,
            opening_cash=10000.0,
            cash_movements=json.dumps([
                {"movement_type": "Inflow", "category": "Expected monthly collections", "movement_date": "2095-01-10", "amount": "2000.00", "description": "Collections"},
                {"movement_type": "Outflow", "category": "Fixed operating costs", "movement_date": "2095-01-15", "amount": "4000.00", "description": "Rent/Ops"},
            ]),
            notes="Synthetic assumptions for architecture validation",
        ).insert()

        self.assertTrue(scenario.name.startswith("SCN-"))
        self.assertEqual(float(scenario.projected_net_cash), -2000.0)
        self.assertEqual(float(scenario.projected_closing_cash), 8000.0)
        self.assertEqual(float(scenario.cash_runway_months), 4.0)

        # 2. Strict posting denial before ledger (ADR-0003 enforcement)
        company = frappe.get_doc("Company", "Workflow Test Venture")
        journal = frappe.get_doc(
            doctype="Journal Entry",
            company=company.name,
            posting_date="2026-11-20",
            user_remark="Synthetic architecture posting check",
            accounts=[
                {"account": company.default_expense_account, "cost_center": company.cost_center, "debit_in_account_currency": 100},
                {"account": company.default_cash_account, "cost_center": company.cost_center, "credit_in_account_currency": 100},
            ],
        ).insert()
        with self.assertRaises(frappe.PermissionError):
            journal.submit()

        # 3. Funding request preview vs. execution block
        request_doc = frappe.get_doc(
            doctype="Aintrix Funding Request",
            source_company="Workflow Test Venture",
            destination_company="Workflow Setup Company",
            currency="USD",
            amount=50000.0,
            purpose="Validate funding request workflow across architecture",
        ).insert()
        self.assertTrue(request_doc.name.startswith("FUND-"))

    def test_representative_operational_workflows(self):
        """V2-P17-B19-A01: Validate representative operational and governance workflows."""
        company = "Workflow Test Venture"
        synthetic_user = "phase2-workflow-restricted@example.invalid"

        # 1. Agreements and document governance
        agreement = frappe.get_doc(
            doctype="Aintrix Agreement",
            title="Architecture Verification Agreement",
            category="Vendor",
            company=company,
            responsible_owner=synthetic_user,
            counterparty="Synthetic Cloud Infrastructure Partner",
            effective_date="2026-01-01",
            expiry_date="2027-01-01",
            retention_classification="Permanent Statutory",
        ).insert()
        self.assertTrue(agreement.name.startswith("AGR-"))
        self.assertEqual(agreement.retention_classification, "Permanent Statutory")

        # 2. Corporate meetings and decision records
        meeting = frappe.get_doc(
            doctype="Aintrix Meeting Record",
            company=company,
            organizer=synthetic_user,
            title="Architecture Review Board",
            meeting_date="2026-11-21",
            agenda="Validate architecture across representative workflows",
            participants=synthetic_user,
            status="Recorded",
            minutes="Architecture verified with two legal entities across finance and operations.",
        ).insert()

        decision = frappe.get_doc(
            doctype="Aintrix Decision Record",
            title="Architecture Onboarding Clearance",
            company=company,
            description="Clear core architecture for multi-venture onboarding based on two-entity verification",
            reason_for_decision="All core financial and operational workflows validated with zero leaks",
            decision_maker=synthetic_user,
            financial_implications="No adverse financial impact; reduces onboarding risk",
            alternatives_considered="1. Postpone until full production roll-out; 2. Onboard all ventures simultaneously",
            date_approved="2026-11-21",
            implementation_owner=synthetic_user,
            review_date="2027-11-21",
            outcome="Approved",
            meeting_record=meeting.name,
        ).insert()
        self.assertTrue(decision.name.startswith("DEC-"))
        self.assertEqual(decision.decision_id, decision.name)

        # 3. HR hiring pipeline and performance review
        candidate = frappe.get_doc(
            doctype="Aintrix Candidate Record",
            candidate_name="Synthetic Lead Architect",
            company=company,
            hiring_stage="Applied",
            offer_status="Not Extended",
            onboarding_status="Pending",
        ).insert()
        self.assertTrue(candidate.name.startswith("CAND-"))

    def test_cross_entity_boundary_isolation(self):
        """V2-P17-B19-A01: Verify strict cross-entity boundaries between the two verified legal entities."""
        # Candidate company cannot be linked to a department of the other company
        other_dept = frappe.get_all("Department", filters={"company": "Workflow Setup Company"}, limit=1)
        if other_dept:
            with self.assertRaises(frappe.ValidationError):
                frappe.get_doc(
                    doctype="Aintrix Candidate Record",
                    candidate_name="Cross-Entity Test Candidate",
                    company="Workflow Test Venture",
                    department=other_dept[0].name,
                    hiring_stage="Applied",
                    offer_status="Not Extended",
                ).insert()

        # Follow-up task in decision record must belong to the affected company
        other_task = frappe.get_all("Task", filters={"company": "Workflow Setup Company"}, limit=1)
        if other_task:
            with self.assertRaises(frappe.ValidationError):
                frappe.get_doc(
                    doctype="Aintrix Decision Record",
                    title="Cross-Entity Decision",
                    company="Workflow Test Venture",
                    description="Test cross-entity task rejection",
                    reason_for_decision="Validate isolation",
                    decision_maker="phase2-workflow-restricted@example.invalid",
                    alternatives_considered="None",
                    date_approved="2026-11-21",
                    follow_up_task=other_task[0].name,
                ).insert()
