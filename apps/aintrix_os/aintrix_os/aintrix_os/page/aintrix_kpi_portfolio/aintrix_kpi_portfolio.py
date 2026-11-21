"""Show approved lab observations without rewriting measurement history."""

import frappe
from decimal import Decimal

from aintrix_os.lab_reporting import company_scope, reporting_dates
from aintrix_os.report_exports import download_report


def aggregate_children(parent, children, rule):
    if rule != "Synthetic Sum":
        return {"available": False, "reason": "No aggregation rule selected"}
    if not parent.company or any(child.company != parent.company or
            (child.current and child.current.company != parent.company) for child in children):
        return {"available": False, "reason": "Incompatible or unspecified Company"}
    if any(not child.current for child in children):
        return {"available": False, "reason": "Missing child measurement"}
    keys = {(child.metric, child.current.unit, child.current.period_start, child.current.period_end,
             child.current.direction_snapshot) for child in children}
    if len(keys) != 1:
        return {"available": False, "reason": "Incompatible KPI definition, unit, period or direction"}
    metric, unit, start, end, direction = next(iter(keys))
    if not metric or not unit or direction not in ("At Least", "At Most"):
        return {"available": False, "reason": "KPI definition, unit or direction unspecified"}
    if (parent.metric, parent.measurement_unit, parent.target_direction) != (metric, unit, direction):
        return {"available": False, "reason": "Parent KPI definition, unit or direction differs"}
    return {"available": True, "rule": rule, "actual": sum((Decimal(str(child.current.actual)) for child in children), Decimal(0)),
            "unit": unit, "period_start": start, "period_end": end,
            "sources": [child.current.name for child in children]}


def target_outcome(measurement):
    if measurement.direction_snapshot == "At Least":
        return "Met" if measurement.actual >= measurement.target_snapshot else "Below target"
    if measurement.direction_snapshot == "At Most":
        return "Met" if measurement.actual <= measurement.target_snapshot else "Above target"
    return "Direction unspecified"


@frappe.whitelist(methods=["GET"])
def get_portfolio(company, from_date, to_date, aggregation="Separate"):
    company_scope(company)
    if aggregation not in ("Separate", "Synthetic Sum"):
        frappe.throw("Select a supported synthetic aggregation rule.")
    start, end = reporting_dates(from_date, to_date)
    goals = frappe.get_list(
        "Aintrix Strategic Goal", filters={"company": company, "start_date": ["<=", end], "end_date": [">=", start]},
        fields=["name", "title", "company", "parent_goal", "metric", "measurement_unit", "target_direction"], order_by="title asc, name asc", limit=0,
    )
    if not goals:
        return []
    measurements = frappe.get_list(
        "Aintrix Goal Measurement",
        filters={"company": company, "goal": ["in", [goal.name for goal in goals]], "period_end": ["<=", end]},
        fields=["name", "company", "goal", "unit", "actual", "period_start", "period_end", "target_snapshot",
                "direction_snapshot", "supersedes"],
        order_by="period_end desc, period_start desc, creation desc, name desc", limit=0,
    )
    by_goal = {}
    for row in measurements:
        by_goal.setdefault(row.goal, []).append(row)
    hierarchy = frappe.get_list("Aintrix Strategic Goal", filters={"company": company}, fields=["name", "parent_goal"], limit=0)
    for goal in goals:
        history = by_goal.get(goal.name, [])
        corrected = {row.supersedes for row in history if row.supersedes}
        history = [row for row in history if row.name not in corrected]
        goal.trend = [row for row in reversed(history) if row.name not in corrected and row.period_start >= start]
        current = next((row for row in history if row.period_start >= start), None)
        goal.current = current
        goal.previous = next((
            row for row in history if current and row.unit == current.unit and
            row.direction_snapshot == current.direction_snapshot and row.period_end < current.period_start
        ), None)
        goal.outcome = target_outcome(current) if current else "No measurement in period"
    for goal in goals:
        children = [child for child in goals if child.parent_goal == goal.name]
        goal.children = [child.name for child in children]
        goal.aggregate = aggregate_children(goal, children, aggregation) if children else None
        all_children = [child.name for child in hierarchy if child.parent_goal == goal.name]
        if set(all_children) != set(goal.children):
            goal.children = all_children
            goal.aggregate = {"available": False, "reason": "Child goal outside selected period"}
    return goals


