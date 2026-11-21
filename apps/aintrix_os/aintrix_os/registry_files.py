"""Keep restricted registry references out of publicly readable File records."""

import frappe
from frappe import _
from frappe.handler import upload_file
from frappe.utils import cint

PRIVATE_LAB_DOCTYPES = {
    "Aintrix Working Calendar",
    "Aintrix Financial Import",
    "Aintrix Calendar Day",
    "Aintrix Access Proposal",
    "Aintrix Agreement",
    "Aintrix Agreement Revision",
    "Aintrix Budget Scenario",
    "Aintrix Candidate Record",
    "Aintrix Capacity Allocation",
    "Aintrix Compliance Obligation",
    "Aintrix Compliance Reminder",
    "Aintrix Continuity Record",
    "Aintrix Decision Record",
    "Aintrix Funding Request",
    "Aintrix Goal Measurement",
    "Aintrix Meeting Record",
    "Aintrix Mock Signature",
    "Aintrix Operations Issue",
    "Aintrix Performance Review",
    "Aintrix Proposal Expiry",
    "Aintrix Renewal Reminder",
    "Aintrix Strategic Goal",
    "Aintrix Summary Audit",
    "Aintrix Vendor Review",
}


def private_lab_record(doctype):
    return doctype in PRIVATE_LAB_DOCTYPES or (
        frappe.local.site == "aintrix-phase2-workflow.localhost"
        and doctype in {"Employee", "Lead", "Opportunity", "Supplier", "Material Request", "Supplier Quotation"}
    )


class AgreementFilePrivacy:
    def before_insert(self):
        # File.before_insert writes bytes to disk before before_validate hooks run.
        if private_lab_record(self.attached_to_doctype):
            require_private_registry_file(self)
        return super().before_insert()

    def on_trash(self):
        from aintrix_os.financial_import import protect_staged_source
        protect_staged_source(self, deleting=True)
        deny_finalized_agreement_file_change(self)
        return super().on_trash()


def deny_finalized_agreement_file_change(doc):
    if (
        doc.attached_to_doctype == "Aintrix Agreement"
        and frappe.db.exists("DocType", "Aintrix Agreement Revision")
        and frappe.db.exists("Aintrix Agreement Revision", {"document_file": doc.name})
    ):
        frappe.throw(_("Files referenced by finalized Agreement revisions are immutable."))


@frappe.whitelist(allow_guest=True, methods=["POST"])
def upload_private_agreement_file():
    require_private_agreement_upload()
    return upload_file()


def guard_v2_agreement_upload():
    if frappe.request.path == "/api/v2/method/upload_file":
        require_private_agreement_upload()


def require_private_agreement_upload():
    doctype = frappe.form_dict.doctype
    if not private_lab_record(doctype):
        return
    if frappe.session.user != "Administrator" or frappe.local.site != "aintrix-phase2-workflow.localhost":
        raise frappe.PermissionError
    if not cint(frappe.form_dict.is_private):
        deny_public_lab_file(doctype)


def deny_public_lab_file(doctype):
    if doctype == "Aintrix Agreement":
        frappe.throw(_("Attachments linked to an agreement must be private."))
    frappe.throw(_("Attachments linked to lab registers must be private."))


def require_private_registry_file(doc, method=None):
    from aintrix_os.financial_import import protect_staged_source
    protect_staged_source(doc)
    if doc.attached_to_doctype == "Aintrix Entity Profile" and not cint(doc.is_private):
        frappe.throw(_("Attachments linked to an entity profile must be private."))
    if private_lab_record(doc.attached_to_doctype) and not cint(doc.is_private):
        deny_public_lab_file(doc.attached_to_doctype)
    previous = doc.get_doc_before_save()
    if previous and private_lab_record(previous.attached_to_doctype):
        deny_finalized_agreement_file_change(previous)
        if (doc.attached_to_doctype, doc.attached_to_name) != (
            previous.attached_to_doctype, previous.attached_to_name
        ):
            frappe.throw(_("Lab register attachments cannot be detached or moved."))
