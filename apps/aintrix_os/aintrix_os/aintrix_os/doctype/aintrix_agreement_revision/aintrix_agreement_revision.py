"""Immutable private text and PDF revisions for the synthetic agreement register."""

from hashlib import sha256
from pathlib import PurePosixPath

import frappe
from frappe import _
from frappe.model.document import Document


class AintrixAgreementRevision(Document):
    def validate(self):
        if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
            frappe.throw(_("Agreement revisions are restricted to the disposable lab."), frappe.PermissionError)
        if not self.is_new():
            frappe.throw(_("Agreement revisions are immutable. Record another revision instead."))
        if not (self.reason or "").strip():
            frappe.throw(_("Enter a revision reason."))

        agreement = frappe.get_doc("Aintrix Agreement", self.agreement)
        agreement.check_permission("write")
        if agreement.agreement_status != "Draft":
            frappe.throw(_("Only draft agreements accept new revisions."))
        file = frappe.get_doc("File", self.document_file, for_update=True)
        file.check_permission("read")
        if (file.attached_to_doctype, file.attached_to_name) != (agreement.doctype, agreement.name):
            frappe.throw(_("The document must be attached to this Agreement."))
        if not file.is_private or not (file.file_url or "").startswith("/private/files/"):
            frappe.throw(_("Select a locally stored private document."))
        if PurePosixPath(file.file_name).suffix.lower() not in {".txt", ".pdf"}:
            frappe.throw(_("Only synthetic text and PDF documents are accepted."))
        if frappe.db.exists(self.doctype, {"document_file": file.name}):
            frappe.throw(_("This File is already recorded in an agreement revision."))

        self.version_number = 1
        if self.previous_revision:
            previous = frappe.get_doc(self.doctype, self.previous_revision)
            previous.check_permission("read")
            if previous.agreement != agreement.name:
                frappe.throw(_("Previous revision must belong to this Agreement."))
            self.version_number = previous.version_number + 1
        key = f"{agreement.name}:{self.previous_revision or 'initial'}"
        self.chain_slot = sha256(key.encode()).hexdigest()
        if frappe.db.exists(self.doctype, {"chain_slot": self.chain_slot}):
            frappe.throw(_("A successor already exists for this revision position."))
        content = file.get_content()
        self.integrity_sha256 = sha256(content.encode() if isinstance(content, str) else content).hexdigest()

    def on_trash(self):
        frappe.throw(_("Agreement revision history cannot be deleted."))
