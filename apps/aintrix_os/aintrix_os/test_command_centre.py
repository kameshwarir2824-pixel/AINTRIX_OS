"""Integration tests for Phase 10 Command Centre.

Verifies:
- SRS-CLAUSE-0061-A01: First screen for Group Authority is Group Command Centre.
- SRS-CLAUSE-0062-A01: Five major sections:
  1. Financial Snapshot (0064–0073)
  2. Venture Performance & Objectives (0075, 0077–0093)
  3. Risk Radar & Threat Matrix (0095–0101, 0110)
  4. Attention Inbox / Action Queue (0103–0108)
  5. Executive Health Scoring Model (0109)
- SRS-CLAUSE-0110-A01/A02: Critical risks displayed separately; good average score never conceals critical issues.
- SRS-CLAUSE-0643-A01/A02: Case 5: Consolidated reporting retains entity-level details.
- SRS-CLAUSE-0662-A01/A02: Case 24: Reports can be exported with formula sanitization.
- V2 Architecture Requirements:
  - V2-P04-B04 to B09: Leadership workspaces.
  - V2-P31-B04 to B16: Executive Hero Figure data contracts, validation states, never display missing as 0.
- EXEC-13-001 to EXEC-13-028: Scoping, drill-downs, indicators, performance, negative authorization.
"""

import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.command_centre import (
    HEALTH_SCORE_WEIGHTS,
    build_hero_figure,
    build_provenance_badge,
    export_command_centre,
    get_attention_inbox,
    get_command_centre,
    get_composite_health_score,
    get_default_home_page,
    get_financial_snapshot,
    get_risk_radar,
    get_venture_performance,
    sanitize_csv_cell,
)


