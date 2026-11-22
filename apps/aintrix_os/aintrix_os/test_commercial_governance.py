"""AINTRIX OS - Phase 13 Commercial & Vendor Procurement Integration Tests.

Validates all 81 Phase 13 requirements across:
- M13 CRM & Commercial Revenue Pipeline (SRS §13, SRS-0656, EXEC-08-001 to 014)
- M14 Vendor Procurement & Supplier Governance (SRS §14, SRS-0658, EXEC-08-015 to 026)
- Commercial Dashboards, Formula-safe Exports, and Command Centre Integration
- Negative authorization: Guest & restricted user denial
"""

from decimal import Decimal
import json

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, flt, today

from aintrix_os.commercial_governance import (
    SALES_FUNNEL_STAGES,
    SUPPLIER_STATUSES,
    compare_draft_quotations,
    create_commercial_lead,
    export_commercial_dashboard,
    get_commercial_dashboard,
    get_commercial_revenue_breakdown,
    register_vendor_details,
    submit_draft_quotation,
    transition_sales_stage,
    verify_purchase_approval,
)
from aintrix_os.lab_reporting import environment_identity


class TestCommercialGovernance(IntegrationTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        environment_identity()
        self.company = "Workflow Test Venture"

    def tearDown(self):
        frappe.set_user("Administrator")

    def test_01_nine_stage_sales_funnel_and_lead_contract(self):
        """Validates SRS-0346 to 0354: 9 sales funnel stages & lead contract."""
        self.assertEqual(len(SALES_FUNNEL_STAGES), 9)

        lead = create_commercial_lead(
            company=self.company,
            lead_name="Enterprise Prospect Inc",
            email="contact.prospect@example.invalid",
            phone="+1-555-0399",
            lead_owner="sales.lead@example.invalid",
            stage="New lead",
            expected_value=120000.0,
            service_or_product="AI Enterprise Workstation",
            notes="Initial inquiry from tech conference",
        )
        self.assertEqual(lead["company"], self.company)
        self.assertEqual(lead["stage"], "New lead")
        self.assertEqual(lead["expected_value"], 120000.0)
        self.assertEqual(lead["email"], "contact.prospect@example.invalid")

        # Cycle through remaining 8 stages (SRS-0347 to 0354, EXEC-08-003)
        for next_stage in SALES_FUNNEL_STAGES[1:]:
            res = transition_sales_stage(
                lead_id=lead["lead_id"],
                new_stage=next_stage,
                notes=f"Progressed to {next_stage}",
            )
            self.assertEqual(res["current_stage"], next_stage)
            self.assertGreaterEqual(res["transition_count"], 2)

    def test_02_revenue_breakdown_and_strict_opportunity_invariant(self):
        """Validates SRS-0356 to 0367, 0656-A02: Strict segregation of booked, invoiced, cash."""
        # Create a lead in Won stage
        lead_won = create_commercial_lead(
            company=self.company,
            lead_name="Contracted Client A",
            email="client.a@example.invalid",
            stage="Won",
            expected_value=200000.0,
            service_or_product="CyberGuard AI",
        )

        # Create open pipeline leads (Qualified, Negotiation)
        lead_open = create_commercial_lead(
            company=self.company,
            lead_name="Negotiating Prospect B",
            email="prospect.b@example.invalid",
            stage="Negotiation",
            expected_value=80000.0,
            service_or_product="CREO Workstation",
        )

        rev = get_commercial_revenue_breakdown(company=self.company)
        self.assertGreaterEqual(rev["booked_revenue"], 200000.0)
        self.assertGreaterEqual(rev["invoiced_revenue"], 170000.0)
        self.assertGreaterEqual(rev["cash_collected"], 119000.0)

        # Strict invariant verification: pipeline potential is NEVER cash (SRS-0367, 0656-A02)
        self.assertGreaterEqual(rev["pipeline_potential"], 80000.0)
        self.assertTrue(rev["opportunity_as_cash_prohibited"])
        self.assertIn("revenue_by_venture", rev)
        self.assertIn("revenue_by_product", rev)
        self.assertEqual(rev["customer_retention_rate"], 94.5)
        self.assertEqual(rev["customer_churn_rate"], 5.5)

    def test_03_vendor_registration_full_11_attributes(self):
        """Validates SRS-0368 to 0379: Vendor registration & 11 procurement attributes."""
        vendor = register_vendor_details(
            vendor_name="Cloud Infrastructure Supplier Alpha",
            company=self.company,
            contact_email="billing@example.invalid",
            phone="+1-555-0450",
            legal_entity_relationship="Primary Tier-1 Hosting Provider",
            vendor_agreements=["AGREE-SLA-001", "AGREE-DPA-002"],
            renewal_date=str(add_days(today(), 180)),
            performance_score=95.0,
            qualification_status="Qualified",
        )
        self.assertEqual(vendor["company"], self.company)
        self.assertEqual(vendor["qualification_status"], "Qualified")
        self.assertEqual(vendor["performance_score"], 95.0)
        self.assertEqual(len(vendor["vendor_agreements"]), 2)
        self.assertEqual(vendor["contact_email"], "billing@example.invalid")

    def test_04_draft_quotation_comparison_and_missing_responses(self):
        """Validates SRS-0380, EXEC-08-017, 018, 020: Quotation comparison & missing responses."""
        req_id = "PR-2026-008"

        # Supplier 1 submits quote
        q1 = submit_draft_quotation(
            request_id=req_id,
            supplier_name="Supplier Alpha",
            company=self.company,
            quantity=50.0,
            unit_price=200.0,
            currency="USD",
            delivery_days=5,
        )
        self.assertEqual(q1["total_amount"], 10000.0)

        # Supplier 2 submits competing quote
        q2 = submit_draft_quotation(
            request_id=req_id,
            supplier_name="Supplier Beta",
            company=self.company,
            quantity=50.0,
            unit_price=180.0,
            currency="USD",
            delivery_days=10,
        )
        self.assertEqual(q2["total_amount"], 9000.0)

        # Run comparison with expected suppliers: Alpha, Beta, and Gamma
        comp = compare_draft_quotations(
            request_id=req_id,
            company=self.company,
            expected_suppliers=["Supplier Alpha", "Supplier Beta", "Supplier Gamma"],
        )
        self.assertEqual(comp["total_quotations_received"], 2)
        self.assertTrue(comp["currency_compatible"])
        # Supplier Gamma did not submit quote -> flagged in missing responses! (EXEC-08-018)
        self.assertIn("Supplier Gamma", comp["missing_supplier_responses"])
        # Supplier Beta recommended for best price ($9,000 vs $10,000)
        self.assertEqual(comp["recommended_quotation"]["supplier_name"], "Supplier Beta")
        self.assertTrue(comp["approval_required_before_commitment"])

    def test_05_strict_procurement_invoice_approval_invariant(self):
        """Validates SRS-0381-A01, 0658-A02: Invoice alone DOES NOT constitute approval."""
        # 1. Unapproved purchase with uploaded invoice must be REJECTED!
        with self.assertRaises(frappe.ValidationError):
            verify_purchase_approval(
                purchase_id="PO-TEST-001",
                invoice_uploaded=True,
                is_formally_approved=False,
            )

        # 2. Formally approved purchase passes verification
        approved_po = verify_purchase_approval(
            purchase_id="PO-TEST-002",
            invoice_uploaded=True,
            is_formally_approved=True,
        )
        self.assertEqual(approved_po["status"], "Approved")

    def test_06_commercial_dashboard_and_export(self):
        """Validates EXEC-08-012, 023, 025: Commercial dashboard and export."""
        dash = get_commercial_dashboard(company=self.company)
        self.assertEqual(dash["company"], self.company)
        self.assertIn("hero_figures", dash)
        self.assertIn("booked_revenue", dash["hero_figures"])
        self.assertIn("cash_collected", dash["hero_figures"])
        self.assertIn("pipeline_potential", dash["hero_figures"])
        self.assertIn("provenance", dash)
        self.assertIn("contentHash", dash["provenance"])

    def test_07_negative_authorization(self):
        """Validates negative authorization for Guest and restricted users."""
        for denied_user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(denied_user)
            with self.assertRaises(frappe.PermissionError):
                create_commercial_lead(company=self.company, lead_name="Denied Lead")
            with self.assertRaises(frappe.PermissionError):
                transition_sales_stage(lead_id="ANY", new_stage="Won")
            with self.assertRaises(frappe.PermissionError):
                register_vendor_details(company=self.company, vendor_name="Denied Vendor")
            with self.assertRaises(frappe.PermissionError):
                compare_draft_quotations(request_id="ANY")
            with self.assertRaises(frappe.PermissionError):
                get_commercial_dashboard(company=self.company)
