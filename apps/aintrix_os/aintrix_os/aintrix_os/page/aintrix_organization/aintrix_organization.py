"""Inspect native synthetic organization records without inferring capacity."""

import frappe
from decimal import Decimal

from aintrix_os.lab_reporting import company_scope
from aintrix_os.lab_reporting import reporting_dates
from aintrix_os.person_capacity import summarize_windows, effective_windows
from aintrix_os.report_exports import download_report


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
    company_totals = None
    projects = {}
    if start:
        days = (end - start).days + 1
        company_totals = dict(capacity_hours=Decimal(0), allocated_hours=Decimal(0),
            known_person_days=0, unknown_person_days=0, person_count=len(people), conflict=False)
        for person in people:
            summary = person["summary"]
            company_totals["unknown_person_days"] += summary["unknown_days"] if summary else days
            if summary:
                company_totals["known_person_days"] += summary["known_days"]
                company_totals["capacity_hours"] += summary["capacity_hours"]
                company_totals["allocated_hours"] += summary["allocated_hours"]
                company_totals["conflict"] |= summary["conflict"]
        company_totals["remaining_hours"] = company_totals["capacity_hours"] - company_totals["allocated_hours"]
        company_totals["complete_coverage"] = bool(people) and company_totals["unknown_person_days"] == 0
        for row in allocations:
            project = projects.setdefault(row.project, dict(project=row.project, allocated_person_hours=Decimal(0),
                employee_names=set(), source_names=[], pooled_window_count=0))
            project["source_names"].append(row.name)
            if row.employee:
                left, right = max(start, row.period_start), min(end, row.period_end)
                project["allocated_person_hours"] += Decimal(str(row.daily_allocated)) * ((right-left).days+1)
                project["employee_names"].add(row.employee)
            else:
                # Pooled totals have no authorized daily distribution.
                project["pooled_window_count"] += 1
        for project in projects.values():
            project["employee_names"] = sorted(project["employee_names"])
            project["source_names"].sort()
    return {"departments": departments, "employees": employees, "project_allocations": allocations, "allocation_history": allocation_history,
            "person_capacity": people, "department_capacity": totals, "company_capacity": company_totals,
            "project_capacity": sorted(projects.values(), key=lambda row: row["project"]),
            "from_date": start, "to_date": end, "company": company, "department_filter": department,
            "capacity_basis": "Explicit recorded person windows only. Missing days remain unknown; employee status is not an inferred schedule. Pooled totals are not prorated or added to person hours. Project capacity is shared across projects and is not summed per project."}


@frappe.whitelist(methods=["GET"])
def export_capacity(company, from_date, to_date, department=None, file_type="CSV"):
    report = get_directory(company, department, from_date, to_date)
    frappe.has_permission("Aintrix Capacity Allocation", "export", throw=True)
    rows = []
    for person in report["person_capacity"]:
        summary = person["summary"] or {}
        rows.append([company, department, from_date, to_date, "Person", person["employee"],
            summary.get("capacity_hours"), summary.get("allocated_hours"), summary.get("remaining_hours"),
            summary.get("known_days", 0), summary.get("unknown_days", (report["to_date"]-report["from_date"]).days+1),
            "", "", report["capacity_basis"]])
    for project in report["project_capacity"]:
        rows.append([company, department, from_date, to_date, "Project", project["project"], None,
            project["allocated_person_hours"], None, None, None, project["pooled_window_count"],
            "; ".join(project["source_names"]), report["capacity_basis"]])
    return download_report("Synthetic recorded resource capacity", ["Company", "Department filter", "From", "To", "Type", "Record",
        "Known capacity hours", "Allocated person hours", "Known remaining hours", "Known days", "Unknown days",
        "Unprorated pooled windows", "Allocation evidence", "Basis"], rows, file_type)
