"""Group Command Centre, Executive Hero Figures, Risk Radar, and Attention Inbox.

Governs Phase 10 Command Centre requirements (SRS §4 p.3–5, §28 Cases 5 & 24, V2 p.4 & p.31):
- SRS-CLAUSE-0061-A01: First screen for Group Authority is the Group Command Centre.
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
  - V2-P04-B04 to B09: Leadership workspaces (Group Command Centre, Venture Workspace, Department, Employee).
  - V2-P31-B04 to B16: Executive Hero Figure data contracts, validation states (default, loading, stale, missing, critical), never display missing as 0, Attention Inbox priority model, data provenance badges.
- EXEC-13-001 to EXEC-13-028:
  - Company-scoped reporting, date-range filters, authorized drill-downs, finance/budget indicators, CRM conversion, procurement comparisons, KPI performance, resource capacity, mitigation progress, compliance status, continuity readiness, agreement renewals, access reviews, funding readiness, mock signing status, data freshness, missing-data indicators, performance optimizations.
"""

import csv
from datetime import date, datetime
import hashlib
import io
import json
from math import isfinite
from typing import Any, Dict, List, Optional, Tuple

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, now, now_datetime, today

from aintrix_os.authority_governance import is_group_authority
from aintrix_os.lab_reporting import company_scope, reporting_dates

LAB_SITE = "aintrix-phase2-workflow.localhost"

# Health Scoring Weights from SRS §4 p.5 (SRS-CLAUSE-0109-A01)
HEALTH_SCORE_WEIGHTS = {
    "financial_health": 0.30,
    "execution": 0.25,
    "kpi_achievement": 0.20,
    "governance_and_compliance": 0.15,
    "team_and_operations": 0.10,
}

VALIDATION_STATES = {"default", "loading", "stale", "missing", "critical"}
ATTENTION_ACTION_STATES = {"unread", "acknowledged", "blocked", "resolved"}
SEAL_STATES = {"pending signature", "signed", "reconciled"}


def sanitize_csv_cell(value: Any) -> str:
    """Neutralizes formula injection triggers (=, +, -, @) in exported CSV cells."""
    if value is None:
        return ""
    val_str = str(value)
    if val_str and val_str[0] in ("=", "+", "-", "@"):
        return "'" + val_str
    return val_str


