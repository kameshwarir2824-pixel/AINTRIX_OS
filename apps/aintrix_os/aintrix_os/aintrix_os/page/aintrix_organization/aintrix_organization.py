"""Inspect native synthetic organization records without inferring capacity."""

import frappe

from aintrix_os.lab_reporting import company_scope


@frappe.whitelist(methods=["GET"])
def get_directory(company, department=None):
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
    allocations = frappe.get_list(
        "Aintrix Capacity Allocation", filters={"company": company},
        fields=["name", "project", "capacity_pool", "period_start", "period_end",
                "capacity_hours", "allocated_hours", "utilization_percent"],
        order_by="project asc, period_start asc, name asc", limit=0,
    )
    return {"departments": departments, "employees": employees, "project_allocations": allocations}
