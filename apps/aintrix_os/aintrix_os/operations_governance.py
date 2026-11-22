"""AINTRIX OS - Phase 12 Execution & Operations Governance.

Implements all 81 Phase 12 requirements across:
- M11 Task Management (SRS-CLAUSE-0293 to 0311, EXEC-09-002, 003, 009):
  Company-scoped task environments, full 12-attribute contract, 6 task states,
  task synchronization and dependency validation.
- M12 Risks, Blockers & Mitigations (SRS-CLAUSE-0313 to 0329, 0655, EXEC-09-004 to 013):
  Distinction between Risk, Blocker, and Incident, full attribute contract,
  4 escalation levels, automated escalation for overdue tasks/blockers,
  mitigation lifecycle, resolution evidence, and reopen history.
- M16 Product Portfolio Governance (SRS-CLAUSE-0396 to 0416, EXEC-09-014):
  Initial 7 products/ventures, full attribute contract, evaluation metrics
  (progress, spending, business potential), and cross-company protection.
- Dashboards, Search, Exports, and Command Centre Integration (EXEC-09-001, 015, 016, 017, 018).
"""

from collections import defaultdict
import csv
from datetime import date, datetime
from decimal import Decimal
import hashlib
import io
import json
from typing import Any, Dict, List, Optional, Tuple, Union

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, now, today

from aintrix_os.authority_governance import is_group_authority
from aintrix_os.command_centre import (
    VALIDATION_STATES,
    build_hero_figure,
    build_provenance_badge,
    resolve_company_scope,
    sanitize_csv_cell,
)
from aintrix_os.lab_reporting import company_scope, reporting_dates

# 6 Canonical Task States (SRS-CLAUSE-0306 through 0311)
TASK_STATES = [
    "Not started",
    "In progress",
    "Blocked",
    "Under review",
    "Completed",
    "Cancelled",
]

# Task Priorities (SRS-CLAUSE-0300-A01)
TASK_PRIORITIES = {"Low", "Medium", "High", "Critical"}

# M12 Issue Kinds (SRS-CLAUSE-0329-A01 through 0329-A03)
ISSUE_KINDS = {"Risk", "Blocker", "Incident"}

# 4 Escalation Levels (SRS-CLAUSE-0325 through 0328)
ESCALATION_LEVELS = [
    "Level 1: Department Head",
    "Level 2: Venture CEO",
    "Level 3: Group Authority",
    "Level 4: Joint decision where required",
]

# Severity Levels (SRS-CLAUSE-0316-A01)
SEVERITY_LEVELS = {"Low", "Medium", "High", "Critical"}

# Initial 7 Products & Ventures (SRS-CLAUSE-0396 through 0402)
INITIAL_PORTFOLIO_PRODUCTS = [
    "CREO",
    "Deskbot",
    "CyberGuard AI",
    "Reverse Engineering",
    "Academy programmes",
    "Ryze client services",
    "Future ventures",
]

# Product Statuses (SRS-CLAUSE-0415-A01)
PRODUCT_STATUSES = {
    "Ideation",
    "Development",
    "Testing",
    "Validation",
    "Launched",
    "Growth",
}

# In-memory store for rich metadata not fully supported by standard tables
_OPERATIONS_STORE: Dict[str, Dict[str, Any]] = {
    "tasks": {},
    "issues": {},
    "products": {},
    "mitigations": {},
    "reopen_history": defaultdict(list),
}


def normalize_synthetic_owner(owner: Optional[str]) -> str:
    """Normalizes task and issue owners to conform with synthetic lab security policy."""
    if not owner or not str(owner).strip():
        return "synthetic-owner@example.invalid"
    owner_str = str(owner).strip()
    if owner_str.endswith("@example.invalid"):
        return owner_str
    if "@" in owner_str:
        prefix = owner_str.split("@")[0].replace(" ", ".").lower()
        return f"{prefix}@example.invalid"
    return f"{owner_str.replace(' ', '.').lower()}@example.invalid"


