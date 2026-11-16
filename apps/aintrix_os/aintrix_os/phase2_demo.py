"""Synthetic fixtures for the isolated Phase 2 Bench site."""

import frappe

SITE = "aintrix-phase2.localhost"
PROFILE = "Aintrix Entity Profile"
GROUP = "Demo Group"
ALPHA = "Demo Venture Alpha"
BETA = "Demo Venture Beta"
UNIT = "Demo Operational Unit"


def seed():
    if frappe.local.site != SITE or frappe.session.user != "Administrator":
        frappe.throw("Phase 2 fixtures require the isolated development site and Administrator.")

    # ERPNext's setup wizard normally seeds this native warehouse type.
    if not frappe.db.exists("Warehouse Type", "Transit"):
        frappe.get_doc(doctype="Warehouse Type", name="Transit").insert()

    for name, code, group, parent in (
        (GROUP, "DMG", 1, None),
        (ALPHA, "DMA", 0, GROUP),
        (BETA, "DMB", 0, GROUP),
    ):
        if not frappe.db.exists("Company", name):
            frappe.get_doc(
                doctype="Company", company_name=name, abbr=code, country="India",
                default_currency="INR", is_group=group, parent_company=parent,
            ).insert()
        company = frappe.get_doc("Company", name)
        if (company.abbr, company.is_group, company.parent_company or None) != (code, group, parent):
            frappe.throw(f"Unexpected existing synthetic Company: {name}")

        if not frappe.db.exists(PROFILE, code):
            frappe.get_doc(doctype=PROFILE, company=name, entity_code=code).insert()
        if frappe.db.get_value(PROFILE, code, "company") != name:
            frappe.throw(f"Unexpected existing synthetic profile: {code}")

    if not frappe.db.exists("Department", {"department_name": UNIT, "company": ALPHA}):
        frappe.get_doc(doctype="Department", department_name=UNIT, company=ALPHA).insert()

