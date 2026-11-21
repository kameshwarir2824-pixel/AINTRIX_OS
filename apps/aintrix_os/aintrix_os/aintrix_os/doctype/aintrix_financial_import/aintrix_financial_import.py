"""Immutable synthetic import validation evidence, separate from accounting."""
import frappe
from frappe.model.document import Document
from aintrix_os.lab_reporting import require_lab_reporting


class AintrixFinancialImport(Document):
    def validate(self):
        require_lab_reporting()
        if not frappe.flags.aintrix_financial_stage:
            raise frappe.PermissionError
        if not self.is_new():
            frappe.throw("Financial import validation evidence is immutable.")

    def on_trash(self):
        frappe.throw("Financial import validation history is retained.")
