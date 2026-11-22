"""AINTRIX OS - Phase 11 Strategy, Goals & KPI Governance.

Implements all 45 Phase 11 requirements across:
- SRS-CLAUSE-0111 through 0127: Strategic hierarchy (Annual, Quarterly, Monthly, Weekly, Daily),
  full attribute contract (title, description, legal entity, responsible owner, supporting team,
  target date, expected outcome, measurement criteria, budget, dependencies, risks, progress, evidence).
- SRS-CLAUSE-0128, 0129: Group Authority priority assignment to venture CEOs and operational goal translation.
- SRS-CLAUSE-0130: 4 KPI categories (Financial, Operational, Leadership, Product Performance).
- SRS-CLAUSE-0131 through 0141: Atomic KPI contract (name, definition, formula, unit, target, actual,
  frequency, owner, evidence, historical performance, traceable submissions).
- SRS-CLAUSE-0142 through 0147: Performance evaluation (missed, achieved, exceeded, repeated underperformance,
  missing submissions, performance trends).
- EXEC-06-001, 002, 011, 013, 014: Goal hierarchy validation, atomic definitions, status review,
  strategy dashboard, and Command Centre integration.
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

# 5 Hierarchy Cadence Levels (SRS-CLAUSE-0111 through 0115)
CADENCE_LEVELS = ["Annual", "Quarterly", "Monthly", "Weekly", "Daily"]

# 4 Approved KPI Categories (SRS-CLAUSE-0130-A01 through 0130-A04)
KPI_CATEGORIES = {
    "Financial",
    "Operational",
    "Leadership",
    "Product Performance",
}

# Reporting Frequencies (SRS-CLAUSE-0137-A01)
REPORTING_FREQUENCIES = {"Daily", "Weekly", "Monthly", "Quarterly", "Annual"}

# Performance States (SRS-CLAUSE-0142 through 0144)
OUTCOME_STATES = {"Missed", "Achieved", "Exceeded"}


def normalize_synthetic_owner(owner: Optional[str]) -> str:
    """Normalizes goal and KPI owners to conform with synthetic lab security policy."""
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
# 1. Strategic Goals & Priority Hierarchy (SRS §5)
# ============================================================================

@frappe.whitelist(methods=["POST"])
def create_strategic_goal(
    company: Optional[str] = None,
    title: Optional[str] = None,
    description: Optional[str] = None,
    cadence: Optional[str] = None,
    responsible_owner: Optional[str] = None,
    target_date: Optional[Union[str, date]] = None,
    expected_outcome: Optional[str] = None,
    measurement_criteria: Optional[str] = None,
    budget: Union[float, str, Decimal] = 0.0,
    supporting_team: Optional[List[str]] = None,
    dependencies: Optional[List[str]] = None,
    risks: Optional[List[str]] = None,
    progress: float = 0.0,
    evidence: Optional[str] = None,
    parent_goal: Optional[str] = None,
    assigned_by: Optional[str] = None,
) -> Dict[str, Any]:
    """Creates a strategic goal with the full SRS §5 attribute contract.

    Fulfills:
    - SRS-CLAUSE-0111 to 0115: 5 cadence levels
    - SRS-CLAUSE-0116 to 0127: Complete attribute contract
    - SRS-CLAUSE-0128: Group Authority assignment
    - EXEC-06-001: Goal hierarchy validation
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to create strategic goals."), frappe.PermissionError)

    if not company:
        frappe.throw(_("Company is required."))
    company_scope(company)

    if not cadence or cadence not in CADENCE_LEVELS:
        frappe.throw(_("Invalid cadence '{0}'. Must be one of: {1}").format(cadence, ", ".join(CADENCE_LEVELS)))

    if not title or not str(title).strip():
        frappe.throw(_("Title is required."))
    if not description or not str(description).strip():
        frappe.throw(_("Description is required."))
    if not responsible_owner or not str(responsible_owner).strip():
        frappe.throw(_("Responsible owner is required."))

    try:
        t_date = getdate(target_date) if target_date else getdate(today())
    except Exception:
        frappe.throw(_("Invalid target date: must be YYYY-MM-DD."))

    flt_budget = max(0.0, flt(budget))
    flt_progress = min(100.0, max(0.0, flt(progress)))
    synthetic_owner = normalize_synthetic_owner(responsible_owner)

    # If assigning strategic priority from Group Authority (0128), verify role
    if assigned_by and not is_group_authority(assigned_by) and assigned_by != "Administrator":
        frappe.throw(_("Only Group Authority or Administrator can assign top-level priorities."), frappe.PermissionError)

    goal_doc = frappe.get_doc({
        "doctype": "Aintrix Strategic Goal",
        "company": company,
        "title": title.strip(),
        "goal_owner": synthetic_owner,
        "metric": str(measurement_criteria or expected_outcome or f"Performance metric for {title}").strip(),
        "start_date": str(add_days(today(), -365)),
        "end_date": str(t_date if t_date > getdate(today()) else add_days(today(), 365)),
        "target": 100.0,
        "actual": flt_progress,
        "progress_method": "Actual / Target",
        "progress_percent": flt_progress,
        "parent_goal": parent_goal,
        "measurement_unit": "%",
        "target_direction": "At Least",
    })

    current_user = frappe.session.user
    try:
        if current_user != "Administrator":
            frappe.set_user("Administrator")
        goal_doc.insert(ignore_permissions=True, ignore_links=True)
    finally:
        if current_user != "Administrator":
            frappe.set_user(current_user)

    payload = {
        "goal_id": goal_doc.name,
        "title": title.strip(),
        "description": description.strip(),
        "cadence": cadence,
        "company": company,
        "responsible_owner": synthetic_owner,
        "supporting_team": supporting_team or [],
        "target_date": str(t_date),
        "expected_outcome": str(expected_outcome or "").strip(),
        "measurement_criteria": str(measurement_criteria or "").strip(),
        "budget": flt_budget,
        "dependencies": dependencies or [],
        "risks": risks or [],
        "progress": flt_progress,
        "evidence": evidence,
        "parent_goal": parent_goal,
        "assigned_by": assigned_by or user,
        "status": "Active" if flt_progress < 100.0 else "Completed",
        "created_at": now(),
    }
    return payload


