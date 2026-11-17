"""Keep restricted registry references out of publicly readable File records."""

import frappe
from frappe import _
from frappe.handler import upload_file
from frappe.utils import cint


class AgreementFilePrivacy:
    def before_insert(self):
        # File.before_insert writes bytes to disk before before_validate hooks run.
        if self.attached_to_doctype == "Aintrix Agreement":
            require_private_registry_file(self)
        return super().before_insert()


@frappe.whitelist(allow_guest=True, methods=["POST"])
def upload_private_agreement_file():
    require_private_agreement_upload()
    return upload_file()


def guard_v2_agreement_upload():
    if frappe.request.path == "/api/v2/method/upload_file":
        require_private_agreement_upload()


def require_private_agreement_upload():
    if frappe.form_dict.doctype != "Aintrix Agreement":
        return
    if frappe.session.user != "Administrator" or frappe.local.site != "aintrix-phase2-workflow.localhost":
        raise frappe.PermissionError
    if not cint(frappe.form_dict.is_private):
        frappe.throw(_("Attachments linked to an agreement must be private."))


def require_private_registry_file(doc, method=None):
    if doc.attached_to_doctype == "Aintrix Entity Profile" and not cint(doc.is_private):
        frappe.throw(_("Attachments linked to an entity profile must be private."))
    if doc.attached_to_doctype == "Aintrix Agreement" and not cint(doc.is_private):
        frappe.throw(_("Attachments linked to an agreement must be private."))
    previous = doc.get_doc_before_save()
    if previous and previous.attached_to_doctype == "Aintrix Agreement":
        if (doc.attached_to_doctype, doc.attached_to_name) != (
            previous.attached_to_doctype, previous.attached_to_name
        ):
            frappe.throw(_("Agreement attachments cannot be detached or moved."))
