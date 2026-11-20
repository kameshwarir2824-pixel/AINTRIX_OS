"""Day rows are inserted by their parent; direct child mutations are prohibited."""
import frappe
from frappe.model.document import Document


class AintrixCalendarDay(Document):
    def validate(self):
        frappe.throw("Record calendar day changes in a new parent calendar version.", frappe.PermissionError)

    def on_trash(self):
        frappe.throw("Calendar day history is retained.", frappe.PermissionError)