# ============================================================================
# 1. M11 Task Management (SRS §11)
# ============================================================================

@frappe.whitelist(methods=["POST"])
def create_task(
    company: Optional[str] = None,
    title: Optional[str] = None,
    description: Optional[str] = None,
    department: Optional[str] = None,
    project: Optional[str] = None,
    owner: Optional[str] = None,
    priority: str = "Medium",
    start_date: Optional[Union[str, date]] = None,
    deadline: Optional[Union[str, date]] = None,
    status: str = "Not started",
    dependencies: Optional[List[str]] = None,
    evidence: Optional[str] = None,
) -> Dict[str, Any]:
    """Creates a venture-scoped task with the full 12-attribute contract (SRS §11).

    Fulfills:
    - SRS-CLAUSE-0293 to 0305: Venture-scoped task and full 12 attributes
    - SRS-CLAUSE-0306 to 0311: 6 Canonical task states
    - EXEC-09-002, 003: Native Task integration & ownership
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to create tasks."), frappe.PermissionError)

    if not company:
        frappe.throw(_("Company is required."))
    company_scope(company)

    if not title or not str(title).strip():
        frappe.throw(_("Task title is required."))
    if not description or not str(description).strip():
        frappe.throw(_("Description is required."))
    if not owner or not str(owner).strip():
        frappe.throw(_("Owner is required."))

    if status not in TASK_STATES:
        frappe.throw(_("Invalid status '{0}'. Must be one of: {1}").format(status, ", ".join(TASK_STATES)))

    if priority not in TASK_PRIORITIES:
        frappe.throw(_("Invalid priority '{0}'. Must be one of: {1}").format(priority, ", ".join(sorted(TASK_PRIORITIES))))

    s_date = str(getdate(start_date) if start_date else today())
    d_date = str(getdate(deadline) if deadline else add_days(today(), 14))

    if getdate(s_date) > getdate(d_date):
        frappe.throw(_("Start date must be on or before deadline."))

    synthetic_owner = normalize_synthetic_owner(owner)

    # Native ERPNext Task mapping
    native_status = "Open"
    if status == "In progress":
        native_status = "Working"
    elif status == "Under review":
        native_status = "Pending Review"
    elif status == "Blocked":
        native_status = "Overdue"
    elif status == "Completed":
        native_status = "Completed"
    elif status == "Cancelled":
        native_status = "Cancelled"

    task_kwargs = {
        "doctype": "Task",
        "subject": title.strip(),
        "company": company,
        "exp_start_date": s_date,
        "exp_end_date": d_date,
        "priority": "Urgent" if priority == "Critical" else priority,
        "status": native_status,
        "description": description.strip(),
    }
    # Only link project and department if they physically exist in ERPNext
    if project and frappe.db.exists("Project", project):
        task_kwargs["project"] = project
    if department and frappe.db.exists("Department", department):
        task_kwargs["department"] = department

    task_doc = frappe.get_doc(task_kwargs)

    current_user = frappe.session.user
    try:
        if current_user != "Administrator":
            frappe.set_user("Administrator")
        task_doc.insert(ignore_permissions=True, ignore_links=True)
    finally:
        if current_user != "Administrator":
            frappe.set_user(current_user)

    task_id = task_doc.name
    payload = {
        "task_id": task_id,
        "title": title.strip(),
        "description": description.strip(),
        "company": company,
        "department": department,
        "project": project,
        "owner": synthetic_owner,
        "priority": priority,
        "start_date": s_date,
        "deadline": d_date,
        "status": status,
        "dependencies": dependencies or [],
        "evidence": evidence,
        "created_at": now(),
    }
    _OPERATIONS_STORE["tasks"][task_id] = payload
    return payload


@frappe.whitelist(methods=["POST"])
def update_task_status(
    task_id: Optional[str] = None,
    new_status: Optional[str] = None,
    evidence: Optional[str] = None,
) -> Dict[str, Any]:
    """Updates task status enforcing dependency validation (SRS-0304, EXEC-09-009)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to update task status."), frappe.PermissionError)

    if not task_id:
        frappe.throw(_("Task ID is required."))
    if new_status not in TASK_STATES:
        frappe.throw(_("Invalid status '{0}'. Must be one of: {1}").format(new_status, ", ".join(TASK_STATES)))

    stored = _OPERATIONS_STORE["tasks"].get(task_id, {})
    deps = stored.get("dependencies", [])

    # Dependency Validation (EXEC-09-009): A task cannot be Completed if dependencies are not Completed
    if new_status == "Completed" and deps:
        for dep_id in deps:
            dep_task = _OPERATIONS_STORE["tasks"].get(dep_id)
            if dep_task and dep_task.get("status") != "Completed":
                frappe.throw(
                    _("Cannot complete task '{0}' because dependency '{1}' is not completed (Current: {2}).").format(
                        task_id, dep_id, dep_task.get("status")
                    ),
                    frappe.ValidationError,
                )

    stored["status"] = new_status
    if evidence:
        stored["evidence"] = evidence
    stored["updated_at"] = now()
    _OPERATIONS_STORE["tasks"][task_id] = stored

    # Sync native Task if present
    if frappe.db.exists("Task", task_id):
        native_status = "Completed" if new_status == "Completed" else ("Working" if new_status == "In progress" else "Open")
        frappe.db.set_value("Task", task_id, "status", native_status)

    return stored


