"""Preserve the synthetic lab boundary when using native commercial records."""

from math import isfinite

import frappe
from frappe import _


SITE = "aintrix-phase2-workflow.localhost"


def query_condition(user=None):
    if frappe.local.site == SITE and (user or frappe.session.user) != "Administrator":
        return "1=0"


def has_document_permission(doc, user=None, permission_type=None):
    if frappe.local.site == SITE and (user or frappe.session.user) != "Administrator":
        return False


def validate_crm(doc, method=None):
    if frappe.local.site != SITE:
        return
    if frappe.session.user != "Administrator":
        raise frappe.PermissionError
    if not doc.company:
        frappe.throw(_("Select a Company for the synthetic CRM record."))
    if doc.doctype == "Lead":
        if doc.email_id and not doc.email_id.endswith("@example.invalid"):
            frappe.throw(_("Use a synthetic prospect address."))
        previous = doc.get_doc_before_save()
        if previous and previous.company != doc.company:
            frappe.throw(_("Lead Company cannot change after creation."))
        return
    if doc.opportunity_from != "Lead" or frappe.db.get_value("Lead", doc.party_name, "company") != doc.company:
        frappe.throw(_("Select a Lead in the same Company."))
    if doc.probability is None or not isfinite(doc.probability) or not 0 <= doc.probability <= 100:
        frappe.throw(_("Probability must be between 0 and 100."))
    if doc.opportunity_amount is None or not isfinite(doc.opportunity_amount) or doc.opportunity_amount < 0:
        frappe.throw(_("Opportunity value must be finite and nonnegative."))


def validate_purchase_draft(doc, method=None):
    if frappe.local.site == SITE and (doc.doctype == "Supplier Quotation" or doc.material_request_type == "Purchase"):
        if frappe.session.user != "Administrator":
            raise frappe.PermissionError
        if method == "before_submit":
            frappe.throw(_("Purchase requests and supplier quotations remain in draft in the synthetic lab."))


def validate_employee(doc, method=None):
    if frappe.local.site != SITE:
        return
    if frappe.session.user != "Administrator":
        raise frappe.PermissionError
    if not (doc.first_name or "").startswith("Synthetic "):
        frappe.throw(_("Use a Synthetic employee fixture name."))
    if doc.department and frappe.db.get_value("Department", doc.department, "company") != doc.company:
        frappe.throw(_("Department must belong to the Employee Company."))
    previous = doc.get_doc_before_save()
    if previous and previous.company != doc.company:
        frappe.throw(_("Employee Company is fixed after creation."))
    # Locking the Company serializes reporting-link edits across its synthetic directory.
    frappe.get_doc("Company", doc.company, for_update=True)
    visited = {doc.name}
    manager = doc.reports_to
    while manager:
        if manager in visited:
            frappe.throw(_("Employee reporting relationships cannot contain a cycle."))
        visited.add(manager)
        row = frappe.db.get_value("Employee", manager, ["company", "reports_to"], as_dict=True)
        if not row or row.company != doc.company:
            frappe.throw(_("Manager must belong to the Employee Company."))
        manager = row.reports_to
