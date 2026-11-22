"""Integration tests for Group Authority Visibility, Dual Approval, Venture CEO Scopes, and Cross-Venture Isolation.

Verifies:
- SRS §3.1: Exactly two privileged roles: Group CEO and Managing Director (SRS-CLAUSE-0021, 0022).
- SRS §3.1: Group visibility across all 13 operational and governance domains (SRS-CLAUSE-0023 through 0035).
- SRS §3.1: High-value dual-approval requirement and approver identity preservation (SRS-CLAUSE-0036, 0037).
- SRS §3.2: Venture CEO 11 operational capabilities within assigned venture (SRS-CLAUSE-0040 through 0050).
- SRS §28 Case 3: Venture CEOs cannot access other ventures' restricted data (SRS-CLAUSE-0641-A01/A02).
- SRS §28 Case 23: Sensitive information is restricted by role (SRS-CLAUSE-0661-A01/A02).
- SRS §28 Case 25: Developer maintenance actions are logged (SRS-CLAUSE-0663-A01/A02).
"""

import json
import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.authority_governance import (
    GROUP_AUTHORITY_ROLES,
    GROUP_VISIBILITY_DOMAINS,
    HIGH_VALUE_TRANSACTION_THRESHOLD,
    VENTURE_CEO_CAPABILITIES,
    can_venture_ceo_perform,
    evaluate_dual_approval_requirement,
    filter_sensitive_data_for_role,
    get_group_authority_overview,
    is_group_authority,
    log_developer_maintenance_action,
    process_governed_transaction_approval,
    validate_cross_venture_access,
)

