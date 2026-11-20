"""Inspect native synthetic organization records without inferring capacity."""

import frappe

from aintrix_os.lab_reporting import company_scope
from aintrix_os.lab_reporting import reporting_dates
from aintrix_os.person_capacity import summarize_windows, effective_windows


@frappe.whitelist(methods=["GET"])
def get_directory(company, department=None, from_date=None, to_date=None):
    company_scope(company)
    for doctype in ("Employee", "Department", "Aintrix Capacity Allocation"):
        frappe.has_permission(doctype, "read", throw=True)
    departments = frappe.get_list(
        "Department", filters={"company": company},
        fields=["name", "department_name", "parent_department", "is_group"],
        order_by="lft asc", limit=0,
    )
    if department and department not in {row.name for row in departments}:
        raise frappe.PermissionError
    filters = {"company": company}
    if department:
        filters["department"] = department
    employees = frappe.get_list(
        "Employee", filters=filters,
        fields=["name", "employee_name", "department", "reports_to", "status"],
        order_by="employee_name asc, name asc", limit=0,
    )
    allocation_filters = {"company": company}
    if from_date or to_date:
        start, end = reporting_dates(from_date, to_date)
        allocation_filters.update({"period_start": ["<=", end], "period_end": [">=", start]})
    else:
        start = end = None
    if department:
        allocation_filters["department"] = department
    allocations = frappe.get_list(
        "Aintrix Capacity Allocation", filters=allocation_filters,
        fields=["name", "project", "capacity_pool", "period_start", "period_end",
                "capacity_hours", "allocated_hours", "utilization_percent", "employee", "department",
                "daily_capacity", "daily_allocated", "supersedes"],
        order_by="project asc, period_start asc, name asc", limit=0,
    )
    allocation_history = allocations
    replacements = {row.supersedes: row.name for row in allocations if row.supersedes}
    for row in allocation_history:
        row.replaced_by = replacements.get(row.name)
        row.effective = row.name not in replacements
    allocations = effective_windows(allocations)
    people = []
    totals = {}
    if start:
        current_departments = {employee.name: employee.department for employee in employees}
        person_names = set(current_departments) | {row.employee for row in allocations if row.employee}
        for employee_name in sorted(person_names):
            rows = [row for row in allocations if row.employee == employee_name]
            summary = summarize_windows(rows, start, end) if rows else None
            people.append({"employee": employee_name, "department": current_departments.get(employee_name), "summary": summary})
            if summary:
                for recorded_department in {row.department for row in rows}:
                    recorded = summarize_windows([row for row in rows if row.department == recorded_department], start, end)
                    department_total = totals.setdefault(recorded_department, {"capacity_hours": 0, "allocated_hours": 0})
                    department_total["capacity_hours"] += recorded["capacity_hours"]
                    department_total["allocated_hours"] += recorded["allocated_hours"]
    return {"departments": departments, "employees": employees, "project_allocations": allocations, "allocation_history": allocation_history,
            "person_capacity": people, "department_capacity": totals}