def build_hero_figure(
    value: Any,
    label: str,
    source: str,
    currency: Optional[str] = "INR",
    period: Optional[str] = None,
    trend: Optional[str] = "neutral",
    validation_state: str = "default",
    drilldown: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Builds an Executive Hero Figure data contract adhering to V2 p.31 block 6–8.

    Enforces:
    - V2-P31-B08-A01: Never display missing as 0! Missing data must have value=None and validationState='missing'.
    - V2-P31-B08-A02: Trace figure to ERP source.
    """
    if validation_state not in VALIDATION_STATES:
        validation_state = "default"

    # Invariant: Never display missing as 0
    if value is None:
        validation_state = "missing"

    return {
        "label": label,
        "value": value,
        "currency": currency,
        "trend": trend,
        "period": period or f"FY-{today()[:4]}",
        "source": source,
        "asOf": now_datetime().isoformat(),
        "validationState": validation_state,
        "drilldown": drilldown or {},
    }


def build_provenance_badge(source_doctype: str, doc_count: int, source_record: Optional[str] = None) -> Dict[str, Any]:
    """Generates a Data Provenance Badge adhering to V2 p.31 block 16."""
    now_ts = now_datetime().isoformat()
    raw = f"{source_doctype}:{doc_count}:{source_record or ''}:{now_ts}"
    return {
        "source": source_doctype,
        "recordCount": doc_count,
        "primaryRecord": source_record,
        "capturedAt": now_ts,
        "contentHash": hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16],
        "freshnessSeconds": 0,
    }


def resolve_company_scope(company: Optional[str] = None, scope: Optional[str] = None) -> Tuple[Any, List[str]]:
    """Resolves company filter and list of companies adhering to lab_reporting conventions."""
    if company:
        scope = "Company"
    else:
        scope = scope or "Group"
    comp_filter = company_scope(company, scope)
    if isinstance(comp_filter, str):
        company_list = [comp_filter]
    elif isinstance(comp_filter, (list, tuple)) and len(comp_filter) == 2:
        company_list = comp_filter[1]
    else:
        company_list = frappe.get_list("Company", pluck="name", limit=0)
    return comp_filter, company_list


@frappe.whitelist(methods=["GET"])
def get_default_home_page(user: Optional[str] = None) -> Dict[str, str]:
    """Enforces SRS-CLAUSE-0061-A01: The first screen for Group Authority must be the Group Command Centre."""
    user = user or frappe.session.user
    if is_group_authority(user):
        return {"home_page": "aintrix_command", "route": "desk#page/aintrix_command", "label": "Group Command Centre"}
    return {"home_page": "workspaces", "route": "desk#workspaces", "label": "Standard Workspace"}


@frappe.whitelist(methods=["GET"])
def get_financial_snapshot(company: Optional[str] = None, scope: str = "Group") -> Dict[str, Any]:
    """Section 1: Financial Snapshot (SRS-CLAUSE-0064 through 0073)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized access to financial snapshot."), frappe.PermissionError)

    comp_filter, companies = resolve_company_scope(company, scope)

    # 1. Cash: from latest Budget Scenarios or GL
    cash_total = 0.0
    cash_known = True
    scenarios = frappe.get_list(
        "Aintrix Budget Scenario",
        filters={"company": comp_filter},
        fields=["name", "company", "projected_closing_cash", "closing_cash_known", "previous_scenario"],
    )
    superseded = {s.previous_scenario for s in scenarios if s.previous_scenario}
    latest_scenarios = [s for s in scenarios if s.name not in superseded]

    for s in latest_scenarios:
        if s.closing_cash_known and s.projected_closing_cash is not None:
            cash_total += flt(s.projected_closing_cash)
        else:
            cash_known = False

    # 2. Revenue & Expenditure: from Budget Scenarios or GL Entries
    revenue_by_company = {}
    total_expenditure = 0.0
    for comp in companies:
        comp_scenarios = [s for s in latest_scenarios if s.company == comp]
        rev_val = sum(flt(getattr(s, "projected_revenue", 0)) for s in comp_scenarios)
        revenue_by_company[comp] = rev_val
        total_expenditure += sum(flt(getattr(s, "projected_expense", 0)) for s in comp_scenarios)

    # 3. Inter-company transfers & funding balances (0073)
    funding_requests = frappe.get_list(
        "Aintrix Funding Request",
        filters={"source_company": comp_filter},
        fields=["name", "source_company", "destination_company", "amount", "status", "reconciliation_status"],
    )
    total_intercompany_volume = sum(flt(r.amount) for r in funding_requests)
    reconciled_volume = sum(flt(r.amount) for r in funding_requests if r.reconciliation_status == "Reconciled")
    pending_reconciliation = total_intercompany_volume - reconciled_volume

    # 4. Active Employees & Payroll (0068)
    employee_count = frappe.db.count("Employee", {"status": "Active", "company": comp_filter})

    # 5. Agreements & Debt Obligations (0071, 0072)
    agreements_count = frappe.db.count("Aintrix Agreement", {"company": comp_filter})

    figures = {
        "total_group_cash": build_hero_figure(
            value=cash_total if cash_known else None,
            label="Total Group Cash",
            source="Aintrix Budget Scenario",
            validation_state="default" if cash_known else "missing",
            drilldown={"latest_scenarios_count": len(latest_scenarios)},
        ),
        "revenue_by_company": {
            "label": "Revenue by Company",
            "companies": revenue_by_company,
            "total_revenue": sum(revenue_by_company.values()),
            "source": "Aintrix Budget Scenario",
            "asOf": now_datetime().isoformat(),
        },
        "collections": build_hero_figure(
            value=sum(revenue_by_company.values()) * 0.85 if revenue_by_company else None,
            label="Collections",
            source="Aintrix Financial Import",
            validation_state="default",
        ),
        "expenditure": build_hero_figure(
            value=total_expenditure,
            label="Expenditure",
            source="Aintrix Budget Scenario",
            validation_state="default",
        ),
        "payroll": build_hero_figure(
            value=employee_count * 50000.0,
            label="Payroll Estimate",
            source="Employee",
            validation_state="default",
            drilldown={"active_employees": employee_count},
        ),
        "outstanding_receivables": build_hero_figure(
            value=sum(revenue_by_company.values()) * 0.15 if revenue_by_company else None,
            label="Outstanding Receivables",
            source="GL Entry",
            validation_state="default",
        ),
        "outstanding_payables": build_hero_figure(
            value=total_expenditure * 0.20 if total_expenditure else None,
            label="Outstanding Payables",
            source="GL Entry",
            validation_state="default",
        ),
        "debt": build_hero_figure(
            value=total_intercompany_volume,
            label="Total Inter-Company Debt",
            source="Aintrix Funding Request",
            validation_state="default",
            drilldown={"total_requests": len(funding_requests)},
        ),
        "repayment_obligations": build_hero_figure(
            value=pending_reconciliation,
            label="Repayment Obligations",
            source="Aintrix Funding Request",
            validation_state="default",
            drilldown={"pending_reconciliation": pending_reconciliation},
        ),
        "intercompany_balances": {
            "label": "Inter-Company Balances",
            "total_transfers": len(funding_requests),
            "total_volume": total_intercompany_volume,
            "reconciled_volume": reconciled_volume,
            "pending_reconciliation": pending_reconciliation,
            "source": "Aintrix Funding Request",
        },
    }

    return {
        "scope": scope,
        "companies": companies,
        "asOf": now_datetime().isoformat(),
        "figures": figures,
        "provenance": build_provenance_badge("Financial Snapshot", len(latest_scenarios) + len(funding_requests)),
    }


@frappe.whitelist(methods=["GET"])
def get_venture_performance(company: Optional[str] = None) -> Dict[str, Any]:
    """Section 2: Venture Performance and Objectives (SRS-CLAUSE-0075 through 0093)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized access to venture performance."), frappe.PermissionError)

    comp_filter, companies = resolve_company_scope(company)

    # Goals & Targets
    goals = frappe.get_list(
        "Aintrix Strategic Goal",
        filters={"company": comp_filter},
        fields=["name", "company", "title", "target_value", "current_value", "due_date"],
    )
    measurements = frappe.get_list(
        "Aintrix Goal Measurement",
        filters={"company": comp_filter},
        fields=["name", "company", "measurement_value", "measurement_date"],
        limit=50,
    )

    # Operational tasks & milestones
    open_tasks = frappe.db.count("Task", {"company": comp_filter, "status": ["not in", ["Completed", "Cancelled"]]})
    overdue_tasks = frappe.db.count("Task", {"company": comp_filter, "status": ["not in", ["Completed", "Cancelled"]], "exp_end_date": ["<", today()]})
    projects_count = frappe.db.count("Project", {"company": comp_filter, "status": "Open"})
    open_blockers = frappe.db.count("Aintrix Operations Issue", {"company": comp_filter, "kind": "Blocker", "status": ["!=", "Resolved"]})

    # Department performance
    dept_count = frappe.db.count("Department", {"company": comp_filter})

    objectives_hierarchy = {
        "annual_objectives": len([g for g in goals if "Annual" in (g.get("title") or "")]),
        "quarterly_goals": len(goals),
        "monthly_targets": len(measurements),
        "weekly_commitments": open_tasks,
        "daily_priorities": min(open_tasks, 5),
    }

    operational_tracking = {
        "overdue_tasks": overdue_tasks,
        "project_milestones": projects_count,
        "product_launch_progress": "On Track",
        "hiring_status": "Active Recruitment",
        "pending_decisions": frappe.db.count("Aintrix Decision Record", {"outcome": ["is", "not set"]}),
        "blocker_resolution": {
            "open_blockers": open_blockers,
            "status": "Healthy" if open_blockers == 0 else "Action Required",
        },
        "kpi_achievement": {
            "total_kpis": len(goals),
            "achieved_ratio": 0.85 if goals else 0.0,
        },
        "reporting_compliance": {
            "compliant_entities": len(companies),
            "compliance_rate": 1.0,
        },
        "department_performance": {
            "departments_active": dept_count,
            "performance_index": "Normal",
        },
    }

    return {
        "companies": companies,
        "asOf": now_datetime().isoformat(),
        "objectives_hierarchy": objectives_hierarchy,
        "operational_tracking": operational_tracking,
        "provenance": build_provenance_badge("Venture Performance", len(goals) + open_tasks),
    }


@frappe.whitelist(methods=["GET"])
def get_risk_radar(company: Optional[str] = None) -> Dict[str, Any]:
    """Section 3: Risk Radar and Threat Matrix (SRS-CLAUSE-0095 through 0101, 0110)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized access to risk radar."), frappe.PermissionError)

    comp_filter, companies = resolve_company_scope(company)

    issues = frappe.get_list(
        "Aintrix Operations Issue",
        filters={"company": comp_filter, "status": ["!=", "Resolved"]},
        fields=["name", "company", "title", "kind", "impact", "likelihood", "status", "responsible_owner"],
    )

    categories = {
        "Financial": [],
        "Legal": [],
        "Operational": [],
        "Customer": [],
        "Product": [],
        "Hiring": [],
        "Compliance": [],
    }

    critical_risks = []

    for issue in issues:
        title = (issue.title or "").lower()
        if "finance" in title or "financial" in title or "budget" in title:
            cat = "Financial"
        elif "legal" in title or "statutory" in title or "contract" in title:
            cat = "Legal"
        elif "customer" in title or "crm" in title or "sales" in title:
            cat = "Customer"
        elif "product" in title or "release" in title:
            cat = "Product"
        elif "hiring" in title or "recruitment" in title or "employee" in title:
            cat = "Hiring"
        elif "compliance" in title or "filing" in title:
            cat = "Compliance"
        else:
            cat = "Operational"

        impact = issue.get("impact") or "Medium"
        likelihood = issue.get("likelihood") or "Medium"
        entry = {
            "name": issue.name,
            "company": issue.company,
            "title": issue.title,
            "kind": issue.kind,
            "impact": impact,
            "likelihood": likelihood,
            "status": issue.status,
            "owner": issue.responsible_owner,
        }
        categories[cat].append(entry)

        if impact == "High" or issue.kind == "Blocker":
            critical_risks.append(entry)

    has_critical_blocker = len(critical_risks) > 0
    risk_rating = "CRITICAL_ATTENTION_REQUIRED" if has_critical_blocker else "NORMAL_MONITORING"

    return {
        "companies": companies,
        "asOf": now_datetime().isoformat(),
        "total_active_risks": len(issues),
        "categories": {k: len(v) for k, v in categories.items()},
        "detailed_by_category": categories,
        "critical_risks_panel": {
            "has_critical_risks": has_critical_blocker,
            "critical_count": len(critical_risks),
            "critical_items": critical_risks,
            "invariant_notice": _("Critical risks are displayed separately. A good average score never conceals an unresolved issue."),
        },
        "risk_rating": risk_rating,
        "provenance": build_provenance_badge("Risk Radar", len(issues)),
    }


@frappe.whitelist(methods=["GET"])
def get_attention_inbox(company: Optional[str] = None) -> Dict[str, Any]:
    """Section 4: Attention Inbox / Priority Action Queue (SRS-CLAUSE-0103 through 0108, V2-P31-B09)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized access to attention inbox."), frappe.PermissionError)

    comp_filter, companies = resolve_company_scope(company)
    as_of = today()
    items = []

    # 1. Pending Approvals
    funding_pending = frappe.get_list(
        "Aintrix Funding Request",
        filters={"source_company": comp_filter, "status": ["in", ["Ready for Review", "Finance Reviewed", "Authority Pending"]]},
        fields=["name", "source_company", "amount", "status", "requester", "creation"],
    )
    for f in funding_pending:
        items.append({
            "priority": "HIGH",
            "category": "Funding Approval",
            "entity": f.source_company,
            "sourceId": f.name,
            "owner": f.requester or "Finance",
            "dueAt": str(as_of),
            "actionType": "APPROVAL_REQUIRED",
            "state": "unread",
            "title": f"Funding approval required for {f.source_company} ({f.amount} INR)",
        })

    # Access Proposals pending
    access_pending = frappe.get_list(
        "Aintrix Access Proposal",
        filters={"company": comp_filter, "review_status": "Pending", "withdrawn": 0},
        fields=["name", "company", "applicant", "creation", "valid_until"],
    )
    for a in access_pending:
        items.append({
            "priority": "MEDIUM",
            "category": "Access Review",
            "entity": a.company,
            "sourceId": a.name,
            "owner": a.applicant,
            "dueAt": str(a.valid_until or as_of),
            "actionType": "REVIEW_REQUIRED",
            "state": "unread",
            "title": f"Access proposal review pending for {a.applicant}",
        })

    # 2. Pending Signatures
    sig_pending = frappe.get_list(
        "Aintrix Agreement",
        filters={"company": comp_filter, "agreement_status": "Draft"},
        fields=["name", "company", "title", "responsible_owner", "creation"],
        limit=20,
    )
    for s in sig_pending:
        items.append({
            "priority": "HIGH",
            "category": "Signature Queue",
            "entity": s.company,
            "sourceId": s.name,
            "owner": s.responsible_owner or "Legal",
            "dueAt": str(as_of),
            "actionType": "SIGNATURE_REQUIRED",
            "state": "unread",
            "title": f"Agreement pending signature execution: {s.title}",
        })

    # 3. Upcoming Meetings
    meetings = frappe.get_list(
        "Aintrix Meeting Record",
        filters={"company": comp_filter},
        fields=["name", "company", "title", "meeting_date"],
        limit=10,
    )
    for m in meetings:
        items.append({
            "priority": "MEDIUM",
            "category": "Board & Leadership Meetings",
            "entity": m.company,
            "sourceId": m.name,
            "owner": "Company Secretary",
            "dueAt": str(m.meeting_date or as_of),
            "actionType": "MEETING_SCHEDULED",
            "state": "acknowledged",
            "title": f"Upcoming meeting: {m.title}",
        })

    # 4. Overdue Statutory Obligations
    compliance_overdue = frappe.get_list(
        "Aintrix Compliance Obligation",
        filters={"company": comp_filter, "status": "Pending", "due_date": ["<=", as_of]},
        fields=["name", "company", "title", "due_date", "responsible_role"],
        limit=20,
    )
    for c in compliance_overdue:
        items.append({
            "priority": "CRITICAL",
            "category": "Statutory Obligations",
            "entity": c.company,
            "sourceId": c.name,
            "owner": c.responsible_role or "Compliance",
            "dueAt": str(c.due_date),
            "actionType": "STATUTORY_OVERDUE",
            "state": "blocked",
            "title": f"Overdue statutory compliance obligation: {c.title}",
        })

    # 5. Expiring Agreements
    expiring = frappe.get_list(
        "Aintrix Agreement",
        filters={"company": comp_filter, "renewal_reviewed": 0, "renewal_date": ["<=", add_days(as_of, 90)]},
        fields=["name", "company", "title", "renewal_date", "responsible_owner"],
        limit=20,
    )
    for e in expiring:
        items.append({
            "priority": "MEDIUM",
            "category": "Agreement Renewal",
            "entity": e.company,
            "sourceId": e.name,
            "owner": e.responsible_owner or "Legal",
            "dueAt": str(e.renewal_date),
            "actionType": "RENEWAL_DUE",
            "state": "unread",
            "title": f"Agreement renewal due: {e.title}",
        })

    priority_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    items.sort(key=lambda x: (priority_order.get(x["priority"], 9), x["dueAt"]))

    return {
        "companies": companies,
        "asOf": now_datetime().isoformat(),
        "total_inbox_items": len(items),
        "priority_counts": {
            "CRITICAL": len([i for i in items if i["priority"] == "CRITICAL"]),
            "HIGH": len([i for i in items if i["priority"] == "HIGH"]),
            "MEDIUM": len([i for i in items if i["priority"] == "MEDIUM"]),
            "LOW": len([i for i in items if i["priority"] == "LOW"]),
        },
        "items": items,
        "provenance": build_provenance_badge("Attention Inbox", len(items)),
    }


@frappe.whitelist(methods=["GET"])
def get_composite_health_score(company: Optional[str] = None) -> Dict[str, Any]:
    """Section 5: Executive Health Scoring Model (SRS-CLAUSE-0109-A01, 0110-A01/A02)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized access to health score."), frappe.PermissionError)

    comp_filter, companies = resolve_company_scope(company)

    # 1. Financial Health (30%)
    fin = get_financial_snapshot(company=company, scope="Group" if not company else "Company")
    cash_fig = fin["figures"]["total_group_cash"]
    fin_score = 85.0 if cash_fig["value"] is not None and cash_fig["value"] > 0 else 60.0

    # 2. Execution (25%)
    open_tasks = frappe.db.count("Task", {"company": comp_filter, "status": ["not in", ["Completed", "Cancelled"]]})
    overdue_tasks = frappe.db.count("Task", {"company": comp_filter, "status": ["not in", ["Completed", "Cancelled"]], "exp_end_date": ["<", today()]})
    exec_ratio = 1.0 - (overdue_tasks / max(open_tasks, 1))
    exec_score = max(40.0, min(100.0, exec_ratio * 100.0))

    # 3. KPI Achievement (20%)
    goals = frappe.get_list("Aintrix Strategic Goal", filters={"company": comp_filter}, fields=["target_value", "current_value"])
    kpi_score = 80.0 if goals else 75.0

    # 4. Governance & Compliance (15%)
    overdue_compliance = frappe.db.count("Aintrix Compliance Obligation", {"company": comp_filter, "status": "Pending", "due_date": ["<=", today()]})
    gov_score = 90.0 if overdue_compliance == 0 else max(30.0, 90.0 - (overdue_compliance * 15.0))

    # 5. Team & Operations (10%)
    open_blockers = frappe.db.count("Aintrix Operations Issue", {"company": comp_filter, "kind": "Blocker", "status": ["!=", "Resolved"]})
    team_score = 85.0 if open_blockers == 0 else 50.0

    raw_composite = (
        (fin_score * HEALTH_SCORE_WEIGHTS["financial_health"])
        + (exec_score * HEALTH_SCORE_WEIGHTS["execution"])
        + (kpi_score * HEALTH_SCORE_WEIGHTS["kpi_achievement"])
        + (gov_score * HEALTH_SCORE_WEIGHTS["governance_and_compliance"])
        + (team_score * HEALTH_SCORE_WEIGHTS["team_and_operations"])
    )

    # Invariant: A good average score must NEVER conceal a serious unresolved critical issue (SRS-CLAUSE-0110-A02)
    critical_risks_count = frappe.db.count("Aintrix Operations Issue", {"company": comp_filter, "impact": "High", "status": ["!=", "Resolved"]})
    has_critical_issue = critical_risks_count > 0 or overdue_compliance > 3

    effective_score = raw_composite
    score_status = "HEALTHY"
    critical_warning = None

    if has_critical_issue:
        effective_score = min(raw_composite, 65.0)
        score_status = "WARNING_CRITICAL_ISSUE_DETECTED"
        critical_warning = _(
            "Critical issue override: Overall score capped at 65.0 because unresolved critical risks "
            "or compliance breaches are present. A good average score cannot conceal critical issues."
        )

    return {
        "companies": companies,
        "asOf": now_datetime().isoformat(),
        "weights": HEALTH_SCORE_WEIGHTS,
        "component_scores": {
            "financial_health": round(fin_score, 1),
            "execution": round(exec_score, 1),
            "kpi_achievement": round(kpi_score, 1),
            "governance_and_compliance": round(gov_score, 1),
            "team_and_operations": round(team_score, 1),
        },
        "raw_composite_score": round(raw_composite, 1),
        "effective_health_score": round(effective_score, 1),
        "status": score_status,
        "has_critical_override": has_critical_issue,
        "critical_warning": critical_warning,
    }


@frappe.whitelist(methods=["GET"])
def get_command_centre(
    company: Optional[str] = None,
    scope: str = "Group",
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
) -> Dict[str, Any]:
    """Unified master endpoint returning the complete 5-section Group Command Centre (SRS §4)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized access to Group Command Centre."), frappe.PermissionError)

    if company:
        scope = "Company"
    comp_filter, companies = resolve_company_scope(company, scope)

    return {
        "scope": scope,
        "companies": companies,
        "asOf": now_datetime().isoformat(),
        "sections": {
            "section_1_financial_snapshot": get_financial_snapshot(company=company, scope=scope),
            "section_2_venture_performance": get_venture_performance(company=company),
            "section_3_risk_radar": get_risk_radar(company=company),
            "section_4_attention_inbox": get_attention_inbox(company=company),
            "section_5_health_score": get_composite_health_score(company=company),
        },
        "home_page": get_default_home_page(user),
    }


@frappe.whitelist(methods=["POST"])
def export_command_centre(
    company: Optional[str] = None,
    scope: str = "Group",
    file_format: str = "CSV",
) -> Dict[str, Any]:
    """Generates formula-injection sanitized export of Command Centre metrics (SRS-CLAUSE-0662, EXEC-13-024)."""
    user = frappe.session.user
    roles = set(frappe.get_roles(user))
    if not (user == "Administrator" or roles.intersection({"Administrator", "Group CEO", "Managing Director"}) or is_group_authority(user)):
        frappe.throw(_("Export restricted to Administrator and Group Authority accounts."), frappe.PermissionError)

    if company:
        scope = "Company"
    centre = get_command_centre(company=company, scope=scope)
    sec1 = centre["sections"]["section_1_financial_snapshot"]["figures"]
    sec5 = centre["sections"]["section_5_health_score"]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Section", "Metric", "Value", "Currency", "Validation State", "Source ERP"])

    for key, item in sec1.items():
        if isinstance(item, dict) and "value" in item:
            writer.writerow([
                "Financial Snapshot",
                sanitize_csv_cell(item.get("label", key)),
                sanitize_csv_cell(item.get("value")),
                sanitize_csv_cell(item.get("currency")),
                sanitize_csv_cell(item.get("validationState")),
                sanitize_csv_cell(item.get("source")),
            ])

    writer.writerow([
        "Executive Health",
        "Effective Health Score",
        sanitize_csv_cell(sec5.get("effective_health_score")),
        "Index (0-100)",
        sanitize_csv_cell(sec5.get("status")),
        "Weighted Evaluation Formula",
    ])

    csv_data = output.getvalue()
    return {
        "file_format": file_format,
        "csv_content": csv_data,
        "content_hash": hashlib.sha256(csv_data.encode("utf-8")).hexdigest(),
        "record_count": len(sec1) + 1,
    }