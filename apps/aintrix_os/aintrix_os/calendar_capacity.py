"""Recorded calendar capacity; unknown dates never become implicit availability."""
from datetime import timedelta
from decimal import Decimal
import frappe
from frappe.utils import getdate
from aintrix_os.lab_reporting import company_scope, reporting_dates
from aintrix_os.person_capacity import effective_windows
from aintrix_os.report_exports import download_report


def calculate_days(calendar, allocations, start, end):
    known = {getdate(row.day): Decimal(str(row.capacity_hours)) for row in calendar.days}
    allocations = effective_windows(allocations)
    result = []
    day = getdate(start)
    while day <= getdate(end):
        capacity = known.get(day)
        allocated = sum((Decimal(str(row.daily_allocated)) for row in allocations
                         if getdate(row.period_start) <= day <= getdate(row.period_end)), Decimal(0))
        result.append({"date": day, "capacity_hours": capacity, "allocated_hours": allocated,
                       "remaining_hours": capacity-allocated if capacity is not None else None,
                       "conflict": allocated > capacity if capacity is not None else None})
        day += timedelta(days=1)
    return result


@frappe.whitelist(methods=["GET"])
def get_availability(company, calendar, from_date, to_date):
    company_scope(company)
    start, end = reporting_dates(from_date, to_date)
    if (end-start).days > 365:
        frappe.throw("Select at most 366 inclusive reporting days.")
    record = frappe.get_doc("Aintrix Working Calendar", calendar)
    record.check_permission("read")
    if record.company != company:
        raise frappe.PermissionError
    frappe.has_permission("Aintrix Capacity Allocation", "read", throw=True)
    filters = {"company": company, "employee": ["is", "set"], "period_start": ["<=", end], "period_end": [">=", start]}
    if record.employee:
        filters["employee"] = record.employee
    elif record.department:
        filters["department"] = record.department
    allocations = frappe.get_list("Aintrix Capacity Allocation", filters=filters,
        fields=["name", "supersedes", "period_start", "period_end", "daily_allocated"], limit=0)
    days = calculate_days(record, allocations, start, end)
    return {"calendar": record.name, "version": record.version_number,
            "replacement": frappe.db.get_value(record.doctype, {"supersedes": record.name}, "name"),
            "scope": "Employee" if record.employee else "Department aggregate" if record.department else "Company aggregate",
            "days": days, "known_days": sum(row["capacity_hours"] is not None for row in days),
            "unknown_days": sum(row["capacity_hours"] is None for row in days),
            "known_capacity_hours": sum((row["capacity_hours"] for row in days if row["capacity_hours"] is not None), Decimal(0)),
            "conflict_days": sum(row["conflict"] is True for row in days)}


@frappe.whitelist(methods=["GET"])
def export_availability(company, calendar, from_date, to_date, file_type="CSV"):
    result = get_availability(company, calendar, from_date, to_date)
    for doctype in ("Aintrix Working Calendar", "Aintrix Capacity Allocation"):
        frappe.permissions.can_export(doctype, raise_exception=True)
    download_report("Recorded Calendar Capacity", ["Date", "Recorded capacity", "Allocated person hours", "Remaining hours", "Conflict"],
        [[row["date"], row["capacity_hours"], row["allocated_hours"], row["remaining_hours"], str(row["conflict"])] for row in result["days"]], file_type)
