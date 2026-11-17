"""Record synthetic vendor reviews around native ERPNext supplier and request data."""

from hashlib import sha256
import json

import frappe
from frappe import _
from frappe.model.document import Document

from aintrix_os.lab_commercial import SITE


class AintrixVendorReview(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            raise frappe.PermissionError
        if not (self.review_owner or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic vendor review owner."))
        if not (self.notes or "").strip():
            frappe.throw(_("Enter review notes."))
        previous = self.get_doc_before_save()
        if previous and (previous.supplier, previous.company) != (self.supplier, self.company):
            frappe.throw(_("Company and Supplier are fixed after creation."))
        if self.purchase_request:
            request = frappe.get_doc("Material Request", self.purchase_request)
            request.check_permission("read")
            if request.company != self.company or request.material_request_type != "Purchase" or request.docstatus != 0:
                frappe.throw(_("Select a draft purchase request in the same Company."))
        self.review_key = sha256(json.dumps([self.company, self.supplier]).encode()).hexdigest()
        if frappe.db.exists(self.doctype, {"review_key": self.review_key, "name": ["!=", self.name or ""]}):
            frappe.throw(_("This Company already has a review for the Supplier."))

    def on_trash(self):
        frappe.throw(_("Vendor reviews are retained for audit."))