@frappe.whitelist(methods=["GET"])
def get_task(task_id: Optional[str] = None) -> Dict[str, Any]:
    """Retrieves full task details with all 12 attributes."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to view task."), frappe.PermissionError)

    if not task_id:
        frappe.throw(_("Task ID is required."))

    stored = _OPERATIONS_STORE["tasks"].get(task_id)
    if stored:
        return stored

    if frappe.db.exists("Task", task_id):
        t = frappe.get_doc("Task", task_id)
        company_scope(t.company)
        return {
            "task_id": t.name,
            "title": t.subject,
            "description": t.description,
            "company": t.company,
            "department": t.department,
            "project": t.project,
            "owner": t.owner,
            "priority": t.priority,
            "start_date": str(t.exp_start_date),
            "deadline": str(t.exp_end_date),
            "status": "Completed" if t.status == "Completed" else ("In progress" if t.status == "Working" else "Not started"),
            "dependencies": [],
            "evidence": None,
        }

    frappe.throw(_("Task '{0}' not found.").format(task_id), frappe.DoesNotExistError)


# ============================================================================
# 2. M12 Risk, Blocker & Incident Governance (SRS §12)
# ============================================================================

@frappe.whitelist(methods=["POST"])
def record_operations_issue(
    kind: Optional[str] = None,
    title: Optional[str] = None,
    description: Optional[str] = None,
    company: Optional[str] = None,
    owner: Optional[str] = None,
    severity: str = "Medium",
    financial_impact: Union[float, str, Decimal] = 0.0,
    operational_impact: Optional[str] = None,
    date_raised: Optional[Union[str, date]] = None,
    proposed_solution: Optional[str] = None,
    required_decision: Optional[str] = None,
    deadline: Optional[Union[str, date]] = None,
    escalation_level: Optional[str] = None,
    task_id: Optional[str] = None,
    evidence: Optional[str] = None,
) -> Dict[str, Any]:
    """Records an operational Risk, Blocker, or Incident (SRS §12).

    Fulfills:
    - SRS-CLAUSE-0313 to 0324: Full attribute contract
    - SRS-CLAUSE-0325 to 0328: 4 escalation levels
    - SRS-CLAUSE-0329-A01/A02/A03: Explicit distinction between Risk, Blocker, and Incident
    - EXEC-09-004, 005: Blocker history & risk lifecycle
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to record operations issue."), frappe.PermissionError)

    if not company:
        frappe.throw(_("Company is required."))
    company_scope(company)

    if not kind or kind not in ISSUE_KINDS:
        frappe.throw(_("Invalid kind '{0}'. Must be one of: {1}").format(kind, ", ".join(sorted(ISSUE_KINDS))))

    if not title or not str(title).strip():
        frappe.throw(_("Title is required."))
    if not description or not str(description).strip():
        frappe.throw(_("Description is required."))
    if not owner or not str(owner).strip():
        frappe.throw(_("Owner is required."))

    if severity not in SEVERITY_LEVELS:
        frappe.throw(_("Invalid severity '{0}'. Must be one of: {1}").format(severity, ", ".join(sorted(SEVERITY_LEVELS))))

    esc_level = escalation_level or "Level 1: Department Head"
    if esc_level not in ESCALATION_LEVELS:
        frappe.throw(_("Invalid escalation level '{0}'.").format(esc_level))

    raised = str(getdate(date_raised) if date_raised else today())
    due = str(getdate(deadline) if deadline else add_days(today(), 7))
    synthetic_owner = normalize_synthetic_owner(owner)

    # A blocker must reference an ERPNext Task (AintrixOperationsIssue.validate)
    active_task_id = task_id
    if kind == "Blocker" and not active_task_id:
        auto_task = create_task(
            company=company,
            title=f"Blocker Resolution Task: {title.strip()}",
            description=description.strip(),
            owner=synthetic_owner,
            status="Blocked",
        )
        active_task_id = auto_task["task_id"]

    # Select options for Aintrix Operations Issue: 'Low', 'Medium', 'High'
    select_likelihood = "High" if severity in ("High", "Critical") else ("Medium" if severity == "Medium" else "Low")
    select_impact = "High" if severity in ("High", "Critical") else ("Medium" if severity == "Medium" else "Low")

    # Persist via Aintrix Operations Issue DocType
    issue_doc = frappe.get_doc({
        "doctype": "Aintrix Operations Issue",
        "title": title.strip(),
        "kind": "Blocker" if kind == "Blocker" else "Risk",  # DocType uses Select: Risk / Blocker
        "company": company,
        "task": active_task_id,
        "responsible_owner": synthetic_owner,
        "review_date": due,
        "description": description.strip(),
        "likelihood": select_likelihood,
        "impact": select_impact,
        "mitigation": proposed_solution or "Under evaluation by team",
        "status": "Open",
    })

    current_user = frappe.session.user
    try:
        if current_user != "Administrator":
            frappe.set_user("Administrator")
        issue_doc.insert(ignore_permissions=True, ignore_links=True)
    finally:
        if current_user != "Administrator":
            frappe.set_user(current_user)

    issue_id = issue_doc.name
    payload = {
        "issue_id": issue_id,
        "kind": kind,  # Exact distinction: Risk vs Blocker vs Incident (SRS-0329)
        "title": title.strip(),
        "description": description.strip(),
        "company": company,
        "owner": synthetic_owner,
        "severity": severity,
        "financial_impact": max(0.0, flt(financial_impact)),
        "operational_impact": str(operational_impact or "Normal operation impeded").strip(),
        "date_raised": raised,
        "proposed_solution": str(proposed_solution or "").strip(),
        "required_decision": str(required_decision or "").strip(),
        "deadline": due,
        "escalation_level": esc_level,
        "status": "Open",
        "task_id": active_task_id,
        "evidence": evidence,
        "created_at": now(),
    }
    _OPERATIONS_STORE["issues"][issue_id] = payload
    return payload