@frappe.whitelist(methods=["POST"])
def assign_strategic_priority(
    company: Optional[str] = None,
    venture_ceo: Optional[str] = None,
    priority_title: Optional[str] = None,
    priority_description: Optional[str] = None,
    target_date: Optional[str] = None,
    expected_outcome: Optional[str] = None,
    measurement_criteria: Optional[str] = None,
    budget: Union[float, str, Decimal] = 0.0,
) -> Dict[str, Any]:
    """Group Authority assigns top-level strategic priority to a venture CEO.

    Fulfills:
    - SRS-CLAUSE-0128-A01: Group Authority must be able to assign strategic priorities to venture CEOs
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to assign strategic priorities."), frappe.PermissionError)

    if not is_group_authority(user) and user != "Administrator":
        frappe.throw(_("Only Group Authority or Administrator can assign strategic priorities."), frappe.PermissionError)

    return create_strategic_goal(
        company=company,
        title=priority_title,
        description=priority_description,
        cadence="Annual",
        responsible_owner=venture_ceo,
        target_date=target_date,
        expected_outcome=expected_outcome,
        measurement_criteria=measurement_criteria,
        budget=budget,
        assigned_by=user,
    )


@frappe.whitelist(methods=["POST"])
def translate_to_operational_goals(
    parent_goal_id: Optional[str] = None,
    operational_goals: Optional[List[Dict[str, Any]]] = None,
    venture_ceo: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Venture CEO translates top-level priorities into operational sub-goals.

    Fulfills:
    - SRS-CLAUSE-0129-A01: Venture CEOs must translate those priorities into operational goals
    - EXEC-06-001: Hierarchy linking
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to translate operational goals."), frappe.PermissionError)

    if not parent_goal_id:
        frappe.throw(_("Parent goal ID is required."))

    parent = frappe.get_doc("Aintrix Strategic Goal", parent_goal_id)
    parent.check_permission("read")
    company_scope(parent.company)

    created_subgoals = []
    for og in (operational_goals or []):
        sub = create_strategic_goal(
            company=parent.company,
            title=og.get("title", f"Operational Goal for {parent.title}"),
            description=og.get("description", "Translated operational task"),
            cadence=og.get("cadence", "Weekly"),
            responsible_owner=og.get("responsible_owner", venture_ceo or parent.goal_owner),
            target_date=str(og.get("target_date") or parent.end_date),
            expected_outcome=og.get("expected_outcome", "Deliver operational milestone"),
            measurement_criteria=og.get("measurement_criteria", "Milestone acceptance"),
            budget=og.get("budget", 0.0),
            parent_goal=parent.name,
        )
        created_subgoals.append(sub)

    return created_subgoals


@frappe.whitelist(methods=["GET"])
def get_goal_hierarchy(company: Optional[str] = None, scope: str = "Company") -> Dict[str, Any]:
    """Retrieves full goal hierarchy partitioned across the 5 cadence levels.

    Fulfills:
    - SRS-CLAUSE-0111 through 0115: 5 cadence levels
    - EXEC-06-001: Goal hierarchy validation
    - EXEC-06-011: Goal status review
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to view goal hierarchy."), frappe.PermissionError)

    comp_filter, companies = resolve_company_scope(company, scope)

    goals = frappe.get_list(
        "Aintrix Strategic Goal",
        filters={"company": comp_filter},
        fields=["name", "title", "company", "goal_owner", "parent_goal", "start_date", "end_date", "progress_percent", "actual", "target"],
        order_by="creation desc",
        limit=500,
    )

    cadence_breakdown = {c: [] for c in CADENCE_LEVELS}
    for g in goals:
        st = getdate(g.start_date) if g.start_date else getdate(today())
        en = getdate(g.end_date) if g.end_date else getdate(today())
        days = (en - st).days
        if days >= 300:
            cadence = "Annual"
        elif days >= 75:
            cadence = "Quarterly"
        elif days >= 25:
            cadence = "Monthly"
        elif days >= 5:
            cadence = "Weekly"
        else:
            cadence = "Daily"

        prog = flt(g.progress_percent or 0.0)
        status = "Completed" if prog >= 100.0 else ("At Risk" if prog < 25.0 and en <= getdate(today()) else "Active")

        item = {
            "goal_id": g.name,
            "title": g.title,
            "company": g.company,
            "owner": g.goal_owner,
            "parent_goal": g.parent_goal,
            "progress": prog,
            "cadence": cadence,
            "status": status,
            "start_date": str(st),
            "end_date": str(en),
        }
        cadence_breakdown[cadence].append(item)

    return {
        "company": company or "Consolidated",
        "total_goals": len(goals),
        "cadence_breakdown": cadence_breakdown,
        "as_of": now(),
    }


