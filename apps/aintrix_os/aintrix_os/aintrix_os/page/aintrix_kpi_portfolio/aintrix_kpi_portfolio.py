"""Show approved lab observations without rewriting measurement history."""

import frappe

from aintrix_os.lab_reporting import company_scope, reporting_dates


def target_outcome(measurement):
    if measurement.direction_snapshot == "At Least":
        return "Met" if measurement.actual >= measurement.target_snapshot else "Below target"
    if measurement.direction_snapshot == "At Most":
        return "Met" if measurement.actual <= measurement.target_snapshot else "Above target"
    return "Direction unspecified"


@frappe.whitelist(methods=["GET"])
def get_portfolio(company, from_date, to_date):
    company_scope(company)
    start, end = reporting_dates(from_date, to_date)
    goals = frappe.get_list(
        "Aintrix Strategic Goal", filters={"company": company, "start_date": ["<=", end], "end_date": [">=", start]},
        fields=["name", "title", "parent_goal"], order_by="title asc, name asc", limit=0,
    )
    if not goals:
        return []
    measurements = frappe.get_list(
        "Aintrix Goal Measurement",
        filters={"company": company, "goal": ["in", [goal.name for goal in goals]], "period_end": ["<=", end]},
        fields=["name", "goal", "unit", "actual", "period_start", "period_end", "target_snapshot",
                "direction_snapshot", "supersedes"],
        order_by="period_end desc, period_start desc, creation desc, name desc", limit=0,
    )
    by_goal = {}
    for row in measurements:
        by_goal.setdefault(row.goal, []).append(row)
    for goal in goals:
        history = by_goal.get(goal.name, [])
        corrected = {row.supersedes for row in history if row.supersedes}
        goal.trend = [row for row in reversed(history) if row.name not in corrected and row.period_start >= start]
        current = next((row for row in history if row.period_start >= start), None)
        goal.current = current
        goal.previous = next((
            row for row in history if current and row.unit == current.unit and row.period_end < current.period_start
        ), None)
        goal.outcome = target_outcome(current) if current else "No measurement in period"
    return goals