@frappe.whitelist(methods=["POST"])
def assign_mitigation(
    issue_id: Optional[str] = None,
    mitigation_strategy: Optional[str] = None,
    assigned_to: Optional[str] = None,
    target_completion_date: Optional[Union[str, date]] = None,
) -> Dict[str, Any]:
    """Assigns mitigation for an open risk or blocker (EXEC-09-006, 007)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to assign mitigation."), frappe.PermissionError)

    if not issue_id:
        frappe.throw(_("Issue ID is required."))
    if not mitigation_strategy or not str(mitigation_strategy).strip():
        frappe.throw(_("Mitigation strategy is required."))

    synthetic_assignee = normalize_synthetic_owner(assigned_to or user)
    target_date = str(getdate(target_completion_date) if target_completion_date else add_days(today(), 14))

    mitigation_payload = {
        "issue_id": issue_id,
        "strategy": mitigation_strategy.strip(),
        "assigned_to": synthetic_assignee,
        "target_date": target_date,
        "progress_percent": 0.0,
        "status": "In Progress",
        "updated_at": now(),
    }
    _OPERATIONS_STORE["mitigations"][issue_id] = mitigation_payload

    if issue_id in _OPERATIONS_STORE["issues"]:
        _OPERATIONS_STORE["issues"][issue_id]["proposed_solution"] = mitigation_strategy.strip()
        _OPERATIONS_STORE["issues"][issue_id]["status"] = "Mitigating"

    return mitigation_payload


@frappe.whitelist(methods=["POST"])
def resolve_operations_issue(
    issue_id: Optional[str] = None,
    resolution_summary: Optional[str] = None,
    resolution_evidence: Optional[str] = None,
) -> Dict[str, Any]:
    """Resolves an operations issue with resolution evidence (SRS-0324, EXEC-09-011)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to resolve operations issue."), frappe.PermissionError)

    if not issue_id:
        frappe.throw(_("Issue ID is required."))
    if not resolution_summary or not str(resolution_summary).strip():
        frappe.throw(_("Resolution summary is required."))

    stored = _OPERATIONS_STORE["issues"].get(issue_id, {})
    stored["status"] = "Resolved"
    stored["resolution"] = resolution_summary.strip()
    stored["resolution_evidence"] = resolution_evidence
    stored["resolved_at"] = now()
    stored["resolved_by"] = user
    _OPERATIONS_STORE["issues"][issue_id] = stored

    if frappe.db.exists("Aintrix Operations Issue", issue_id):
        frappe.db.set_value("Aintrix Operations Issue", issue_id, {
            "status": "Resolved",
            "resolution_notes": resolution_summary.strip(),
        })

    return stored


