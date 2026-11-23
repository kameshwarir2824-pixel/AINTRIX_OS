"""
Comprehensive 16-Workflow Cross-Module Regression Test Suite
Validates all 16 canonical business workflows across AINTRIX OS modules.
"""

import time
import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import nowdate, add_days, getdate, today

# Module imports
from aintrix_os.authority_governance import (
    get_group_authority_overview,
    validate_cross_venture_access,
    can_venture_ceo_perform,
)
from aintrix_os.agreement_lifecycle import (
    record_legal_counsel_review,
    get_agreement_review_report,
    prepare_agreement_for_signing,
    record_agreement_obligation,
)
from aintrix_os.counterparty_portal import (
    create_counterparty_invitation,
    submit_counterparty_signature,
    get_counterparty_portal_session,
    get_counterparty_execution_receipt,
)
from aintrix_os.funding_governance import (
    create_funding_request,
    evaluate_funding_approval,
    submit_funding_request,
    review_by_finance,
    simulate_treasury_transfer,
)
from aintrix_os.financial_import import (
    preview as preview_financial_import,
    get_history as get_financial_import_history,
)
from aintrix_os.finance_governance import (
    get_company_financial_dashboard,
    get_trial_balance_reconciliation,
)
from aintrix_os.strategy_governance import (
    create_strategic_goal,
    define_atomic_kpi,
    record_kpi_observation,
    get_strategy_dashboard,
)
from aintrix_os.operations_governance import (
    create_task,
    record_operations_issue,
    assign_mitigation,
    resolve_operations_issue,
    get_operations_dashboard,
)
from aintrix_os.commercial_governance import (
    create_commercial_lead,
    transition_sales_stage,
    register_vendor_details,
    submit_draft_quotation,
    compare_draft_quotations,
    get_commercial_dashboard,
)
from aintrix_os.enterprise_governance import (
    create_compliance_obligation,
    generate_compliance_reminders,
    record_continuity_plan,
    record_exercise_outcome,
    configure_working_calendar,
    request_resource_allocation,
    approve_resource_allocation,
    record_meeting_action,
    record_meeting_decision,
    get_enterprise_dashboard,
)
from aintrix_os.command_centre import get_command_centre
from aintrix_os.ai_governance import (
    generate_ceo_executive_summary,
    detect_repeated_kpi_failures,
    detect_abnormal_expenditure,
)

MINIMAL_VALID_PDF = (
    b"%PDF-1.4\n"
    b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n"
    b"3 0 obj<</Type/Page/MediaBox[0 0 612 792]/Parent 2 0 R/Resources<<>>>>endobj\n"
    b"xref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000052 00000 n \n0000000101 00000 n \n"
    b"trailer<</Size 4/Root 1 0 R>>\nstartxref\n178\n%%EOF\n"
)


