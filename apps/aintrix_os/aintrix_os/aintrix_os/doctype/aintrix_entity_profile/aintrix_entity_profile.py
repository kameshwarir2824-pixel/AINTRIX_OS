"""Technical registry profile keyed to the canonical ERPNext Company."""

import re

import frappe
from frappe import _
from frappe.model.document import Document


class AintrixEntityProfile(Document):
    def validate(self):
        if not re.fullmatch(r"[A-Z][A-Z0-9-]{1,23}", self.entity_code or ""):
            frappe.throw(_("Entity code must be 2–24 uppercase letters, digits or hyphens and start with a letter."))
        if not self.company or not frappe.db.exists("Company", self.company):
            frappe.throw(_("Select an existing ERPNext Company."))

        previous = self.get_doc_before_save()
        if previous and (previous.company != self.company or previous.entity_code != self.entity_code):
            frappe.throw(_("Company and entity code are immutable after creation."))

    def on_trash(self):
        frappe.throw(_("Registry profiles are retained. Mark the profile inactive instead."))
