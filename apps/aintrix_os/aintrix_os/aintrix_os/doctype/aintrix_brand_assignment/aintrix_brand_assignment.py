"""Aintrix Brand Assignment - Governed brand ownership under an incorporated Company."""

import frappe
from frappe import _
from frappe.model.document import Document


class AintrixBrandAssignment(Document):
    def validate(self):
        self.validate_company()
        self.validate_business_unit()
        self.validate_legal_entity_separation()

    def validate_company(self):
        if not self.company or not frappe.db.exists("Company", self.company):
            frappe.throw(_("Select an existing ERPNext Company."))

        previous = self.get_doc_before_save()
        if previous and previous.company != self.company:
            frappe.throw(_("Company is immutable after brand assignment creation."))

    def validate_business_unit(self):
        if not self.business_unit:
            return

        bu_company = frappe.db.get_value("Aintrix Business Unit", self.business_unit, "company")
        if not bu_company:
            frappe.throw(_("Business Unit {0} does not exist.").format(self.business_unit))
        if bu_company != self.company:
            frappe.throw(
                _("Business Unit {0} belongs to company {1}, not brand owner {2}.").format(
                    self.business_unit, bu_company, self.company
                )
            )

    def validate_legal_entity_separation(self):
        """Enforces SRS-CLAUSE-0019: A brand must not automatically be treated as a separate company."""
        if frappe.db.exists("Company", self.brand_name):
            frappe.throw(
                _("A brand cannot share an identity with an incorporated Company. Brands are commercial assets, not legal entities.")
            )

    def on_trash(self):
        frappe.throw(_("Brand assignments are retained commercial assets. Mark as Retired instead."))