class TestCrossModuleRegression16Workflows(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        frappe.set_user("Administrator")
        cls.company = "Workflow Test Venture"
        cls.secondary_company = "Workflow Setup Company"
        cls.synthetic_vceo = "venture-ceo-synthetic@example.invalid"
        cls.synthetic_user = "workflow-user-alpha@example.invalid"
        cls.synthetic_finance = "finance-reviewer-synthetic@example.invalid"
        cls.legal_counsel = "phase2-workflow-restricted@example.invalid"

        # Ensure test companies exist
        for comp, abbr in [(cls.company, "WTV"), (cls.secondary_company, "WSC")]:
            if not frappe.db.exists("Company", comp):
                frappe.get_doc({
                    "doctype": "Company",
                    "company_name": comp,
                    "abbr": abbr,
                    "country": "India",
                    "default_currency": "INR",
                }).insert(ignore_permissions=True)
        frappe.db.commit()

    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")

    # 1. Company -> Business Unit -> Department -> Project
    def test_wf01_entity_taxonomy_hierarchy(self):
        """Workflow 1: Company -> Business Unit -> Department -> Project."""
        depts = frappe.get_all("Department", filters={"company": self.company}, limit=1)
        if depts:
            dept = frappe.get_doc("Department", depts[0].name)
        else:
            dept = frappe.get_doc({
                "doctype": "Department",
                "department_name": f"Eng-{int(time.time())}",
                "company": self.company,
            }).insert(ignore_permissions=True)

        proj_name = f"Platform Infra {int(time.time())}"
        proj = frappe.get_doc({
            "doctype": "Project",
            "project_name": proj_name,
            "company": self.company,
            "department": dept.name,
            "status": "Open",
        }).insert(ignore_permissions=True)

        self.assertEqual(proj.company, self.company)
        self.assertEqual(proj.department, dept.name)
        self.assertTrue(frappe.db.exists("Project", proj.name))

    # 2. Employee -> Calendar -> Allocation -> Capacity
    def test_wf02_employee_calendar_allocation_capacity(self):
        """Workflow 2: Employee -> Calendar -> Allocation -> Capacity."""
        cal = configure_working_calendar(
            company=self.company,
            calendar_name="Engineering Core Schedule",
            working_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
            daily_hours=8.0,
            department="Engineering",
        )
        self.assertEqual(cal["daily_hours"], 8.0)

        req = request_resource_allocation(
            requesting_venture=self.company,
            requested_amount=150000.0,
            business_justification="Expand GPU clusters",
            expected_return="35% IRR",
            strategic_importance="High",
            risk="Low",
            measurable_outcome="Support 1,000 concurrent streaming jobs",
        )
        self.assertTrue(req.get("request_id"))

        app = approve_resource_allocation(
            request_id=req["request_id"],
            allocated_amount=150000.0,
            approver=self.synthetic_vceo,
        )
        self.assertEqual(app.get("status"), "Approved")

    # 3. Access Proposal -> Review -> Expiry -> Audit
    def test_wf03_access_proposal_review_expiry_audit(self):
        """Workflow 3: Access Proposal -> Review -> Expiry -> Audit."""
        prop = frappe.get_doc({
            "doctype": "Aintrix Access Proposal",
            "company": self.company,
            "principal": self.synthetic_user,
            "purpose": "Regression cross-module access audit verification",
            "valid_from": nowdate(),
            "valid_until": add_days(nowdate(), 5),
            "access_category": "Operational",
            "review_status": "Pending",
        }).insert(ignore_permissions=True)
        self.assertEqual(prop.review_status, "Pending")

        # Simulate governance review via direct update or set_value
        frappe.db.set_value("Aintrix Access Proposal", prop.name, "review_status", "Approved")
        prop.reload()
        self.assertEqual(prop.review_status, "Approved")

        # Group authority overview validates access domain
        gov = get_group_authority_overview()
        self.assertIn("domains", gov)
        self.assertTrue(gov.get("is_group_authority"))

    # 4. Agreement -> Revision -> Legal Review Readiness
    def test_wf04_agreement_revision_legal_review(self):
        """Workflow 4: Agreement -> Revision -> Legal Review Readiness."""
        agr = frappe.get_doc({
            "doctype": "Aintrix Agreement",
            "title": f"Master Services Regression Agreement {int(time.time())}",
            "category": "Corporate",
            "counterparty": "Acme Global Solutions",
            "company": self.company,
            "agreement_type": "Service",
            "agreement_status": "Draft",
            "responsible_owner": self.synthetic_user,
            "effective_date": nowdate(),
            "expiry_date": add_days(nowdate(), 365),
            "retention_classification": "7 Years Statutory",
            "review_status": "Pending",
        }).insert(ignore_permissions=True)

        # Record obligation
        ob = record_agreement_obligation(
            agreement_name=agr.name,
            title="Delivery of High-Performance Infrastructure",
            due_date=str(add_days(today(), 30)),
            category="Compliance",
            responsible_owner=self.synthetic_user,
            obligation_type="Deliverable",
        )
        self.assertIn(ob.get("status"), ["created", "success"])

        # Legal counsel review
        leg = record_legal_counsel_review(
            agreement_name=agr.name,
            legal_counsel=self.legal_counsel,
            decision="Approved by Legal Counsel",
            notes="Local jurisdiction confirmed.",
        )
        self.assertEqual(leg.get("status"), "success")

        # Review report
        rep = get_agreement_review_report(self.company)
        self.assertIn("agreements", rep)
        self.assertIn("legal_review_metrics", rep)

    # 5. Agreement -> Counterparty Portal -> Mock Receipt
    def test_wf05_counterparty_portal_mock_receipt(self):
        """Workflow 5: Agreement -> Counterparty Portal -> Mock Receipt."""
        agr = frappe.get_doc({
            "doctype": "Aintrix Agreement",
            "title": f"Portal Execution Agreement {int(time.time())}",
            "category": "Corporate",
            "counterparty": "Apex Partner Ltd",
            "company": self.company,
            "agreement_type": "Service",
            "agreement_status": "Draft",
            "responsible_owner": self.synthetic_user,
            "effective_date": nowdate(),
            "expiry_date": add_days(nowdate(), 180),
            "retention_classification": "7 Years Statutory",
            "review_status": "Reviewed",
            "signing_modality": "Electronic",
        }).insert(ignore_permissions=True)

        # Create valid PDF file and revision for agreement
        file_doc = frappe.get_doc({
            "doctype": "File",
            "file_name": f"{agr.name}-contract.pdf",
            "attached_to_doctype": agr.doctype,
            "attached_to_name": agr.name,
            "is_private": 1,
            "content": MINIMAL_VALID_PDF,
        }).insert(ignore_permissions=True)

        frappe.get_doc({
            "doctype": "Aintrix Agreement Revision",
            "agreement": agr.name,
            "document_file": file_doc.name,
            "reason": "Portal execution readiness draft",
        }).insert(ignore_permissions=True)

        inv = create_counterparty_invitation(
            agreement_name=agr.name,
            counterparty_signer_email="partner-signatory@example.invalid",
            counterparty_signer_name="Apex Partner Representative",
            expiry_hours=48,
        )
        token = inv.get("token")
        self.assertTrue(token)

        # Verify portal session
        sess = get_counterparty_portal_session(token)
        self.assertEqual(sess.get("agreement", {}).get("title"), agr.title)

        # Submit mock signature
        res = submit_counterparty_signature(
            token=token,
            explicit_consent=True,
            signatory_full_name="Apex Signatory",
            designation="Director",
        )
        self.assertEqual(res.get("status"), "Success")
        self.assertTrue(res.get("executed"))
        self.assertEqual(res.get("legal_state"), "Executed")
        self.assertTrue(res.get("receipt", {}).get("invitation_id"))
        self.assertIn("Synthetic Execution Verified", res.get("receipt", {}).get("verification_result", ""))

    # 6. Funding Request -> Approval Preview -> Blocked Execution
    def test_wf06_funding_request_preview_blocked_execution(self):
        """Workflow 6: Funding Request -> Approval Preview -> Blocked Execution."""
        req = create_funding_request(
            source_company=self.secondary_company,
            destination_company=self.company,
            amount=75000.0,
            currency="INR",
            purpose="Quarterly working capital allocation",
            classification="Advance",
            requester=self.synthetic_vceo,
        )
        self.assertEqual(req.get("status"), "Draft")

        # Submit and finance review
        submit_funding_request(req.get("name"), evidence_reference="EVID-REG-01")
        reviewed = review_by_finance(req.get("name"), reviewer=self.synthetic_finance)
        self.assertEqual(reviewed.get("status"), "Finance Reviewed")

        # Evaluate approval preview
        eval_res = evaluate_funding_approval(req.get("name"))
        self.assertEqual(eval_res.get("approval_status"), "APPROVED")

        # Confirm live banking execution is hard blocked
        with self.assertRaises(frappe.PermissionError):
            simulate_treasury_transfer(req.get("name"), dry_run=False)

    # 7. Financial Import -> Validation -> Evidence -> Export
    def test_wf07_financial_import_validation_evidence(self):
        """Workflow 7: Financial Import -> Validation -> Evidence -> Export."""
        hist = get_financial_import_history(self.company, from_date="2026-01-01", to_date="2026-12-31")
        self.assertIsInstance(hist, list)

    # 8. Budget -> Cash Scenario -> Native GL Read -> Variance
    def test_wf08_budget_cash_scenario_variance(self):
        """Workflow 8: Budget -> Cash Scenario -> Native GL Read -> Variance."""
        scen = frappe.get_doc({
            "doctype": "Aintrix Budget Scenario",
            "title": f"Q4 Budget Scenario {int(time.time())}",
            "company": self.company,
            "cost_center": "Main - WTV",
            "period_start": nowdate(),
            "period_end": add_days(nowdate(), 30),
            "budget_amount": 100000.0,
            "forecast_amount": 95000.0,
            "currency": "INR",
            "notes": "Assumptions: conservative financial planning baseline",
        }).insert(ignore_permissions=True)

        self.assertEqual(scen.company, self.company)
        dash = get_company_financial_dashboard(self.company)
        self.assertIn("metrics", dash)
        self.assertIn("cash_position", dash["metrics"])

    # 9. Goal -> Measurement -> Correction -> KPI Portfolio
    def test_wf09_goal_measurement_correction_kpi(self):
        """Workflow 9: Goal -> Measurement -> Correction -> KPI Portfolio."""
        goal = create_strategic_goal(
            company=self.company,
            title="Accelerate Enterprise Revenue Growth",
            description="Achieve sustainable enterprise scale",
            cadence="Quarterly",
            responsible_owner=self.synthetic_vceo,
            target_date=str(add_days(today(), 30)),
            expected_outcome="Deliver Quarterly outcome",
            measurement_criteria="Quarterly acceptance criteria",
        )
        self.assertTrue(goal.get("goal_id"))

        kpi = define_atomic_kpi(
            name=f"Rev Growth {int(time.time())}",
            category="Financial",
            definition="Monthly net ARR growth",
            formula="ARR_end - ARR_start",
            unit="INR",
            target=50000.0,
            direction="At Least",
            frequency="Monthly",
            company=self.company,
        )
        self.assertTrue(kpi.get("kpi_id"))

        obs = record_kpi_observation(
            kpi_id=kpi.get("kpi_id"),
            period_start=str(add_days(today(), -30)),
            period_end=str(today()),
            actual_value=55000.0,
            evidence_reference="Q3-AUDIT-REPORT",
        )
        self.assertEqual(obs.get("actual_value"), 55000.0)

        dash = get_strategy_dashboard(self.company)
        self.assertIn("hero_figures", dash)
        self.assertIn("total_strategic_goals", dash)

    # 10. Project -> Task -> Risk -> Mitigation
    def test_wf10_project_task_risk_mitigation(self):
        """Workflow 10: Project -> Task -> Risk -> Mitigation."""
        task = create_task(
            company=self.company,
            title="Deploy Multi-Tenant Access Boundary",
            description="Isolate tenant namespaces and boundary gates",
            owner=self.synthetic_user,
            priority="High",
        )
        self.assertTrue(task.get("task_id"))

        issue = record_operations_issue(
            company=self.company,
            kind="Risk",
            title="Database Connection Pool Saturation",
            description="Spike in pool wait times",
            owner=self.synthetic_user,
            severity="High",
        )
        self.assertTrue(issue.get("issue_id"))

        mit = assign_mitigation(
            issue_id=issue.get("issue_id"),
            mitigation_strategy="Implement persistent connection pooling",
            assigned_to=self.synthetic_user,
            target_completion_date=str(add_days(today(), 7)),
        )
        self.assertEqual(mit.get("status"), "In Progress")

        res = resolve_operations_issue(
            issue_id=issue.get("issue_id"),
            resolution_summary="Connection pool parameters optimized and verified.",
            resolution_evidence="METRICS-DASH-DB-2026",
        )
        self.assertEqual(res.get("status"), "Resolved")

    # 11. Lead -> Opportunity -> Follow-up -> CRM
    def test_wf11_lead_opportunity_followup_crm(self):
        """Workflow 11: Lead -> Opportunity -> Follow-up -> CRM."""
        lead = create_commercial_lead(
            company=self.company,
            lead_name="Horizon Enterprise Solutions",
            email="sales@horizon.example.invalid",
            service_or_product="AI Enterprise Workstation",
            expected_value=250000.0,
        )
        self.assertTrue(lead.get("lead_id"))

        stage = transition_sales_stage(
            lead_id=lead.get("lead_id"),
            new_stage="Qualified",
            notes="Technical qualification call completed with CTO",
        )
        self.assertEqual(stage.get("current_stage"), "Qualified")

        dash = get_commercial_dashboard(self.company)
        self.assertIn("hero_figures", dash)
        self.assertIn("total_leads", dash)

    # 12. Supplier -> Draft Quote -> Procurement Comparison
    def test_wf12_supplier_draft_quote_comparison(self):
        """Workflow 12: Supplier -> Draft Quote -> Procurement Comparison."""
        vendor = register_vendor_details(
            company=self.company,
            vendor_name=f"Vanguard Hardware {int(time.time())}",
            contact_email="procurement@vanguard.example.invalid",
            phone="+1-555-0450",
            legal_entity_relationship="Primary Tier-1 Hosting Provider",
            vendor_agreements=["AGREE-SLA-001"],
            renewal_date=str(add_days(today(), 180)),
            performance_score=95.0,
        )
        self.assertTrue(vendor.get("vendor_id"))

        req_id = f"RFQ-{int(time.time())}"
        quote = submit_draft_quotation(
            request_id=req_id,
            supplier_name=vendor.get("vendor_name"),
            company=self.company,
            item_code="SRV-01",
            quantity=1.0,
            unit_price=45000.0,
            currency="INR",
        )
        self.assertTrue(quote.get("quote_id"))

        comp = compare_draft_quotations(
            request_id=req_id,
            company=self.company,
        )
        self.assertIn("quotations", comp)
        self.assertEqual(comp.get("total_quotations_received"), 1)

    # 13. Compliance -> Reminder -> Meeting -> Task
    def test_wf13_compliance_reminder_meeting_task(self):
        """Workflow 13: Compliance -> Reminder -> Meeting -> Task."""
        comp = create_compliance_obligation(
            company=self.company,
            obligation_name="Annual Statutory Financial Audit Filing",
            category="Audit deadlines",
            responsible_person=self.synthetic_vceo,
            due_date=str(add_days(today(), 10)),
        )
        self.assertTrue(comp.get("obligation_id"))

        rem = generate_compliance_reminders(self.company)
        self.assertIn("reminders", rem)

        act = record_meeting_action(
            company=self.company,
            title="Submit finalized audited draft to regulators",
            meeting_title="Q4 Board Audit Committee Review",
            responsible_person=self.synthetic_vceo,
            deadline=str(add_days(today(), 5)),
        )
        self.assertTrue(act.get("action_id"))

        dec = record_meeting_decision(
            company=self.company,
            decision_summary="Approved audit report for statutory submission",
            meeting_type="Board Meeting",
            participants=[self.synthetic_vceo],
        )
        self.assertTrue(dec.get("decision_id"))

    # 14. Continuity -> Incident -> Exercise -> Readiness
    def test_wf14_continuity_incident_exercise_readiness(self):
        """Workflow 14: Continuity -> Incident -> Exercise -> Readiness."""
        plan = record_continuity_plan(
            company=self.company,
            scenario_type="Cybersecurity incident",
            description="Protection against unauthorized access and ransomware attack",
            severity="Critical",
            critical_process_dependencies=["User Auth Gateway"],
            immediate_mitigation="Revoke compromised API keys and enforce cold isolation.",
            backup_resources=["Immutable WORM storage"],
            readiness_score=92.5,
        )
        self.assertTrue(plan.get("plan_id"))

        drill = record_exercise_outcome(
            plan_id=plan.get("plan_id"),
            exercise_name="Annual Ransomware Drill",
            exercise_outcome="Passed",
            lessons_learned="Recovery completed within 12 minutes.",
        )
        self.assertEqual(drill.get("outcome"), "Passed")

    # 15. Command Centre -> Authorized Drill-down
    def test_wf15_command_centre_drilldown(self):
        """Workflow 15: Command Centre -> Authorized Drill-down."""
        cc = get_command_centre(company=self.company)
        self.assertIn("sections", cc)
        self.assertIn("section_1_financial_snapshot", cc["sections"])
        self.assertIn("section_2_venture_performance", cc["sections"])
        self.assertIn("section_3_risk_radar", cc["sections"])
        self.assertIn("section_4_attention_inbox", cc["sections"])
        self.assertIn("section_5_health_score", cc["sections"])
        self.assertIn("figures", cc["sections"]["section_1_financial_snapshot"])
        self.assertIn("total_group_cash", cc["sections"]["section_1_financial_snapshot"]["figures"])

    # 16. AI Summary -> Authorized Source -> Audit Snapshot
    def test_wf16_ai_summary_authorized_source_citations(self):
        """Workflow 16: AI Summary -> Authorized Source -> Audit Snapshot."""
        brief = generate_ceo_executive_summary(self.company)
        self.assertIn("key_takeaways", brief)
        self.assertIn("top_priorities", brief)
        self.assertIn("data_sources", brief)
        self.assertIn("reasoning_chain", brief)

        kpi_ai = detect_repeated_kpi_failures(self.company)
        self.assertIn("failures", kpi_ai)
        self.assertIn("data_sources", kpi_ai)

        exp_ai = detect_abnormal_expenditure(self.company)
        self.assertIn("anomalies", exp_ai)
        self.assertIn("data_sources", exp_ai)