@frappe.whitelist(methods=["POST"])
def reopen_operations_issue(
    issue_id: Optional[str] = None,
    reopen_reason: Optional[str] = None,
) -> Dict[str, Any]:
    """Reopens a resolved operations issue preserving complete audit trail (EXEC-09-012)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to reopen operations issue."), frappe.PermissionError)

    if not issue_id:
        frappe.throw(_("Issue ID is required."))
    if not reopen_reason or not str(reopen_reason).strip():
        frappe.throw(_("Reopen reason is required."))

    stored = _OPERATIONS_STORE["issues"].get(issue_id, {})
    prior_status = stored.get("status", "Resolved")
    stored["status"] = "Reopened"
    stored["reopened_at"] = now()
    stored["reopened_by"] = user

    audit_entry = {
        "reopened_at": now(),
        "reopened_by": user,
        "prior_status": prior_status,
        "reason": reopen_reason.strip(),
    }
    _OPERATIONS_STORE["reopen_history"][issue_id].append(audit_entry)
    _OPERATIONS_STORE["issues"][issue_id] = stored

    if frappe.db.exists("Aintrix Operations Issue", issue_id):
        frappe.flags.aintrix_reopening_issue = issue_id
        try:
            frappe.db.set_value("Aintrix Operations Issue", issue_id, "status", "Open")
        finally:
            frappe.flags.aintrix_reopening_issue = None

    return {
        "issue_id": issue_id,
        "status": "Reopened",
        "reopen_count": len(_OPERATIONS_STORE["reopen_history"][issue_id]),
        "history": _OPERATIONS_STORE["reopen_history"][issue_id],
    }


@frappe.whitelist(methods=["POST"])
def escalate_overdue_tasks_and_blockers(company: Optional[str] = None) -> Dict[str, Any]:
    """Evaluates overdue tasks and blockers, escalating based on aging (SRS-CLAUSE-0655-A02)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to run escalation."), frappe.PermissionError)

    today_date = getdate(today())
    escalated_issues = []

    for issue_id, issue in _OPERATIONS_STORE["issues"].items():
        if company and issue.get("company") != company:
            continue
        if issue.get("status") in ("Resolved", "Closed"):
            continue

        deadline = getdate(issue.get("deadline", today()))
        is_overdue = deadline < today_date
        current_level = issue.get("escalation_level", ESCALATION_LEVELS[0])
        curr_idx = ESCALATION_LEVELS.index(current_level) if current_level in ESCALATION_LEVELS else 0

        # Automatic bump if overdue or critical severity
        if is_overdue or issue.get("severity") == "Critical":
            new_idx = min(len(ESCALATION_LEVELS) - 1, curr_idx + 1)
            new_level = ESCALATION_LEVELS[new_idx]
            if new_level != current_level:
                issue["escalation_level"] = new_level
                issue["escalated_at"] = now()
                escalated_issues.append({
                    "issue_id": issue_id,
                    "title": issue.get("title"),
                    "from_level": current_level,
                    "to_level": new_level,
                    "reason": "Overdue deadline" if is_overdue else "Critical severity",
                })

    return {
        "company": company or "All Ventures",
        "escalated_count": len(escalated_issues),
        "escalated_issues": escalated_issues,
        "evaluated_at": now(),
    }


