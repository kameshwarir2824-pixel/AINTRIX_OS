"""Synthetic project capacity windows with native ERPNext Project links."""

from math import isfinite

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from aintrix_os.lab_commercial import SITE
from aintrix_os.person_capacity import summarize_windows


class AintrixCapacityAllocation(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            raise frappe.PermissionError
        start, end = getdate(self.period_start), getdate(self.period_end)
        if end < start:
            frappe.throw(_("Period End must be on or after Period Start."))
        previous = self.get_doc_before_save()
        if previous and previous.employee:
            frappe.throw(_("Person allocations are retained unchanged. Record a new non-overlapping window."))
        if previous and self.employee:
            frappe.throw(_("Create a new record for a person allocation."))
        if self.employee:
            employee = frappe.get_doc("Employee", self.employee, for_update=True)
            employee.check_permission("read")
            if employee.company != self.company or employee.status != "Active" or not employee.department:
                frappe.throw(_("Select an Active synthetic Employee with a Department in this Company."))
            if frappe.db.get_value("Department", employee.department, "company") != self.company:
                frappe.throw(_("Employee Department must belong to the allocation Company."))
            if not all(value is not None and isfinite(value) for value in (self.daily_capacity, self.daily_allocated)) or not (
                0 < self.daily_allocated <= self.daily_capacity <= 24
            ):
                frappe.throw(_("Daily allocated hours must be positive and within daily capacity, up to 24 hours."))
            self.department = employee.department
            self.capacity_pool = f"Employee {employee.name}"
            days = (end - start).days + 1
            self.capacity_hours = self.daily_capacity * days
            self.allocated_hours = self.daily_allocated * days
            rows = frappe.get_all(self.doctype, filters={
                "employee": employee.name, "period_start": ["<=", end], "period_end": [">=", start],
            }, fields=["period_start", "period_end", "daily_capacity", "daily_allocated", "department"])
            if any(row.department != self.department for row in rows):
                frappe.throw(_("Overlapping person windows must use the same recorded Department."))
            if summarize_windows([*rows, self], start, end)["conflict"]:
                frappe.throw(_("Overlapping daily allocations exceed capacity or use inconsistent daily capacity."))
        self.capacity_pool = (self.capacity_pool or "").strip()
        if not self.capacity_pool:
            frappe.throw(_("Enter a synthetic capacity pool."))
        if not all(value is not None and isfinite(value) for value in (self.capacity_hours, self.allocated_hours)) or not (
            0 <= self.allocated_hours <= self.capacity_hours and self.capacity_hours > 0
        ):
            frappe.throw(_("Allocated hours must be between zero and the positive available hours."))
        project = frappe.get_doc("Project", self.project, for_update=True)
        project.check_permission("read")
        if project.company != self.company:
            frappe.throw(_("Project must belong to the allocation Company."))
        if frappe.db.get_value(self.doctype, filters={
            "project": self.project, "capacity_pool": self.capacity_pool,
            "period_start": ["<=", end], "period_end": [">=", start], "name": ["!=", self.name or ""],
        }, fieldname="name", for_update=True):
            frappe.throw(_("The capacity pool already has an overlapping allocation in this Project."))
        self.utilization_percent = self.allocated_hours / self.capacity_hours * 100

    def on_trash(self):
        frappe.throw(_("Capacity allocation history is retained."))
