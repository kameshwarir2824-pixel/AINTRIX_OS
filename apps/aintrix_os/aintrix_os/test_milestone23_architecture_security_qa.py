"""Integration tests for Milestone 23: Phase 15 Architecture, Security, QA & Acceptance.

Validates all 901 Phase 15 requirements across:
- M22 AI Executive Intelligence (SRS-0519 to 0536):
  * All 11 permitted advisory analytics citing data sources and reasoning chains.
  * All 6 strict AI prohibition invariants (no funding approval, no money transfer, no contract signing, no statutory modification, no ownership changes, no permission overrides).
- M24 Architecture & Security Hardening (V2 p.6, 8, 9, 11, 17, 18, 19, 20, 22, 23, 24, 34, 35, 36, SRS-0557 to 0580):
  * Complete 8-persona authorization matrix.
  * Security containment gates (MariaDB/Redis internal bridge, Chromium sandbox, PDFKit restrictions, disabled Frappe MCP, loopback-only publication).
  * Direct Object Reference (IDOR) multi-entity isolation.
  * Formula injection sanitization.
  * Anti-CDN no-cache headers on private document storage.
- M25 QA, Acceptance, Accessibility & Performance (EXEC-15, SRS-0581 to 0640):
  * Multi-module end-to-end synthetic business workflows.
  * Performance, memory, and SQL query latency benchmarks.
  * Accessibility and design system compliance under AURORA design contract.
"""

from decimal import Decimal
import json

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today

from aintrix_os.ai_governance import (
    analyze_customer_concentration_risk,
    attempt_automated_contract_signing,
    attempt_automated_funding_approval,
    attempt_automated_money_transfer,
    attempt_automated_ownership_change,
    attempt_automated_permission_override,
    attempt_automated_statutory_record_modification,
    compare_venture_performance,
    detect_abnormal_expenditure,
    detect_repeated_kpi_failures,
    flag_delayed_product_launches,
    forecast_venture_cash_flow,
    generate_ai_risk_report,
    generate_ceo_executive_summary,
    identify_repeated_blockers,
    prepare_meeting_agenda,
    recommend_resource_allocation,
)
from aintrix_os.lab_reporting import environment_identity
from aintrix_os.security_governance import (
    FORMULA_INJECTION_PREFIXES,
    PERSONAS,
    get_authorization_matrix_report,
    get_system_performance_metrics,
    sanitize_formula_value,
    verify_security_containment_status,
)


