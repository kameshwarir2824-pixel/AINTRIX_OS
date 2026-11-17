"""Bounded and permission-aware synthetic module search."""

import frappe
from frappe import _

from aintrix_os.lab_reporting import company_scope


SEARCHABLE = {
    "Goals": ("Aintrix Strategic Goal", "title", "company"),
    "Agreements": ("Aintrix Agreement", "title", "company"),
    "Access proposals": ("Aintrix Access Proposal", "name", "company"),
    "Operations": ("Aintrix Operations Issue", "title", "company"),
    "Opportunities": ("Opportunity", "contact_display", "company"),
    "Compliance": ("Aintrix Compliance Obligation", "title", "company"),
    "Meetings": ("Aintrix Meeting Record", "title", "company"),
    "Funding": ("Aintrix Funding Request", "name", "source_company"),
}


@frappe.whitelist(methods=["GET"])
def lookup(company, text, module="All"):
    company_scope(company)
    text = text.strip()
    if not 2 <= len(text) <= 100 or module not in ("All", *SEARCHABLE):
        frappe.throw(_("Enter 2–100 characters and choose a module."))
    term = "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    result = []
    for label, (doctype, title, company_field) in SEARCHABLE.items():
        if module not in ("All", label) or not frappe.db.exists("DocType", doctype) or not frappe.has_permission(doctype, "read"):
            continue
        fields = ["name"] if title == "name" else ["name", title]
        rows = frappe.get_list(
            doctype, filters={company_field: company}, or_filters={"name": ["like", term], title: ["like", term]},
            fields=fields, order_by="modified desc, name desc", limit=8,
        )
        if rows:
            result.append({"module": label, "doctype": doctype, "rows": [
                {"name": row.name, "title": row.get(title) or row.name} for row in rows
            ]})
    return result