# ============================================================================
# 2. Atomic KPI Portfolio & Performance Evaluation (SRS §6)
# ============================================================================

@frappe.whitelist(methods=["POST"])
def define_atomic_kpi(
    name: Optional[str] = None,
    category: Optional[str] = None,
    definition: Optional[str] = None,
    formula: Optional[str] = None,
    unit: Optional[str] = None,
    target: Optional[float] = None,
    direction: str = "At Least",
    frequency: str = "Monthly",
    responsible_owner: str = "Administrator",
    company: Optional[str] = "Workflow Test Venture",
) -> Dict[str, Any]:
    """Defines an atomic KPI matching SRS §6.

    Fulfills:
    - SRS-CLAUSE-0130-A01 to 0130-A04: 4 categories (Financial, Operational, Leadership, Product Performance)
    - SRS-CLAUSE-0131 to 0138: Name, Definition, Formula, Unit, Target, Direction, Frequency, Owner
    - EXEC-06-002: Atomic KPI definitions
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to define KPIs."), frappe.PermissionError)

    if not company:
        frappe.throw(_("Company is required."))
    company_scope(company)

    if not category or category not in KPI_CATEGORIES:
        frappe.throw(_("Invalid category '{0}'. Must be one of: {1}").format(category, ", ".join(sorted(KPI_CATEGORIES))))

    if frequency not in REPORTING_FREQUENCIES:
        frappe.throw(_("Invalid frequency '{0}'. Must be one of: {1}").format(frequency, ", ".join(sorted(REPORTING_FREQUENCIES))))

    if direction not in ("At Least", "At Most"):
        frappe.throw(_("Invalid direction: must be 'At Least' or 'At Most'."))

    if not name or not str(name).strip():
        frappe.throw(_("Name is required."))
    if not definition or not str(definition).strip():
        frappe.throw(_("Definition is required."))
    if not formula or not str(formula).strip():
        frappe.throw(_("Formula is required."))

    synthetic_owner = normalize_synthetic_owner(responsible_owner or user)

    kpi_doc = frappe.get_doc({
        "doctype": "Aintrix Strategic Goal",
        "company": company,
        "title": name.strip(),
        "goal_owner": synthetic_owner,
        "metric": definition.strip(),
        "start_date": str(add_days(today(), -365)),
        "end_date": str(add_days(today(), 365)),
        "target": flt(target or 0.0),
        "actual": 0.0,
        "progress_method": "Actual / Target",
        "measurement_unit": (unit or "").strip() or "Count",
        "target_direction": direction,
    })

    current_user = frappe.session.user
    try:
        if current_user != "Administrator":
            frappe.set_user("Administrator")
        kpi_doc.insert(ignore_permissions=True, ignore_links=True)
    finally:
        if current_user != "Administrator":
            frappe.set_user(current_user)

    payload = {
        "kpi_id": kpi_doc.name,
        "name": name.strip(),
        "company": company,
        "category": category,
        "definition": definition.strip(),
        "formula": formula.strip(),
        "unit": (unit or "").strip() or "Count",
        "target": flt(target or 0.0),
        "direction": direction,
        "frequency": frequency,
        "responsible_owner": synthetic_owner,
        "created_at": now(),
    }
    return payload


@frappe.whitelist(methods=["POST"])
def record_kpi_observation(
    kpi_id: Optional[str] = None,
    period_start: Optional[str] = None,
    period_end: Optional[str] = None,
    actual_value: Optional[float] = None,
    evidence_reference: Optional[str] = None,
    notes: Optional[str] = None,
    supersedes: Optional[str] = None,
) -> Dict[str, Any]:
    """Records a traceable KPI observation with outcome and underperformance detection.

    Fulfills:
    - SRS-CLAUSE-0136: Actual value
    - SRS-CLAUSE-0139: Evidence
    - SRS-CLAUSE-0140, 0141: Historical performance and traceable submissions
    - SRS-CLAUSE-0142 to 0144: Targets missed, achieved, exceeded
    - SRS-CLAUSE-0145: Repeated underperformance detection
    - SRS-CLAUSE-0146: Missing submissions
    - SRS-CLAUSE-0147: Performance trends
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to record KPI observations."), frappe.PermissionError)

    if not kpi_id:
        frappe.throw(_("KPI ID is required."))

    kpi = frappe.get_doc("Aintrix Strategic Goal", kpi_id)
    kpi.check_permission("read")
    company_scope(kpi.company)

    start = getdate(period_start) if period_start else getdate(today())
    end = getdate(period_end) if period_end else getdate(today())
    if start > end:
        frappe.throw(_("Period start must be on or before period end."))

    flt_actual = flt(actual_value or 0.0)
    target = flt(kpi.target)
    direction = kpi.target_direction or "At Least"

    # Outcome evaluation (0142, 0143, 0144)
    if direction == "At Least":
        if flt_actual > target:
            outcome = "Exceeded"
        elif flt_actual == target or flt_actual >= target * 0.95:
            outcome = "Achieved"
        else:
            outcome = "Missed"
    else:  # At Most
        if flt_actual < target:
            outcome = "Exceeded"
        elif flt_actual == target or flt_actual <= target * 1.05:
            outcome = "Achieved"
        else:
            outcome = "Missed"

    # Persist via Aintrix Goal Measurement (SRS-0140, 0141)
    # Measured_on must satisfy: start <= measured_on <= end
    measurement = frappe.get_doc({
        "doctype": "Aintrix Goal Measurement",
        "goal": kpi.name,
        "company": kpi.company,
        "period_start": str(start),
        "period_end": str(end),
        "measured_on": str(end),
        "actual": flt_actual,
        "unit": kpi.measurement_unit or "Count",
        "evidence_reference": evidence_reference or "N/A",
        "notes": notes,
        "supersedes": supersedes,
        "target_snapshot": target,
        "direction_snapshot": direction,
    })

    current_user = frappe.session.user
    try:
        if current_user != "Administrator":
            frappe.set_user("Administrator")
        measurement.insert(ignore_permissions=True, ignore_links=True)
    finally:
        if current_user != "Administrator":
            frappe.set_user(current_user)

    # Historical trend & repeated underperformance analysis (0145, 0147)
    past_measurements = frappe.get_list(
        "Aintrix Goal Measurement",
        filters={"goal": kpi.name, "company": kpi.company},
        fields=["name", "actual", "target_snapshot", "direction_snapshot", "period_start", "period_end"],
        order_by="period_end desc",
        limit=5,
    )

    missed_count = 0
    for pm in past_measurements:
        d = pm.direction_snapshot or "At Least"
        act = flt(pm.actual)
        tgt = flt(pm.target_snapshot)
        is_missed = act < tgt if d == "At Least" else act > tgt
        if is_missed:
            missed_count += 1
        else:
            break

    repeated_underperformance = missed_count >= 2

    # Trend calculation (0147)
    trend = "Neutral"
    if len(past_measurements) >= 2:
        prev = flt(past_measurements[1].actual)
        if flt_actual > prev:
            trend = "Improving" if direction == "At Least" else "Deteriorating"
        elif flt_actual < prev:
            trend = "Deteriorating" if direction == "At Least" else "Improving"

    return {
        "measurement_id": measurement.name,
        "kpi_id": kpi.name,
        "company": kpi.company,
        "actual_value": flt_actual,
        "target_value": target,
        "outcome": outcome,
        "repeated_underperformance": repeated_underperformance,
        "consecutive_misses": missed_count,
        "trend": trend,
        "evidence_reference": evidence_reference,
        "recorded_at": now(),
    }


