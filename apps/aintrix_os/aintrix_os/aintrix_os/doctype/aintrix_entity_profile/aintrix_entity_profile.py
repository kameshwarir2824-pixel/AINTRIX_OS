"""Technical registry profile keyed to the canonical ERPNext Company."""

import re

import frappe
from frappe import _
from frappe.model.document import Document

PAN_REGEX = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
GSTIN_REGEX = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$")
CIN_REGEX = re.compile(r"^[LU][0-9]{5}[A-Z]{2}[0-9]{4}[A-Z]{3}[0-9]{6}$")


class AintrixEntityProfile(Document):
    def validate(self):
        if not re.fullmatch(r"[A-Z][A-Z0-9-]{1,23}", self.entity_code or ""):
            frappe.throw(_("Entity code must be 2–24 uppercase letters, digits or hyphens and start with a letter."))
        if not self.company or not frappe.db.exists("Company", self.company):
            frappe.throw(_("Select an existing ERPNext Company."))

        previous = self.get_doc_before_save()
        if previous and (previous.company != self.company or previous.entity_code != self.entity_code):
            frappe.throw(_("Company and entity code are immutable after creation."))

        self.validate_statutory_identifiers()

    def validate_statutory_identifiers(self):
        pan = getattr(self, "pan", None)
        if pan:
            self.pan = pan.strip().upper()
            if not PAN_REGEX.match(self.pan):
                frappe.throw(_("Invalid PAN format. Must be 5 letters, 4 digits, and 1 letter (e.g. ABCDE1234F)."))

        gstin = getattr(self, "gstin", None)
        if gstin:
            self.gstin = gstin.strip().upper()
            if not GSTIN_REGEX.match(self.gstin):
                frappe.throw(_("Invalid GSTIN format. Must be 15 alphanumeric characters matching Indian GST specification."))

        cin = getattr(self, "cin", None)
        if cin:
            self.cin = cin.strip().upper()
            if not CIN_REGEX.match(self.cin):
                frappe.throw(_("Invalid CIN format. Must be 21 characters matching Indian Corporate Identification Number (e.g. U72900KA2024PTC123456)."))

        tan = getattr(self, "tan", None)
        if tan:
            self.tan = tan.strip().upper()

    def get_masked_profile(self, user=None):
        """Returns statutory profile with sensitive banking and tax identifiers masked for non-administrators."""
        user = user or frappe.session.user
        roles = frappe.get_roles(user) if user else []
        is_privileged = user == "Administrator" or "System Manager" in roles

        doc_dict = self.as_dict()
        if not is_privileged:
            if doc_dict.get("pan"):
                doc_dict["pan"] = doc_dict["pan"][:2] + "XXXXX" + doc_dict["pan"][-2:]
            if doc_dict.get("cin"):
                doc_dict["cin"] = doc_dict["cin"][:4] + "XXXXXXXXXXXX" + doc_dict["cin"][-4:]
            if doc_dict.get("bank_accounts_reference"):
                doc_dict["bank_accounts_reference"] = "[REDACTED - PRIVILEGED ACCESS ONLY]"
        return doc_dict

    def on_trash(self):
        frappe.throw(_("Registry profiles are retained. Mark the profile inactive instead."))