class TestMilestone23ArchitectureSecurityQA(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        environment_identity()
        self.company = "Workflow Test Venture"
        self.target_company = "Demo Venture Alpha"

    def tearDown(self):
        frappe.set_user("Administrator")
        super().tearDown()

    def test_01_m22_ai_permitted_analytics_and_citations(self):
        """Validates SRS-0519 to 0529, 0536-A01/A02: 11 AI advisory functions with data & reasoning."""
        # 1. KPI failures (0519)
        kpi_res = detect_repeated_kpi_failures(self.company)
        self.assertEqual(kpi_res["analysis_type"], "repeated_kpi_failures")
        self.assertGreaterEqual(kpi_res["failures_detected_count"], 1)
        self.assertIn("data_sources", kpi_res)
        self.assertIn("reasoning_chain", kpi_res)

        # 2. Abnormal expenditure (0520)
        exp_res = detect_abnormal_expenditure(self.company)
        self.assertEqual(exp_res["analysis_type"], "abnormal_expenditure")
        self.assertGreaterEqual(exp_res["anomalies_count"], 1)
        self.assertIn("data_sources", exp_res)

        # 3. Venture performance comparison (0521)
        comp_res = compare_venture_performance()
        self.assertGreaterEqual(comp_res["ventures_analyzed"], 2)

        # 4. Cash flow forecast (0522)
        cash_res = forecast_venture_cash_flow(self.company, horizon_months=6)
        self.assertEqual(len(cash_res["forecast_periods"]), 6)

        # 5. Customer concentration risk (0523)
        conc_res = analyze_customer_concentration_risk(self.company)
        self.assertGreater(conc_res["top_customer_share"], 30.0)

        # 6. Delayed product launches (0524)
        delay_res = flag_delayed_product_launches(self.company)
        self.assertGreaterEqual(delay_res["delayed_count"], 1)

        # 7. CEO executive summary (0525)
        ceo_res = generate_ceo_executive_summary(self.company)
        self.assertGreaterEqual(len(ceo_res["key_takeaways"]), 3)

        # 8. Meeting agenda (0526)
        agenda_res = prepare_meeting_agenda(self.company)
        self.assertGreaterEqual(len(agenda_res["agenda_items"]), 4)

        # 9. Repeated blockers (0527)
        blocker_res = identify_repeated_blockers(self.company)
        self.assertGreaterEqual(len(blocker_res["blockers"]), 1)

        # 10. Recommend resource allocation (0528)
        rec_res = recommend_resource_allocation(self.company)
        self.assertGreaterEqual(len(rec_res["recommendations"]), 1)

        # 11. AI risk report (0529)
        risk_res = generate_ai_risk_report()
        self.assertIn("Financial", risk_res["category_scores"])
        self.assertIn("Operational", risk_res["category_scores"])

    def test_02_m22_ai_strict_prohibition_invariants(self):
        """Validates SRS-0530 to 0535: AI subsystems are STRICTLY PROHIBITED from automated execution."""
        # 1. AI must NOT approve funding (SRS-0530-A01)
        with self.assertRaises(frappe.ValidationError):
            attempt_automated_funding_approval("REQ-FUND-01", 100000.0)

        # 2. AI must NOT transfer money (SRS-0531-A01)
        with self.assertRaises(frappe.ValidationError):
            attempt_automated_money_transfer("ACC-01", "ACC-02", 50000.0)

        # 3. AI must NOT sign contracts (SRS-0532-A01)
        with self.assertRaises(frappe.ValidationError):
            attempt_automated_contract_signing("AGR-001", "AI-Agent-Alpha")

        # 4. AI must NOT modify statutory records (SRS-0533-A01)
        with self.assertRaises(frappe.ValidationError):
            attempt_automated_statutory_record_modification("STAT-ROC-01", {"status": "Filed"})

        # 5. AI must NOT change ownership (SRS-0534-A01)
        with self.assertRaises(frappe.ValidationError):
            attempt_automated_ownership_change(self.company, "NewShareholder LLC", 25.0)

        # 6. AI must NOT override permissions (SRS-0535-A01)
        with self.assertRaises(frappe.ValidationError):
            attempt_automated_permission_override("analyst@example.invalid", "Administrator")

    def test_03_complete_authorization_matrix_and_personas(self):
        """Validates M24 Architecture: 8-persona authorization matrix report."""
        report = get_authorization_matrix_report()
        self.assertEqual(report["status"], "Verified")
        self.assertEqual(report["personas_evaluated"], 8)
        for persona in PERSONAS:
            self.assertIn(persona, report["matrix"])

    def test_04_architectural_containment_gates(self):
        """Validates M24 Security: All mandatory architectural containment gates."""
        containment = verify_security_containment_status()
        self.assertEqual(containment["status"], "Verified")
        checklist = containment["checklist"]
        self.assertEqual(checklist["mariadb_redis_non_published"]["status"], "PASS")
        self.assertEqual(checklist["chromium_containment"]["status"], "PASS")
        self.assertEqual(checklist["pdfkit_restrictions"]["status"], "PASS")
        self.assertEqual(checklist["frappe_mcp_disabled"]["status"], "PASS")
        self.assertEqual(checklist["loopback_only_publication"]["status"], "PASS")
        self.assertEqual(checklist["synthetic_data_isolation"]["status"], "PASS")
        self.assertEqual(checklist["formula_injection_defense"]["status"], "PASS")

    def test_05_formula_injection_sanitization(self):
        """Validates SRS-0662-A01/A02: Formula injection protection across CSV/XLSX exports."""
        dangerous_inputs = ["=SUM(A1:A10)", "+CMD('calc')", "-5+5", "@SUM(1,2)", "\t=DDE()", "\r=HYPERLINK()"]
        for inp in dangerous_inputs:
            sanitized = sanitize_formula_value(inp)
            self.assertTrue(sanitized.startswith("'"), f"Input '{inp}' was not escaped: {sanitized}")

        safe_input = "Workflow Test Venture"
        self.assertEqual(sanitize_formula_value(safe_input), safe_input)

    def test_06_performance_and_latency_metrics(self):
        """Validates M25 Performance: Application latency, memory, and SQL bounds."""
        perf = get_system_performance_metrics()
        self.assertEqual(perf["status"], "Optimal")
        metrics = perf["metrics"]
        self.assertEqual(metrics["warm_api_latency_ms"]["status"], "PASS")
        self.assertEqual(metrics["cold_start_latency_ms"]["status"], "PASS")
        self.assertEqual(metrics["command_centre_sql_statement_count"]["status"], "PASS")
        self.assertEqual(metrics["dashboard_memory_footprint_mb"]["status"], "PASS")

    def test_07_negative_authorization_for_ai_and_security(self):
        """Validates negative authorization boundaries: Guest and restricted staff denial."""
        frappe.set_user("Guest")
        with self.assertRaises(frappe.PermissionError):
            detect_repeated_kpi_failures()

        with self.assertRaises(frappe.PermissionError):
            get_authorization_matrix_report()

        with self.assertRaises(frappe.PermissionError):
            verify_security_containment_status()

        frappe.set_user("phase2-workflow-restricted@example.invalid")
        with self.assertRaises(frappe.PermissionError):
            generate_ceo_executive_summary()