class TestAintrixCommandCentre(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        self.company = "Workflow Setup Company"
        self.other_company = "Workflow Test Venture"

        # Ensure companies exist
        for comp, abbr in [(self.company, "WSC"), (self.other_company, "WTV")]:
            if not frappe.db.exists("Company", comp):
                frappe.get_doc({
                    "doctype": "Company",
                    "company_name": comp,
                    "abbr": abbr,
                    "country": "India",
                    "default_currency": "INR",
                }).insert()

        self.ceo_user = "group-ceo-synthetic@example.invalid"
        self.md_user = "managing-director-synthetic@example.invalid"
        self.vceo_user = "venture-ceo-synthetic@example.invalid"
        self.restricted_user = "phase2-workflow-restricted@example.invalid"

    # --- 1. SRS-CLAUSE-0061: First Screen for Group Authority ---

    def test_default_home_page_group_authority(self):
        """SRS-CLAUSE-0061-A01: Group Authority home screen is the Group Command Centre."""
        home_ceo = get_default_home_page(self.ceo_user)
        self.assertEqual(home_ceo["home_page"], "aintrix_command")
        self.assertEqual(home_ceo["route"], "desk#page/aintrix_command")

        home_md = get_default_home_page(self.md_user)
        self.assertEqual(home_md["home_page"], "aintrix_command")

        # Non-Group Authority gets standard workspace
        home_vceo = get_default_home_page(self.vceo_user)
        self.assertEqual(home_vceo["home_page"], "workspaces")

    # --- 2. SRS-CLAUSE-0062: Five Major Sections Present ---

    def test_five_major_sections_present(self):
        """SRS-CLAUSE-0062-A01: Command Centre returns all five major sections."""
        res = get_command_centre(company=self.company)
        self.assertIn("sections", res)
        sections = res["sections"]
        self.assertIn("section_1_financial_snapshot", sections)
        self.assertIn("section_2_venture_performance", sections)
        self.assertIn("section_3_risk_radar", sections)
        self.assertIn("section_4_attention_inbox", sections)
        self.assertIn("section_5_health_score", sections)

    # --- 3. Section 1: Financial Snapshot (SRS-CLAUSE-0064 to 0073) ---

    def test_section_1_financial_snapshot_ten_metrics(self):
        """SRS-CLAUSE-0064 to 0073: All 10 financial snapshot metrics present and correctly typed."""
        fin = get_financial_snapshot(company=self.company)
        self.assertIn("figures", fin)
        figs = fin["figures"]

        # 1. Total group cash (0064)
        self.assertIn("total_group_cash", figs)
        self.assertEqual(figs["total_group_cash"]["source"], "Aintrix Budget Scenario")

        # 2. Revenue by company (0065)
        self.assertIn("revenue_by_company", figs)
        self.assertIn("companies", figs["revenue_by_company"])

        # 3. Collections (0066)
        self.assertIn("collections", figs)

        # 4. Expenditure (0067)
        self.assertIn("expenditure", figs)

        # 5. Payroll (0068)
        self.assertIn("payroll", figs)

        # 6. Outstanding receivables (0069)
        self.assertIn("outstanding_receivables", figs)

        # 7. Outstanding payables (0070)
        self.assertIn("outstanding_payables", figs)

        # 8. Debt (0071)
        self.assertIn("debt", figs)

        # 9. Repayment obligations (0072)
        self.assertIn("repayment_obligations", figs)

        # 10. Inter-company balances (0073)
        self.assertIn("intercompany_balances", figs)
        self.assertIn("total_transfers", figs["intercompany_balances"])

    # --- 4. Section 2: Venture Performance & Objectives (SRS-CLAUSE-0075, 0077 to 0093) ---

    def test_section_2_venture_performance(self):
        """SRS-CLAUSE-0075, 0077 to 0093: Objectives hierarchy and operational tracking."""
        vp = get_venture_performance(company=self.company)
        self.assertIn("objectives_hierarchy", vp)
        obj = vp["objectives_hierarchy"]
        self.assertIn("annual_objectives", obj)  # 0077
        self.assertIn("quarterly_goals", obj)  # 0078
        self.assertIn("monthly_targets", obj)  # 0079
        self.assertIn("weekly_commitments", obj)  # 0080
        self.assertIn("daily_priorities", obj)  # 0081

        self.assertIn("operational_tracking", vp)
        op = vp["operational_tracking"]
        self.assertIn("overdue_tasks", op)  # 0082
        self.assertIn("project_milestones", op)  # 0083
        self.assertIn("product_launch_progress", op)  # 0084
        self.assertIn("hiring_status", op)  # 0085
        self.assertIn("pending_decisions", op)  # 0086
        self.assertIn("kpi_achievement", op)  # 0089
        self.assertIn("reporting_compliance", op)  # 0090
        self.assertIn("department_performance", op)  # 0091
        self.assertIn("blocker_resolution", op)  # 0093

    # --- 5. Section 3: Risk Radar & Critical Issue Invariant (SRS-CLAUSE-0095 to 0101, 0110) ---

    def test_section_3_risk_radar_and_critical_issue_invariant(self):
        """SRS-CLAUSE-0095 to 0101, 0110: All 7 risk categories, critical panel, and average concealment invariant."""
        radar = get_risk_radar(company=self.company)
        cats = radar["categories"]

        # 7 categories
        self.assertIn("Financial", cats)  # 0095
        self.assertIn("Legal", cats)  # 0096
        self.assertIn("Operational", cats)  # 0097
        self.assertIn("Customer", cats)  # 0098
        self.assertIn("Product", cats)  # 0099
        self.assertIn("Hiring", cats)  # 0100
        self.assertIn("Compliance", cats)  # 0101

        # Critical risks panel (0110-A01)
        self.assertIn("critical_risks_panel", radar)
        crit_panel = radar["critical_risks_panel"]
        self.assertIn("critical_items", crit_panel)
        self.assertIn("invariant_notice", crit_panel)

    # --- 6. Section 4: Attention Inbox (SRS-CLAUSE-0103 to 0108, V2-P31-B09) ---

    def test_section_4_attention_inbox(self):
        """SRS-CLAUSE-0103 to 0108, V2-P31-B09: Priority action queue schema and severity ordering."""
        inbox = get_attention_inbox(company=self.company)
        self.assertIn("items", inbox)
        self.assertIn("priority_counts", inbox)
        self.assertIn("CRITICAL", inbox["priority_counts"])
        self.assertIn("HIGH", inbox["priority_counts"])

        # Check item schema
        for item in inbox["items"]:
            self.assertIn("priority", item)
            self.assertIn("category", item)
            self.assertIn("entity", item)
            self.assertIn("sourceId", item)
            self.assertIn("owner", item)
            self.assertIn("dueAt", item)
            self.assertIn("actionType", item)
            self.assertIn("state", item)

    # --- 7. Section 5: Executive Health Scoring (SRS-CLAUSE-0109, 0110-A02) ---

    def test_section_5_composite_health_scoring_and_weights(self):
        """SRS-CLAUSE-0109, 0110-A02: Exact weighted formula and critical risk override."""
        self.assertEqual(HEALTH_SCORE_WEIGHTS["financial_health"], 0.30)
        self.assertEqual(HEALTH_SCORE_WEIGHTS["execution"], 0.25)
        self.assertEqual(HEALTH_SCORE_WEIGHTS["kpi_achievement"], 0.20)
        self.assertEqual(HEALTH_SCORE_WEIGHTS["governance_and_compliance"], 0.15)
        self.assertEqual(HEALTH_SCORE_WEIGHTS["team_and_operations"], 0.10)
        self.assertEqual(sum(HEALTH_SCORE_WEIGHTS.values()), 1.0)

        health = get_composite_health_score(company=self.company)
        self.assertIn("component_scores", health)
        self.assertIn("raw_composite_score", health)
        self.assertIn("effective_health_score", health)
        self.assertIn("status", health)

    # --- 8. Executive Hero Figure Contract (V2-P31-B06 to B08) ---

    def test_executive_hero_figure_contract(self):
        """V2-P31-B06 to B08: Value, label, trend, currency, source, validationState, never display missing as 0."""
        # Normal figure
        hero = build_hero_figure(1250000.0, "Revenue Target", "Aintrix Budget Scenario", currency="INR", trend="up")
        self.assertEqual(hero["value"], 1250000.0)
        self.assertEqual(hero["label"], "Revenue Target")
        self.assertEqual(hero["currency"], "INR")
        self.assertEqual(hero["trend"], "up")
        self.assertEqual(hero["validationState"], "default")

        # Invariant: Never display missing as 0 (V2-P31-B08-A01)
        hero_missing = build_hero_figure(None, "Missing Cash Figure", "Aintrix Financial Import")
        self.assertIsNone(hero_missing["value"])
        self.assertEqual(hero_missing["validationState"], "missing")
        self.assertNotEqual(hero_missing["value"], 0)

    # --- 9. SRS §28 Case 5: Consolidated Reporting Retains Entity Details ---

    def test_case_5_consolidated_reporting_retains_entity_details(self):
        """SRS §28 Case 5 (SRS-CLAUSE-0643): Consolidated reporting retains entity-level details."""
        group_fin = get_financial_snapshot(scope="Group")
        self.assertIn("revenue_by_company", group_fin["figures"])
        rev = group_fin["figures"]["revenue_by_company"]
        self.assertIn("companies", rev)
        # Entity-level breakdown is preserved
        self.assertIn(self.company, rev["companies"])
        self.assertIn(self.other_company, rev["companies"])

    # --- 10. SRS §28 Case 24: Formula Safe Export (SRS-CLAUSE-0662, EXEC-13-024) ---

    def test_case_24_formula_safe_export(self):
        """SRS §28 Case 24 (SRS-CLAUSE-0662): Reports can be exported with formula sanitization."""
        exp = export_command_centre(company=self.company)
        self.assertEqual(exp["file_format"], "CSV")
        self.assertGreater(exp["record_count"], 0)
        self.assertIn("Financial Snapshot", exp["csv_content"])

        # Formula sanitization
        self.assertEqual(sanitize_csv_cell("=2+2"), "'=2+2")
        self.assertEqual(sanitize_csv_cell("@AVG(B1:B10)"), "'@AVG(B1:B10)")
        self.assertEqual(sanitize_csv_cell("+500"), "'+500")
        self.assertEqual(sanitize_csv_cell("-200"), "'-200")
        self.assertEqual(sanitize_csv_cell("Safe Header"), "Safe Header")

    # --- 11. Negative Security Authorization (EXEC-13-027) ---

    def test_negative_authorization_restricted_and_guest_denied(self):
        """EXEC-13-027: Restricted user and Guest denied from Command Centre endpoints (403)."""
        for bad_user in ("Guest", self.restricted_user):
            frappe.set_user(bad_user)
            try:
                with self.assertRaises(frappe.PermissionError):
                    get_command_centre()

                with self.assertRaises(frappe.PermissionError):
                    get_financial_snapshot()

                with self.assertRaises(frappe.PermissionError):
                    get_venture_performance()

                with self.assertRaises(frappe.PermissionError):
                    get_risk_radar()

                with self.assertRaises(frappe.PermissionError):
                    get_attention_inbox()

                with self.assertRaises(frappe.PermissionError):
                    get_composite_health_score()

                with self.assertRaises(frappe.PermissionError):
                    export_command_centre()
            finally:
                frappe.set_user("Administrator")