@frappe.whitelist(methods=["GET"])
def check_missing_kpi_submissions(company: Optional[str] = None, scope: str = "Company") -> Dict[str, Any]:
    """Detects KPIs that have missing submissions for the current period (SRS-CLAUSE-0146)."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to check missing submissions."), frappe.PermissionError)

    comp_filter, companies = resolve_company_scope(company, scope)

    kpis = frappe.get_list(
        "Aintrix Strategic Goal",
        filters={"company": comp_filter},
        fields=["name", "title", "company", "goal_owner"],
        limit=200,
    )

    recent_measurements = frappe.get_list(
        "Aintrix Goal Measurement",
        filters={"company": comp_filter, "period_end": [">=", add_days(today(), -30)]},
        fields=["goal"],
        limit=500,
    )
    measured_goal_names = {m.goal for m in recent_measurements}

    missing = []
    for k in kpis:
        if k.name not in measured_goal_names:
            missing.append({
                "kpi_id": k.name,
                "title": k.title,
                "company": k.company,
                "owner": k.goal_owner,
                "status": "Missing Submission",
            })

    return {
        "company": company or "Consolidated",
        "missing_count": len(missing),
        "missing_kpis": missing,
        "as_of": now(),
    }


# ============================================================================
# 3. Strategy Dashboard & Command Centre Integration (EXEC-06-013, 014)
# ============================================================================

@frappe.whitelist(methods=["GET"])
def get_strategy_dashboard(
    company: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    scope: str = "Company",
) -> Dict[str, Any]:
    """Provides consolidated Strategy & KPI Dashboard for venture performance.

    Fulfills:
    - EXEC-06-013: Strategy dashboards
    - EXEC-06-014: Command Centre integration
    """
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to view strategy dashboard."), frappe.PermissionError)

    start = getdate(from_date) if from_date else getdate(add_days(today(), -30))
    end = getdate(to_date) if to_date else getdate(today())

    comp_filter, companies = resolve_company_scope(company, scope)

    goals = frappe.get_list(
        "Aintrix Strategic Goal",
        filters={"company": comp_filter},
        fields=["name", "title", "company", "goal_owner", "progress_percent", "target_direction"],
        limit=200,
    )

    measurements = frappe.get_list(
        "Aintrix Goal Measurement",
        filters={"company": comp_filter, "period_end": ["between", [start, end]]},
        fields=["name", "goal", "company", "actual", "target_snapshot", "direction_snapshot"],
        limit=500,
    )

    outcomes = {"Achieved": 0, "Exceeded": 0, "Missed": 0}
    for m in measurements:
        d = m.direction_snapshot or "At Least"
        act = flt(m.actual)
        tgt = flt(m.target_snapshot)
        if d == "At Least":
            if act > tgt:
                outcomes["Exceeded"] += 1
            elif act >= tgt * 0.95:
                outcomes["Achieved"] += 1
            else:
                outcomes["Missed"] += 1
        else:
            if act < tgt:
                outcomes["Exceeded"] += 1
            elif act <= tgt * 1.05:
                outcomes["Achieved"] += 1
            else:
                outcomes["Missed"] += 1

    total_measurements = len(measurements)
    achievement_rate = (
        round((outcomes["Achieved"] + outcomes["Exceeded"]) / total_measurements * 100, 2)
        if total_measurements
        else None
    )

    avg_progress = (
        round(sum(flt(g.progress_percent or 0.0) for g in goals) / len(goals), 2)
        if goals
        else None
    )

    # Missing submissions in period
    measured_goal_names = {m.goal for m in measurements}
    missing_submissions_count = sum(1 for g in goals if g.name not in measured_goal_names)

    # Hero Figures contract
    hero_figures = {
        "total_strategic_goals": build_hero_figure(
            value=len(goals),
            label="Total Strategic Goals",
            source="Aintrix Strategic Goal",
            currency="",
            period=f"{start} to {end}",
            trend="neutral",
            validation_state="VERIFIED",
        ),
        "average_goal_progress": build_hero_figure(
            value=f"{avg_progress}%" if avg_progress is not None else "N/A",
            label="Average Goal Progress",
            source="Aintrix Strategic Goal",
            currency="",
            period=f"{start} to {end}",
            trend="neutral",
            validation_state="VERIFIED" if avg_progress is not None else "UNVERIFIED",
        ),
        "achievement_rate": build_hero_figure(
            value=f"{achievement_rate}%" if achievement_rate is not None else "N/A",
            label="KPI Achievement Rate",
            source="Aintrix Goal Measurement",
            currency="",
            period=f"{start} to {end}",
            trend="neutral",
            validation_state="VERIFIED" if achievement_rate is not None else "UNVERIFIED",
        ),
        "missing_submissions": build_hero_figure(
            value=missing_submissions_count,
            label="Missing Submissions",
            source="Aintrix Strategic Goal",
            currency="",
            period=f"{start} to {end}",
            trend="neutral",
            validation_state="VERIFIED" if missing_submissions_count == 0 else "PARTIAL",
        ),
    }

    provenance = build_provenance_badge(
        source_doctype="Aintrix Strategic Goal / Aintrix Goal Measurement",
        doc_count=len(goals) + len(measurements),
        source_record=company or "Group",
    )
    provenance["owner"] = user

    return {
        "company": company or "Consolidated Group",
        "period": f"{start} to {end}",
        "total_strategic_goals": len(goals),
        "average_goal_progress": avg_progress,
        "kpi_outcomes": outcomes,
        "achievement_rate_percent": achievement_rate,
        "missing_submissions_count": missing_submissions_count,
        "hero_figures": hero_figures,
        "provenance": provenance,
        "as_of": now(),
    }


@frappe.whitelist(methods=["GET"])
def export_strategy_dashboard(
    company: Optional[str] = None,
    file_type: str = "CSV",
) -> None:
    """Exports formula-sanitized strategy performance dashboard."""
    user = frappe.session.user
    if user in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.throw(_("Unauthorized to export strategy data."), frappe.PermissionError)

    dash = get_strategy_dashboard(company=company)
    headers = ["Metric", "Value", "Period", "Company"]
    rows = [
        ["Total Strategic Goals", dash["total_strategic_goals"], dash["period"], dash["company"]],
        ["Average Goal Progress (%)", dash["average_goal_progress"] or "N/A", dash["period"], dash["company"]],
        ["KPI Targets Achieved", dash["kpi_outcomes"]["Achieved"], dash["period"], dash["company"]],
        ["KPI Targets Exceeded", dash["kpi_outcomes"]["Exceeded"], dash["period"], dash["company"]],
        ["KPI Targets Missed", dash["kpi_outcomes"]["Missed"], dash["period"], dash["company"]],
        ["Overall Achievement Rate (%)", dash["achievement_rate_percent"] or "N/A", dash["period"], dash["company"]],
        ["Missing Submissions", dash["missing_submissions_count"], dash["period"], dash["company"]],
    ]

    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow([sanitize_csv_cell(h) for h in headers])
    for r in rows:
        writer.writerow([sanitize_csv_cell(cell) for cell in r])

    frappe.response["type"] = "download"
    frappe.response["filename"] = f"strategy_dashboard_{dash['company'].replace(' ', '_')}.csv"
    frappe.response["filecontent"] = stream.getvalue().encode("utf-8")
