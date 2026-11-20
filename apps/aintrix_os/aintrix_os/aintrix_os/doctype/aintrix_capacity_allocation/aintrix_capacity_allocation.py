"""Synthetic project capacity windows with native ERPNext Project links."""

from math import isfinite

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime

from aintrix_os.lab_commercial import SITE
from aintrix_os.person_capacity import summarize_windows, effective_windows


class AintrixCapacityAllocation(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            raise frappe.PermissionError
        start, end = getdate(self.period_start), getdate(self.period_end)
        if end < start:
            frappe.throw(_("Period End must be on or after Period Start."))
        previous = self.get_doc_before_save()
        original = None
        if previous and previous.employee:
            frappe.throw(_("Person allocations are retained unchanged. Record a new non-overlapping window."))
        if previous and self.employee:
            frappe.throw(_("Create a new record for a person allocation."))
        if self.supersedes:
            if previous:
                frappe.throw(_("Correction records are immutable."))
            original = frappe.get_doc(self.doctype, self.supersedes, for_update=True)
            original.check_permission("read")
            if not original.employee or any(self.get(field) != original.get(field) for field in ("company", "employee", "project")):
                frappe.throw(_("A correction must retain the original person, Company and Project."))
            if (start, end) != (getdate(original.period_start), getdate(original.period_end)):
                frappe.throw(_("A correction retains the original inclusive date interval."))
            if not (self.correction_reason or "").strip():
                frappe.throw(_("Record a correction reason."))
            if frappe.db.get_value(self.doctype, {"supersedes": original.name}, "name", for_update=True):
                frappe.throw(_("This allocation is already corrected. Correct its latest replacement."))
        if self.employee:
            employee = frappe.get_doc("Employee", self.employee, for_update=True)
            employee.check_permission("read")
            if employee.company != self.company or employee.status != "Active" or not employee.department:
                frappe.throw(_("Select an Active synthetic Employee with a Department in this Company."))
            if frappe.db.get_value("Department", employee.department, "company") != self.company:
                frappe.throw(_("Employee Department must belong to the allocation Company."))
            if not all(value is not None and isfinite(value) for value in (self.daily_capacity, self.daily_allocated)) or not (
                0 < self.daily_capacity <= 24 and 0 <= self.daily_allocated <= self.daily_capacity
                and (original or self.daily_allocated > 0)
            ):
                frappe.throw(_("Daily hours must fit positive capacity up to 24; only corrections may allocate zero."))
            self.department = original.department if original else employee.department
            if frappe.db.get_value("Department", self.department, "company") != self.company:
                frappe.throw(_("Recorded Department must belong to the allocation Company."))
            self.capacity_pool = f"Employee {employee.name}"
            days = (end - start).days + 1
            self.capacity_hours = self.daily_capacity * days
            self.allocated_hours = self.daily_allocated * days
            rows = frappe.get_all(self.doctype, filters={
                "employee": employee.name, "period_start": ["<=", end], "period_end": [">=", start],
            }, fields=["name", "supersedes", "period_start", "period_end", "daily_capacity", "daily_allocated", "department"])
            active = effective_windows([*rows, self])
            if any(row.department != self.department for row in active):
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
        duplicates = frappe.get_all(self.doctype, filters={
            "project": self.project, "capacity_pool": self.capacity_pool,
            "period_start": ["<=", end], "period_end": [">=", start], "name": ["!=", self.name or ""],
        }, fields=["name", "supersedes"])
        if any(row.name != self.name for row in effective_windows([*duplicates, self])):
            frappe.throw(_("The capacity pool already has an overlapping allocation in this Project."))
        self.utilization_percent = self.allocated_hours / self.capacity_hours * 100
        if previous:
            self.recorded_at = previous.recorded_at
            self.calculation_snapshot = previous.calculation_snapshot
        else:
            self.recorded_at = now_datetime()
            fields = ("name", "company", "employee", "department", "project", "period_start", "period_end",
                      "daily_capacity", "daily_allocated", "capacity_hours", "allocated_hours")
            self.calculation_snapshot = frappe.as_json({"original": {field: original.get(field) for field in fields} if original else None,
                                                       "recorded": {field: self.get(field) for field in fields}})

    def on_trash(self):
        frappe.throw(_("Capacity allocation history is retained."))