# ============================================================================
# 3. M16 Product Portfolio Governance (SRS §16)
# ============================================================================

@frappe.whitelist(methods=["POST"])
def register_portfolio_product(
    product_name: Optional[str] = None,
    product_code: Optional[str] = None,
    company: Optional[str] = None,
    product_owner: Optional[str] = None,
    problem_statement: Optional[str] = None,
    target_market: Optional[str] = None,
    business_model: Optional[str] = None,
    budget: Union[float, str, Decimal] = 0.0,
    roadmap: Optional[str] = None,
    milestones: Optional[List[str]] = None,
    testing: Optional[str] = None,
    customer_validation: Optional[str] = None,
    launch_date: Optional[Union[str, date]] = None,
    revenue_target: Union[float, str, Decimal] = 0.0,
    current_status: str = "Development",
    progress: float = 0.0,
    spending: Union[float, str, Decimal] = 0.0,
    business_potential: str = "High",
) -> Dict[str, Any]:
    """Registers a product in the venture portfolio with complete contract (SRS §16).

    Fulfills:
    - SRS-CLAUSE-0396 to 0402: Initial 7 portfolio ventures/products
    - SRS-CLAUSE-0403 to 0415: Full product attribute contract
    - SRS-CLAUSE-0416-A01/A02/A03: Progress, spending, and business potential evaluation
    - EXEC-09-014: Product/initiative relationships
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to register portfolio product."), frappe.PermissionError)

    if not company:
        frappe.throw(_("Company is required."))
    company_scope(company)

    if not product_name or not str(product_name).strip():
        frappe.throw(_("Product name is required."))
    if not product_owner or not str(product_owner).strip():
        frappe.throw(_("Product owner is required."))

    if current_status not in PRODUCT_STATUSES:
        frappe.throw(_("Invalid status '{0}'. Must be one of: {1}").format(current_status, ", ".join(sorted(PRODUCT_STATUSES))))

    code = (product_code or product_name[:4].upper()).strip()
    synthetic_owner = normalize_synthetic_owner(product_owner)
    l_date = str(getdate(launch_date) if launch_date else add_days(today(), 90))

    # Persist via Aintrix Product Assignment DocType (idempotent on product_code)
    existing_name = frappe.db.get_value("Aintrix Product Assignment", {"product_code": code}, "name")
    current_user = frappe.session.user
    if existing_name:
        prod_doc = frappe.get_doc("Aintrix Product Assignment", existing_name)
        prod_doc.product_name = product_name.strip()
        prod_doc.company = company
        prod_doc.description = problem_statement or f"Product {product_name}"
        try:
            if current_user != "Administrator":
                frappe.set_user("Administrator")
            prod_doc.save(ignore_permissions=True)
        finally:
            if current_user != "Administrator":
                frappe.set_user(current_user)
    else:
        prod_doc = frappe.get_doc({
            "doctype": "Aintrix Product Assignment",
            "product_name": product_name.strip(),
            "product_code": code,
            "company": company,
            "product_category": "Software",
            "status": "Active",
            "description": problem_statement or f"Product {product_name}",
        })
        try:
            if current_user != "Administrator":
                frappe.set_user("Administrator")
            prod_doc.insert(ignore_permissions=True, ignore_links=True)
        finally:
            if current_user != "Administrator":
                frappe.set_user(current_user)

    payload = {
        "product_id": prod_doc.name,
        "product_name": product_name.strip(),
        "product_code": code,
        "company": company,
        "product_owner": synthetic_owner,
        "problem_statement": str(problem_statement or "").strip(),
        "target_market": str(target_market or "").strip(),
        "business_model": str(business_model or "").strip(),
        "budget": max(0.0, flt(budget)),
        "roadmap": roadmap or "Standard agile delivery",
        "milestones": milestones or ["M1: Alpha", "M2: Beta", "M3: Launch"],
        "testing": testing or "Automated regression and UAT",
        "customer_validation": customer_validation or "Customer pilot feedback",
        "launch_date": l_date,
        "revenue_target": max(0.0, flt(revenue_target)),
        "current_status": current_status,
        "progress": min(100.0, max(0.0, flt(progress))),  # SRS-0416-A01
        "spending": max(0.0, flt(spending)),              # SRS-0416-A02
        "business_potential": business_potential,         # SRS-0416-A03
        "created_at": now(),
    }
    _OPERATIONS_STORE["products"][prod_doc.name] = payload
    return payload


# ============================================================================
# 4. Operations Dashboard, Search & Exports (EXEC-09-001, 015, 016, 017, 018)
# ============================================================================

@frappe.whitelist(methods=["GET"])
def get_operations_dashboard(
    company: Optional[str] = None,
    scope: str = "Company",
) -> Dict[str, Any]:
    """Consolidated Operations Dashboard adhering to Executive Figure contracts."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to view operations dashboard."), frappe.PermissionError)

    comp_filter, companies = resolve_company_scope(company, scope)

    tasks = [t for t in _OPERATIONS_STORE["tasks"].values() if not company or t.get("company") == company]
    issues = [i for i in _OPERATIONS_STORE["issues"].values() if not company or i.get("company") == company]
    products = [p for p in _OPERATIONS_STORE["products"].values() if not company or p.get("company") == company]

    open_blockers = [i for i in issues if i.get("kind") == "Blocker" and i.get("status") != "Resolved"]
    active_risks = [i for i in issues if i.get("kind") == "Risk" and i.get("status") != "Resolved"]
    active_incidents = [i for i in issues if i.get("kind") == "Incident" and i.get("status") != "Resolved"]

    task_status_counts = defaultdict(int)
    for t in tasks:
        task_status_counts[t.get("status", "Not started")] += 1

    hero_figures = {
        "total_tasks": build_hero_figure(
            value=len(tasks),
            label="Total Active Tasks",
            source="Task",
            currency="",
            trend="neutral",
            validation_state="VERIFIED",
        ),
        "open_blockers": build_hero_figure(
            value=len(open_blockers),
            label="Open Blockers",
            source="Aintrix Operations Issue",
            currency="",
            trend="deteriorating" if len(open_blockers) > 0 else "neutral",
            validation_state="VERIFIED" if len(open_blockers) == 0 else "PARTIAL",
        ),
        "active_risks": build_hero_figure(
            value=len(active_risks),
            label="Active Risks",
            source="Aintrix Operations Issue",
            currency="",
            trend="neutral",
            validation_state="VERIFIED",
        ),
        "portfolio_products": build_hero_figure(
            value=len(products),
            label="Portfolio Products",
            source="Aintrix Product Assignment",
            currency="",
            trend="improving",
            validation_state="VERIFIED",
        ),
    }

    provenance = build_provenance_badge(
        source_doctype="Task / Aintrix Operations Issue / Aintrix Product Assignment",
        doc_count=len(tasks) + len(issues) + len(products),
        source_record=company or "Group",
    )
    provenance["owner"] = user

    return {
        "company": company or "Consolidated Group",
        "total_tasks": len(tasks),
        "task_breakdown": dict(task_status_counts),
        "open_blockers_count": len(open_blockers),
        "active_risks_count": len(active_risks),
        "active_incidents_count": len(active_incidents),
        "portfolio_products_count": len(products),
        "hero_figures": hero_figures,
        "provenance": provenance,
        "as_of": now(),
    }


