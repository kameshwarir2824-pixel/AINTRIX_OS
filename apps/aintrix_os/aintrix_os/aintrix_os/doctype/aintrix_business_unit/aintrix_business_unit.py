"""Aintrix Business Unit - Operational hierarchy unit within a legal entity Company."""

import re

import frappe
from frappe import _
from frappe.model.document import Document

UNIT_CODE_REGEX = re.compile(r"^[A-Z][A-Z0-9-]{1,23}$")


class AintrixBusinessUnit(Document):
    def validate(self):
        self.validate_unit_code()
        self.validate_company()
        self.validate_parent_hierarchy()
        self.validate_legal_entity_separation()

    def validate_unit_code(self):
        if not UNIT_CODE_REGEX.match(self.unit_code or ""):
            frappe.throw(
                _("Unit code must be 2–24 uppercase letters, digits or hyphens and start with a letter.")
            )

    def validate_company(self):
        if not self.company or not frappe.db.exists("Company", self.company):
            frappe.throw(_("Select an existing ERPNext Company."))

        previous = self.get_doc_before_save()
        if previous and (previous.company != self.company or previous.unit_code != self.unit_code):
            frappe.throw(_("Company and unit code are immutable after creation."))

    def validate_parent_hierarchy(self):
        if not self.parent_business_unit:
            return

        if self.parent_business_unit == self.name or self.parent_business_unit == self.unit_code:
            frappe.throw(_("A Business Unit cannot be its own parent."))

        parent_doc = frappe.db.get_value(
            "Aintrix Business Unit",
            self.parent_business_unit,
            ["company", "is_group", "status"],
            as_dict=True,
        )
        if not parent_doc:
            frappe.throw(_("Parent Business Unit {0} does not exist.").format(self.parent_business_unit))

        if parent_doc.company != self.company:
            frappe.throw(
                _("Parent Business Unit belongs to {0}, which does not match this unit's company {1}.").format(
                    parent_doc.company, self.company
                )
            )

        # Detect cycle
        curr = self.parent_business_unit
        visited = {self.name or self.unit_code}
        while curr:
            if curr in visited:
                frappe.throw(_("Circular hierarchy detected in Business Unit parenting: {0}.").format(curr))
            visited.add(curr)
            curr = frappe.db.get_value("Aintrix Business Unit", curr, "parent_business_unit")

    def validate_legal_entity_separation(self):
        """Enforces SRS-CLAUSE-0018/0019: Business unit is strictly operational, never a separate company."""
        if frappe.db.exists("Company", self.unit_name):
            frappe.throw(
                _("A Business Unit cannot share a name with an incorporated Company. Keep legal entities distinct.")
            )

    def on_trash(self):
        frappe.throw(_("Business Units are retained structural records. Set status to Inactive or Archived instead."))
