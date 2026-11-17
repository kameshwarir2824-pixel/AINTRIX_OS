"""Keep restricted registry references out of publicly readable File records."""

import frappe
from frappe import _
from frappe.handler import upload_file
from frappe.utils import cint

PRIVATE_LAB_DOCTYPES = {
    "Aintrix Access Proposal",
    "Aintrix Agreement",
    "Aintrix Agreement Revision",
    "Aintrix Budget Scenario",
    "Aintrix Goal Measurement",
    "Aintrix Operations Issue",
    "Aintrix Proposal Expiry",
    "Aintrix Renewal Reminder",
    "Aintrix Strategic Goal",
}


class AgreementFilePrivacy:
    def before_insert(self):
        # File.before_insert writes bytes to disk before before_validate hooks run.
        if self.attached_to_doctype in PRIVATE_LAB_DOCTYPES:
            require_private_registry_file(self)
        return super().before_insert()

    def on_trash(self):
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
    if doctype not in PRIVATE_LAB_DOCTYPES:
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
    if doc.attached_to_doctype == "Aintrix Entity Profile" and not cint(doc.is_private):
        frappe.throw(_("Attachments linked to an entity profile must be private."))
    if doc.attached_to_doctype in PRIVATE_LAB_DOCTYPES and not cint(doc.is_private):
        deny_public_lab_file(doc.attached_to_doctype)
    previous = doc.get_doc_before_save()
    if previous and previous.attached_to_doctype in PRIVATE_LAB_DOCTYPES:
        deny_finalized_agreement_file_change(previous)
        if (doc.attached_to_doctype, doc.attached_to_name) != (
            previous.attached_to_doctype, previous.attached_to_name
        ):
            frappe.throw(_("Lab register attachments cannot be detached or moved."))
