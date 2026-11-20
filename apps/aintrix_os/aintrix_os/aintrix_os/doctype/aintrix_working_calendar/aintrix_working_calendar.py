"""Immutable, explicitly selected synthetic capacity calendar versions."""
from math import isfinite
import frappe
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime
from aintrix_os.lab_reporting import require_lab_reporting


class AintrixWorkingCalendar(Document):
    def validate(self):
        require_lab_reporting()
        if not self.is_new():
            frappe.throw("Calendar versions are immutable. Record a new version.")
        if self.employee and self.department:
            frappe.throw("Select Employee scope or Department scope, not both. Leave both empty for aggregate Company scope.")
        for doctype, name in (("Employee", self.employee), ("Department", self.department)):
            if name:
                record = frappe.get_doc(doctype, name)
                record.check_permission("read")
                if record.company != self.company:
                    frappe.throw("Calendar scope must belong to its Company.")
        start, end = getdate(self.effective_from), getdate(self.effective_to)
        if end < start:
            frappe.throw("Calendar effective dates must be ordered.")
        if not self.days or len(self.days) > 3660:
            frappe.throw("Record between one and 3,660 explicit day capacities.")
        seen = set()
        for row in self.days:
            day = getdate(row.day)
            if day in seen or not start <= day <= end:
                frappe.throw("Calendar dates must be unique and within the effective interval.")
            if row.capacity_hours is None or not isfinite(row.capacity_hours) or row.capacity_hours < 0 or (self.employee and row.capacity_hours > 24):
                frappe.throw("Record nonnegative finite capacity; person scope is limited to 24 hours per day.")
            if row.is_exception and not (row.note or "").strip():
                frappe.throw("Record a reason for each calendar exception.")
            seen.add(day)
        self.version_number = 1
        if self.supersedes:
            original = frappe.get_doc(self.doctype, self.supersedes, for_update=True)
            original.check_permission("read")
            fields = ("calendar_identifier", "company", "employee", "department")
            if any((self.get(field) or "") != (original.get(field) or "") for field in fields) or (
                start, end
            ) != (getdate(original.effective_from), getdate(original.effective_to)):
                frappe.throw("A calendar version must retain identifier, scope and effective interval.")
            if frappe.db.exists(self.doctype, {"supersedes": original.name}):
                frappe.throw("This version has a replacement. Version the latest record.")
            self.version_number = original.version_number + 1
        self.recorded_at = now_datetime()

    def on_trash(self):
        frappe.throw("Calendar versions and recorded capacity history are retained.")