class TestAintrixAuthorityGovernance(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        self.company = "Workflow Setup Company"
        self.other_company = "Workflow Test Venture"

        # Ensure base companies exist
        if not frappe.db.exists("Company", self.company):
            frappe.get_doc(
                doctype="Company",
                company_name=self.company,
                abbr="WSC",
                country="India",
                default_currency="INR",
            ).insert()

        if not frappe.db.exists("Company", self.other_company):
            frappe.get_doc(
                doctype="Company",
                company_name=self.other_company,
                abbr="WTV",
                country="India",
                default_currency="INR",
            ).insert()

        # Seed synthetic Group Authority users
        self.ceo_user = "group-ceo-synthetic@example.invalid"
        self.md_user = "managing-director-synthetic@example.invalid"
        self.vceo_user = "venture-ceo-synthetic@example.invalid"
        self.dev_user = "developer-synthetic@example.invalid"

        self._ensure_synthetic_user(self.ceo_user, "Group CEO", "Synthetic")
        self._ensure_synthetic_user(self.md_user, "Managing Director", "Synthetic")
        self._ensure_synthetic_user(self.vceo_user, "Venture CEO", "Synthetic")
        self._ensure_synthetic_user(self.dev_user, "Developer", "Synthetic")

    def _ensure_synthetic_user(self, email, first_name, last_name):
        if not frappe.db.exists("User", email):
            frappe.get_doc(
                doctype="User",
                email=email,
                first_name=first_name,
                last_name=last_name,
                user_type="System User",
                send_welcome_email=0,
            ).insert()

    # --- SRS-CLAUSE-0021 & 0022: Exactly Two Privileged Accounts ---

    def test_group_authority_roles_definition(self):
        """SRS-CLAUSE-0021-A01, 0022-A01: Group CEO and Managing Director constitute Group Authority."""
        self.assertEqual(len(GROUP_AUTHORITY_ROLES), 2)
        self.assertIn("Group CEO", GROUP_AUTHORITY_ROLES)
        self.assertIn("Managing Director", GROUP_AUTHORITY_ROLES)

    # --- SRS-CLAUSE-0023 through 0035: Group Visibility Across All 13 Domains ---

    def test_group_authority_visibility_across_all_13_domains(self):
        """SRS-CLAUSE-0023 through 0035: Group Authority visibility across all 13 domains."""
        self.assertEqual(len(GROUP_VISIBILITY_DOMAINS), 13)

        domains_by_clause = {d["clause"]: d for d in GROUP_VISIBILITY_DOMAINS}

        # 1. All legal entities (SRS-CLAUSE-0023)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0023"]["name"], "All legal entities")
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0023"]["doctype"], "Company")

        # 2. Consolidated and entity-level financial reports (SRS-CLAUSE-0024)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0024"]["name"], "Consolidated and entity-level financial reports")

        # 3. Venture performance (SRS-CLAUSE-0025)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0025"]["name"], "Venture performance")

        # 4. CEO reporting (SRS-CLAUSE-0026)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0026"]["name"], "CEO reporting")

        # 5. KPIs (SRS-CLAUSE-0027)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0027"]["name"], "KPIs")

        # 6. Budgets (SRS-CLAUSE-0028)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0028"]["name"], "Budgets")

        # 7. Debts and repayments (SRS-CLAUSE-0029)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0029"]["name"], "Debts and repayments")

        # 8. Agreements (SRS-CLAUSE-0030)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0030"]["name"], "Agreements")

        # 9. Approvals (SRS-CLAUSE-0031)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0031"]["name"], "Approvals")

        # 10. Projects (SRS-CLAUSE-0032)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0032"]["name"], "Projects")

        # 11. Risks and blockers (SRS-CLAUSE-0033)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0033"]["name"], "Risks and blockers")

        # 12. Meetings and decisions (SRS-CLAUSE-0034)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0034"]["name"], "Meetings and decisions")

        # 13. Audit records (SRS-CLAUSE-0035)
        self.assertEqual(domains_by_clause["SRS-CLAUSE-0035"]["name"], "Audit records")

        # Test overview API retrieval
        overview = get_group_authority_overview()
        self.assertEqual(overview["total_domains"], 13)
        self.assertEqual(len(overview["domains"]), 13)
        self.assertTrue(all(d["accessible"] for d in overview["domains"]))

        # Non-privileged user denial (403)
        frappe.set_user(self.vceo_user)
        try:
            with self.assertRaises(frappe.PermissionError):
                get_group_authority_overview()
        finally:
            frappe.set_user("Administrator")

    # --- SRS-CLAUSE-0036 & 0037: High-Value Dual Approval & Preserved Identity ---

    def test_high_value_transaction_dual_approval_and_preserved_identity(self):
        """SRS-CLAUSE-0036, 0037: High-value dual approval and immutable approver identity."""
        # 1. Evaluation check
        low_val = evaluate_dual_approval_requirement(100000.0)
        self.assertFalse(low_val["dual_approval_required"])

        high_val = evaluate_dual_approval_requirement(750000.0)
        self.assertTrue(high_val["dual_approval_required"])
        self.assertEqual(high_val["threshold"], HIGH_VALUE_TRANSACTION_THRESHOLD)

        # 2. Standard transaction approval (single approval suffices)
        res_standard = process_governed_transaction_approval(
            transaction_id="TX-STD-001",
            transaction_type="Operational Expense",
            amount=50000.0,
            primary_approver="Administrator",
            notes="Standard operational software license",
        )
        self.assertEqual(res_standard["status"], "APPROVED")
        self.assertFalse(res_standard["dual_approval_required"])
        self.assertIsNotNone(res_standard["primary_hash"])
        self.assertIsNotNone(res_standard["decision_record"])

        # 3. High-value transaction without secondary approver (Pending Second Approval)
        res_pending = process_governed_transaction_approval(
            transaction_id="TX-HV-001",
            transaction_type="Capital Expenditure",
            amount=1000000.0,
            primary_approver="Administrator",
            notes="Server hardware refresh",
        )
        self.assertEqual(res_pending["status"], "PENDING_SECOND_APPROVAL")
        self.assertTrue(res_pending["dual_approval_required"])
        self.assertIsNotNone(res_pending["primary_hash"])

        # 4. High-value transaction self-co-approval prohibited
        with self.assertRaises(frappe.ValidationError):
            process_governed_transaction_approval(
                transaction_id="TX-HV-002",
                transaction_type="Capital Expenditure",
                amount=1000000.0,
                primary_approver="Administrator",
                secondary_approver="Administrator",
            )

        # 5. Dual approval with distinct Group Authority approvers
        res_dual = process_governed_transaction_approval(
            transaction_id="TX-HV-003",
            transaction_type="Capital Expenditure",
            amount=1200000.0,
            primary_approver=self.ceo_user,
            secondary_approver=self.md_user,
            notes="Jointly approved high-value infrastructure investment",
        )
        self.assertEqual(res_dual["status"], "APPROVED")
        self.assertTrue(res_dual["dual_approval_required"])
        self.assertEqual(res_dual["primary_approver"], self.ceo_user)
        self.assertEqual(res_dual["secondary_approver"], self.md_user)
        self.assertIsNotNone(res_dual["primary_hash"])
        self.assertIsNotNone(res_dual["secondary_hash"])
        self.assertIsNotNone(res_dual["decision_record"])

    # --- SRS-CLAUSE-0040 through 0050: Venture CEO 11 Operational Powers ---

    def test_venture_ceo_11_operational_capabilities(self):
        """SRS-CLAUSE-0040 through 0050: All 11 Venture CEO capabilities."""
        self.assertEqual(len(VENTURE_CEO_CAPABILITIES), 11)

        expected_capabilities = [
            ("manage_operations", "SRS-CLAUSE-0040", "Manage operations"),
            ("submit_reports", "SRS-CLAUSE-0041", "Submit reports"),
            ("manage_kpis", "SRS-CLAUSE-0042", "Manage KPIs"),
            ("assign_tasks", "SRS-CLAUSE-0043", "Assign tasks"),
            ("request_budgets_and_funding", "SRS-CLAUSE-0044", "Request budgets and funding"),
            ("manage_projects", "SRS-CLAUSE-0045", "Manage projects"),
            ("submit_expenses", "SRS-CLAUSE-0046", "Submit expenses"),
            ("manage_authorised_employees", "SRS-CLAUSE-0047", "Manage authorised employees"),
            ("raise_risks_and_blockers", "SRS-CLAUSE-0048", "Raise risks and blockers"),
            ("prepare_agreements", "SRS-CLAUSE-0049", "Prepare agreements"),
            ("review_venture_performance", "SRS-CLAUSE-0050", "Review venture performance"),
        ]

        for cap_key, clause, label in expected_capabilities:
            self.assertIn(cap_key, VENTURE_CEO_CAPABILITIES)
            self.assertEqual(VENTURE_CEO_CAPABILITIES[cap_key]["clause"], clause)
            self.assertEqual(VENTURE_CEO_CAPABILITIES[cap_key]["label"], label)

            # Validated inside assigned venture
            self.assertTrue(can_venture_ceo_perform(self.vceo_user, cap_key, self.company, self.company))

        # Unknown capability denied
        with self.assertRaises(frappe.PermissionError):
            can_venture_ceo_perform(self.vceo_user, "unauthorized_arbitrary_action", self.company)

    # --- SRS-CLAUSE-0641: Case 3 Cross-Venture Isolation ---

    def test_case_3_venture_ceo_cross_venture_isolation(self):
        """SRS §28 Case 3 (SRS-CLAUSE-0641): Venture CEOs cannot access other ventures' restricted data."""
        # Allowed within assigned venture
        self.assertTrue(validate_cross_venture_access(self.vceo_user, self.company, self.company))

        # Denied across venture boundary
        with self.assertRaises(frappe.PermissionError):
            validate_cross_venture_access(self.vceo_user, self.company, self.other_company)

        # Denied when attempting capability on other venture
        with self.assertRaises(frappe.PermissionError):
            can_venture_ceo_perform(self.vceo_user, "manage_operations", self.company, self.other_company)

    # --- SRS-CLAUSE-0661: Case 23 Sensitive Information Restricted by Role ---

    def test_case_23_sensitive_information_restricted_by_role(self):
        """SRS §28 Case 23 (SRS-CLAUSE-0661): Sensitive information is restricted by role."""
        raw_data = {
            "entity_code": "WSC",
            "company": self.company,
            "pan": "ABCDE1234F",
            "cin": "U72900KA2024PTC123456",
            "bank_accounts_reference": "HDFC Bank ending in 9876",
        }

        # Privileged admin gets unredacted data
        admin_data = filter_sensitive_data_for_role("Aintrix Entity Profile", raw_data, user="Administrator")
        self.assertEqual(admin_data["pan"], "ABCDE1234F")
        self.assertEqual(admin_data["bank_accounts_reference"], "HDFC Bank ending in 9876")

        # Non-privileged user gets redacted sensitive data
        restricted_data = filter_sensitive_data_for_role("Aintrix Entity Profile", raw_data, user=self.vceo_user)
        self.assertEqual(restricted_data["pan"], "[REDACTED - SENSITIVE DATA RESTRICTED BY ROLE]")
        self.assertEqual(restricted_data["bank_accounts_reference"], "[REDACTED - SENSITIVE DATA RESTRICTED BY ROLE]")

    # --- SRS-CLAUSE-0663: Case 25 Developer Maintenance Actions are Logged ---

    def test_case_25_developer_maintenance_actions_are_logged(self):
        """SRS §28 Case 25 (SRS-CLAUSE-0663): Developer maintenance actions are logged."""
        frappe.set_user(self.dev_user)
        try:
            res = log_developer_maintenance_action(
                action_type="Database Schema Sync",
                target_doctype="Aintrix Entity Profile",
                target_docname="WSC",
                details={"fields_migrated": ["pan", "cin", "gstin"], "mode": "maintenance"},
            )
            self.assertEqual(res["status"], "LOGGED")
            self.assertEqual(res["user"], self.dev_user)
            self.assertEqual(res["action_type"], "Database Schema Sync")

            # Verify persistent log in database
            self.assertTrue(frappe.db.exists("Error Log", res["log_id"]))
            logged_error = frappe.db.get_value("Error Log", res["log_id"], "error")
            self.assertIn("Database Schema Sync", logged_error)
            self.assertIn(self.dev_user, logged_error)
        finally:
            frappe.set_user("Administrator")
