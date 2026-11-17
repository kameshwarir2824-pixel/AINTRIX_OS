"""Synthetic project capacity windows with native ERPNext Project links."""

from math import isfinite

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from aintrix_os.lab_commercial import SITE


class AintrixCapacityAllocation(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            raise frappe.PermissionError
        start, end = getdate(self.period_start), getdate(self.period_end)
        if end < start:
            frappe.throw(_("Period End must be on or after Period Start."))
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