@frappe.whitelist(methods=["GET"])
def export_portfolio(company, from_date, to_date, aggregation="Separate", file_type="CSV"):
    goals = get_portfolio(company, from_date, to_date, aggregation)
    frappe.permissions.can_export("Aintrix Strategic Goal", raise_exception=True)
    frappe.permissions.can_export("Aintrix Goal Measurement", raise_exception=True)
    download_report("KPI Trends", ["Goal", "Parent", "Metric", "Measurement", "From", "To", "Unit", "Actual", "Target", "Direction"],
                    [[goal.name, goal.parent_goal, goal.metric, row.name, row.period_start, row.period_end,
                      row.unit, row.actual, row.target_snapshot, row.direction_snapshot]
                     for goal in goals for row in goal.trend], file_type)


@frappe.whitelist(methods=["GET"])
def compare_periods(company, from_date, to_date, previous_from, previous_to):
    company_scope(company)
    start, end = reporting_dates(from_date, to_date)
    prior_start, prior_end = reporting_dates(previous_from, previous_to)
    if prior_end >= start:
        frappe.throw("Select a previous period ending before the current period begins.")
    goals = get_portfolio(company, prior_start, end)
    comparisons = []
    for goal in goals:
        current = next((row for row in goal.trend if (row.period_start, row.period_end) == (start, end)), None)
        previous = next((row for row in goal.trend if (row.period_start, row.period_end) == (prior_start, prior_end)), None)
        reason = None
        if not current or not previous:
            reason = "Exact-period observation missing"
        elif end-start != prior_end-prior_start:
            reason = "Selected periods have different durations; no normalization rule applied"
        elif current.unit != previous.unit or current.direction_snapshot != previous.direction_snapshot:
            reason = "Incompatible unit or direction"
        elif current.direction_snapshot not in ("At Least", "At Most"):
            reason = "Direction unspecified"
        comparisons.append(dict(goal=goal.name, title=goal.title, metric=goal.metric, company=company,
            current=current, previous=previous, comparison_available=reason is None, reason=reason,
            actual_delta=Decimal(str(current.actual))-Decimal(str(previous.actual)) if reason is None else None,
            current_outcome=target_outcome(current) if current else "Unknown",
            previous_outcome=target_outcome(previous) if previous else "Unknown"))
    return dict(company=company, from_date=start, to_date=end, previous_from=prior_start, previous_to=prior_end,
        comparisons=comparisons, basis="Exact selected observation periods, effective corrections only. Delta is current minus previous. No cadence, rate normalization, missing zero, unlike-unit sum or target revision rewrite.")


@frappe.whitelist(methods=["GET"])
def export_periods(company, from_date, to_date, previous_from, previous_to, file_type="CSV"):
    report = compare_periods(company, from_date, to_date, previous_from, previous_to)
    frappe.permissions.can_export("Aintrix Strategic Goal", raise_exception=True)
    frappe.permissions.can_export("Aintrix Goal Measurement", raise_exception=True)
    rows = []
    for item in report["comparisons"]:
        current, previous = item["current"] or {}, item["previous"] or {}
        rows.append([company, item["goal"], item["metric"], previous_from, previous_to, previous.get("name"),
            previous.get("actual"), previous.get("unit"), previous.get("target_snapshot"), previous.get("direction_snapshot"),
            from_date, to_date, current.get("name"), current.get("actual"), current.get("unit"), current.get("target_snapshot"),
            current.get("direction_snapshot"), item["actual_delta"], item["reason"], report["basis"]])
    return download_report("Exact KPI period comparison", ["Company", "Goal", "Metric", "Previous from", "Previous to", "Previous source",
        "Previous actual", "Previous unit", "Previous target", "Previous direction", "Current from", "Current to", "Current source",
        "Current actual", "Current unit", "Current target", "Current direction", "Actual delta", "Unavailable reason", "Basis"], rows, file_type)