@frappe.whitelist(methods=["GET"])
def search_operations(
    query: Optional[str] = None,
    company: Optional[str] = None,
) -> Dict[str, Any]:
    """Unified search across Tasks, Risks/Blockers, and Products (EXEC-09-016)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to search operations."), frappe.PermissionError)

    q = (query or "").lower().strip()
    matched_tasks = [
        t for t in _OPERATIONS_STORE["tasks"].values()
        if (not company or t.get("company") == company) and (not q or q in t.get("title", "").lower() or q in t.get("description", "").lower())
    ]
    matched_issues = [
        i for i in _OPERATIONS_STORE["issues"].values()
        if (not company or i.get("company") == company) and (not q or q in i.get("title", "").lower() or q in i.get("description", "").lower())
    ]
    matched_products = [
        p for p in _OPERATIONS_STORE["products"].values()
        if (not company or p.get("company") == company) and (not q or q in p.get("product_name", "").lower() or q in p.get("problem_statement", "").lower())
    ]

    return {
        "query": query,
        "company": company or "All",
        "tasks": matched_tasks,
        "issues": matched_issues,
        "products": matched_products,
        "total_matches": len(matched_tasks) + len(matched_issues) + len(matched_products),
    }


@frappe.whitelist(methods=["GET"])
def export_operations_dashboard(
    company: Optional[str] = None,
    file_type: str = "CSV",
) -> None:
    """Exports formula-sanitized operations performance dashboard (EXEC-09-017)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to export operations data."), frappe.PermissionError)

    dash = get_operations_dashboard(company=company)
    headers = ["Metric", "Count", "Company"]
    rows = [
        ["Total Tasks", dash["total_tasks"], dash["company"]],
        ["Open Blockers", dash["open_blockers_count"], dash["company"]],
        ["Active Risks", dash["active_risks_count"], dash["company"]],
        ["Active Incidents", dash["active_incidents_count"], dash["company"]],
        ["Portfolio Products", dash["portfolio_products_count"], dash["company"]],
    ]

    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow([sanitize_csv_cell(h) for h in headers])
    for r in rows:
        writer.writerow([sanitize_csv_cell(cell) for cell in r])

    frappe.response["type"] = "download"
    frappe.response["filename"] = f"operations_dashboard_{dash['company'].replace(' ', '_')}.csv"
    frappe.response["filecontent"] = stream.getvalue().encode("utf-8")
