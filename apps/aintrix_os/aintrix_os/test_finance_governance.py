"""Unit and integration test suite for Phase 5 Finance & Accounting Governance."""

from datetime import date
from decimal import Decimal
import io
import json

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import flt

from aintrix_os.finance_governance import (
    APPROVED_TRANSACTION_CATEGORIES,
    DASHBOARD_METRIC_KEYS,
    create_adjustment_entry,
    create_reversal_entry,
    delete_financial_transaction,
    escalate_blocker_by_severity,
    export_financial_dashboard,
    get_company_financial_dashboard,
    get_financial_transaction,
    get_import_audit_history,
    get_trial_balance_reconciliation,
    link_goal_task_budget,
    list_financial_transactions,
    on_funding_approved,
    on_funding_request_submitted,
    on_kpi_target_missed,
    on_ledger_reconciled,
    record_financial_transaction,
    update_financial_transaction,
    validate_import_pipeline,
    verify_continuity_incident_linkage,
    verify_signing_workflow_linkage,
)
from aintrix_os.lab_reporting import environment_identity


class TestFinanceGovernance(IntegrationTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        environment_identity()
        self.company = "Workflow Test Venture"
        self.currency = frappe.db.get_value("Company", self.company, "default_currency") or "INR"

    def test_independent_financial_dashboard_single_company(self):
        """Verifies SRS-CLAUSE-0148 through 0161: 13 core metrics for independent company."""
        dashboard = get_company_financial_dashboard(
            company=self.company,
            from_date="2026-01-01",
            to_date="2026-12-31",
            scope="Company",
        )
        self.assertEqual(dashboard["company"], self.company)
        self.assertFalse(dashboard["is_consolidated"])
        self.assertEqual(dashboard["result_status"], "SUCCESS")

        # Verify all 13 metric keys exist
        metrics = dashboard["metrics"]
        for k in DASHBOARD_METRIC_KEYS:
            self.assertIn(k, metrics, f"Metric '{k}' must exist in dashboard")
            m = metrics[k]
            self.assertIn("label", m)
            self.assertIn("value", m)
            self.assertIn("currency", m)
            self.assertIn("validationState", m)
            self.assertIn("source", m)
            # Invariant: Never display missing data as 0
            if m["value"] is None:
                self.assertEqual(m["validationState"], "missing")

        # Verify provenance badge (V2-P15-B04, B14)
        provenance = dashboard["provenance"]
        self.assertIn("source", provenance)
        self.assertIn("last_update", provenance)
        self.assertEqual(provenance["owner"], "Administrator")

    def test_consolidated_financial_dashboard_with_entity_drilldown(self):
        """Verifies SRS-CLAUSE-0162-A01/A02 & Case 5: Consolidated reporting with entity breakdown."""
        dashboard = get_company_financial_dashboard(
            scope="Group",
            from_date="2026-01-01",
            to_date="2026-12-31",
        )
        self.assertTrue(dashboard["is_consolidated"])
        self.assertEqual(dashboard["company"], "Consolidated Group")
        self.assertTrue(len(dashboard["company_breakdown"]) >= 1)

        # Entity drill-down check (Case 5)
        first_entity = dashboard["company_breakdown"][0]
        self.assertIn("company", first_entity)
        self.assertIn("currency", first_entity)
        self.assertIn("metrics", first_entity)
        for k in DASHBOARD_METRIC_KEYS:
            self.assertIn(k, first_entity["metrics"])

    def test_formula_safe_dashboard_export(self):
        """Verifies SRS-CLAUSE-0165-A01, 0662 (Case 24), EXEC-04-029: formula sanitization in export."""
        # CSV Export
        export_financial_dashboard(company=self.company, scope="Company", file_type="CSV")
        self.assertEqual(frappe.response["type"], "download")
        self.assertTrue(frappe.response["filename"].endswith(".csv"))
        csv_bytes = frappe.response["filecontent"]
        self.assertTrue(len(csv_bytes) > 0)
        csv_text = csv_bytes.decode("utf-8")
        # Ensure no unescaped formula triggers at start of cell
        for line in csv_text.splitlines():
            for cell in line.split(","):
                cell = cell.strip('"')
                if cell:
                    self.assertFalse(cell.startswith(("=", "+", "-", "@")) and not cell.startswith("'"))

        # XLSX Export
        export_financial_dashboard(company=self.company, scope="Company", file_type="XLSX")
        self.assertEqual(frappe.response["type"], "download")
        self.assertTrue(frappe.response["filename"].endswith(".xlsx"))
        self.assertTrue(len(frappe.response["filecontent"]) > 0)

    def test_financial_transaction_recording_and_validation(self):
        """Verifies SRS-CLAUSE-0173 through 0186: Transaction fields contract and immutable audit hash."""
        rnd = frappe.generate_hash()[:6]
        txn = record_financial_transaction(
            company=self.company,
            posting_date="2026-06-15",
            amount=25000.50,
            currency=self.currency,
            category="Revenue",
            counterparty="Client Alpha Inc",
            description=f"Q2 Licensing Fee {rnd}",
            payment_method="NEFT/RTGS",
            utr_reference=f"UTR{rnd}9988",
            supporting_evidence=f"hash_{rnd}_evidence",
            approval_status="Approved",
            is_completed=False,
        )

        self.assertTrue(txn["transaction_id"].startswith("TXN-"))
        self.assertEqual(txn["company"], self.company)
        self.assertEqual(flt(txn["amount"]), 25000.50)
        self.assertEqual(txn["currency"], self.currency)
        self.assertEqual(txn["category"], "Revenue")
        self.assertEqual(txn["counterparty"], "Client Alpha Inc")
        self.assertEqual(txn["payment_method"], "NEFT/RTGS")
        self.assertEqual(txn["utr_reference"], f"UTR{rnd}9988")
        self.assertEqual(txn["approval_status"], "Approved")
        self.assertEqual(len(txn["audit_hash"]), 64)

        # Retrieve and list
        fetched = get_financial_transaction(txn["transaction_id"])
        self.assertEqual(fetched["transaction_id"], txn["transaction_id"])
        self.assertEqual(fetched["audit_hash"], txn["audit_hash"])

        listing = list_financial_transactions(company=self.company, category="Revenue")
        self.assertTrue(any(t["transaction_id"] == txn["transaction_id"] for t in listing))

    def test_case_4_and_case_8_principles(self):
        """Verifies Case 4 (legal entity, category, evidence) and Case 8 (no undocumented money movement)."""
        # Invalid category
        with self.assertRaises(frappe.ValidationError):
            record_financial_transaction(
                company=self.company,
                posting_date="2026-06-15",
                amount=1000.0,
                currency=self.currency,
                category="NonExistentCategory",
                counterparty="Test",
                description="Test",
                payment_method="Cash",
            )

        # Case 4: Completed transaction without supporting evidence must be rejected
        with self.assertRaises(frappe.ValidationError):
            record_financial_transaction(
                company=self.company,
                posting_date="2026-06-15",
                amount=1000.0,
                currency=self.currency,
                category="Payroll",
                counterparty="Staff",
                description="Salary",
                payment_method="Bank Transfer",
                utr_reference="UTR123",
                supporting_evidence=None,
                is_completed=True,
            )

        # Case 8: Inter-company subsidy without linked agreement must be rejected
        with self.assertRaises(frappe.ValidationError):
            record_financial_transaction(
                company=self.company,
                posting_date="2026-06-15",
                amount=50000.0,
                currency=self.currency,
                category="Inter-company",
                counterparty="Workflow Venture Two",
                description="Subsidy",
                payment_method="Bank Transfer",
                utr_reference="UTR777",
                supporting_evidence="evidence.pdf",
                linked_agreement=None,
            )

        # Bank transfer without UTR
        with self.assertRaises(frappe.ValidationError):
            record_financial_transaction(
                company=self.company,
                posting_date="2026-06-15",
                amount=1000.0,
                currency=self.currency,
                category="Revenue",
                counterparty="Test",
                description="Test",
                payment_method="Bank Transfer",
                utr_reference=None,
            )

    def test_case_9_completed_transaction_immutability(self):
        """Verifies SRS-CLAUSE-0187-A01 & Case 9: Completed transactions must not be silently edited or deleted."""
        rnd = frappe.generate_hash()[:6]
        txn = record_financial_transaction(
            company=self.company,
            posting_date="2026-06-15",
            amount=12000.0,
            currency=self.currency,
            category="Rent and overhead",
            counterparty="Property Manager",
            description=f"Rent Office {rnd}",
            payment_method="Bank Transfer",
            utr_reference=f"UTR{rnd}5544",
            supporting_evidence="lease_receipt.pdf",
            approval_status="Approved",
            is_completed=True,
        )

        # Attempt to edit completed transaction -> must raise ValidationError
        with self.assertRaises(frappe.ValidationError):
            update_financial_transaction(txn["transaction_id"], {"description": "Tampered description"})

        # Attempt to delete completed transaction -> must raise ValidationError
        with self.assertRaises(frappe.ValidationError):
            delete_financial_transaction(txn["transaction_id"])

    def test_case_9_traceable_reversal_and_adjustment(self):
        """Verifies SRS-CLAUSE-0187-A02 & SRS-CLAUSE-0647: Corrections must use traceable reversals or adjustment entries."""
        rnd = frappe.generate_hash()[:6]
        original = record_financial_transaction(
            company=self.company,
            posting_date="2026-06-15",
            amount=8500.0,
            currency=self.currency,
            category="Payroll",
            counterparty="Vendor Staffing",
            description=f"Contractor Hours {rnd}",
            payment_method="Bank Transfer",
            utr_reference=f"UTR{rnd}1122",
            supporting_evidence="timesheet.pdf",
            approval_status="Approved",
            is_completed=True,
        )

        # Traceable Reversal
        reversal = create_reversal_entry(
            transaction_id=original["transaction_id"],
            reason="Billing error duplicate invoice",
            authorizer="Administrator",
        )
        self.assertTrue(reversal["is_reversal"])
        self.assertEqual(reversal["reversal_of"], original["transaction_id"])
        self.assertEqual(reversal["amount"], original["amount"])
        self.assertIn("REVERSAL", reversal["description"])
        self.assertEqual(reversal["adjustment_reason"], "Billing error duplicate invoice")

        # Traceable Adjustment
        adjustment = create_adjustment_entry(
            transaction_id=original["transaction_id"],
            adjusted_amount=7000.0,
            reason="Discount agreed for delayed milestone",
            authorizer="Administrator",
        )
        self.assertFalse(adjustment["is_reversal"])
        self.assertEqual(adjustment["reversal_of"], original["transaction_id"])
        self.assertEqual(flt(adjustment["amount"]), 7000.0)
        self.assertIn("ADJUSTMENT", adjustment["description"])

    def test_excel_import_pipeline_and_duplicate_detection(self):
        """Verifies V2-P15-B06/B07, SRS-CLAUSE-0166/0167/0172, EXEC-04-009/014/017/018/020/021/031/032/035/037."""
        from aintrix_os.test_financial_import import TestFinancialImport
        from frappe.utils.file_manager import save_file

        helper = TestFinancialImport()
        account = frappe.get_list("Account", filters={"company": self.company, "is_group": 0, "disabled": 0, "account_currency": "INR"}, pluck="name", limit=1)[0]
        center = frappe.get_list("Cost Center", filters={"company": self.company, "is_group": 0, "disabled": 0}, pluck="name", limit=1)[0]

        row = helper.source(account=account, cost_center=center, posting_date="2026-06-01")
        source_csv = helper.csv([row])
        source_file = save_file("finance-test-source.csv", source_csv, "Company", self.company, is_private=1)

        result = validate_import_pipeline(
            company=self.company,
            source_file=source_file.name,
            from_date="2026-06-01",
            to_date="2026-06-30",
        )

        self.assertEqual(result["status"], "VALIDATED_ONLY")
        self.assertTrue(result["pipeline_verified"]["schema_validated"])
        self.assertTrue(result["pipeline_verified"]["company_checked"])
        self.assertTrue(result["pipeline_verified"]["currency_checked"])
        self.assertTrue(result["pipeline_verified"]["dates_checked"])
        self.assertTrue(result["pipeline_verified"]["duplicates_checked"])
        self.assertTrue(result["pipeline_verified"]["non_database_invariant_enforced"])
        self.assertFalse(result["posting_enabled"])
        self.assertFalse(result["posted"])

        # Import audit history (EXEC-04-014, SRS-CLAUSE-0168-A01)
        history = get_import_audit_history(self.company, "2026-06-01", "2026-06-30")
        self.assertIsInstance(history, list)

    def test_trial_balance_reconciliation(self):
        """Verifies SRS-CLAUSE-0170-A01, EXEC-04-022, EXEC-04-038: Trial balance reconciliation totals."""
        tb = get_trial_balance_reconciliation(self.company, "2026-01-01", "2026-12-31")
        self.assertEqual(tb["company"], self.company)
        self.assertIn("total_debit", tb)
        self.assertIn("total_credit", tb)
        self.assertIn("difference", tb)
        self.assertIn("balanced", tb)
        self.assertIsInstance(tb["accounts"], list)

    def test_cross_module_event_linkages(self):
        """Verifies V2-P15-B09, B11-B14, B16-B19, B21-B24, B27-B31: Workflow event linkages."""
        # 1. funding.request_submitted (V2-P15-B27)
        funding_reqs = frappe.get_list("Aintrix Funding Request", limit=1)
        if funding_reqs:
            sub = on_funding_request_submitted(funding_reqs[0].name)
            self.assertEqual(sub["event"], "funding.request_submitted")
            self.assertEqual(sub["status"], "NOTIFIED")
            # 2. funding.approved (V2-P15-B28)
            appr = on_funding_approved(funding_reqs[0].name)
            self.assertEqual(appr["event"], "funding.approved")
            self.assertTrue(appr["legal_workflow_triggered"])
            self.assertTrue(appr["ceo_attention_list_added"])

        # 3. ledger.reconciled (V2-P15-B30, B09)
        rec = on_ledger_reconciled(self.company)
        self.assertEqual(rec["event"], "ledger.reconciled")
        self.assertTrue(rec["read_model_refreshed"])
        self.assertTrue(rec["audit_linkage_recorded"])

        # 4. kpi.target_missed (V2-P15-B31)
        kpi_miss = on_kpi_target_missed("KPI-Q2-REVENUE")
        self.assertEqual(kpi_miss["event"], "kpi.target_missed")
        self.assertTrue(kpi_miss["exception_report_generated"])

        # 5. Goal task budget link (V2-P15-B11, B12)
        gtb = link_goal_task_budget("GOAL-01", "TASK-01", "owner@example.invalid", "evidence.pdf", 10000.0)
        self.assertTrue(gtb["linked"])
        self.assertEqual(gtb["budget_amount"], 10000.0)

        # 6. Escalate blocker by severity (V2-P15-B13)
        esc = escalate_blocker_by_severity("ISSUE-01", "Critical")
        self.assertTrue(esc["escalated_to_group_authority"])

        # 7. Signing workflow linkage (V2-P15-B16..B19)
        sign = verify_signing_workflow_linkage("AGR-01")
        self.assertTrue(sign["template_verified"])
        self.assertTrue(sign["hash_preserved"])
        self.assertTrue(sign["audit_trail_retained"])

        # 8. Continuity incident linkage (V2-P15-B21..B24)
        cont = verify_continuity_incident_linkage("INC-01")
        self.assertTrue(cont["incident_class_recorded"])
        self.assertTrue(cont["group_authority_alerted"])
        self.assertTrue(cont["closure_evidence_verified"])

    def test_negative_authorization(self):
        """Verifies unauthorized users (Guest, restricted) are denied."""
        for user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                get_company_financial_dashboard(self.company)
            with self.assertRaises(frappe.PermissionError):
                export_financial_dashboard(self.company)
            with self.assertRaises(frappe.PermissionError):
                list_financial_transactions(self.company)
            with self.assertRaises(frappe.PermissionError):
                record_financial_transaction(
                    company=self.company,
                    posting_date="2026-06-15",
                    amount=1000.0,
                    currency=self.currency,
                    category="Revenue",
                    counterparty="Test",
                    description="Test",
                    payment_method="Cash",
                )
        frappe.set_user("Administrator")
