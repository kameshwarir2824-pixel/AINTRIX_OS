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
        self.retention_classification = agreement.retention_classification or "7 Years Statutory"
        if not self.download_history:
            self.download_history = "[]"

    def on_trash(self):
        frappe.throw(_("Agreement revision history cannot be deleted."))


@frappe.whitelist()
def record_revision_download(revision_name):
    import json
    from frappe.utils import now

    if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
        raise frappe.PermissionError

    doc = frappe.get_doc("Aintrix Agreement Revision", revision_name)
    doc.check_permission("read")

    history = json.loads(doc.download_history or "[]")
    entry = {
        "user": frappe.session.user,
        "timestamp": now(),
        "file": doc.document_file,
        "integrity_sha256": doc.integrity_sha256,
    }
    history.append(entry)
    frappe.db.set_value(doc.doctype, doc.name, "download_history", json.dumps(history), update_modified=False)
    return {"status": "recorded", "entry": entry, "total_downloads": len(history)}


@frappe.whitelist()
def get_download_history(revision_name=None, agreement=None):
    import json

    if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
        raise frappe.PermissionError

    if revision_name:
        doc = frappe.get_doc("Aintrix Agreement Revision", revision_name)
        doc.check_permission("read")
        return json.loads(doc.download_history or "[]")

    if agreement:
        frappe.has_permission("Aintrix Agreement", "read", throw=True)
        revisions = frappe.get_all(
            "Aintrix Agreement Revision",
            filters={"agreement": agreement},
            fields=["name", "version_number", "document_file", "download_history"],
            order_by="version_number desc",
        )
        combined = []
        for rev in revisions:
            entries = json.loads(rev.get("download_history") or "[]")
            for entry in entries:
                combined.append({
                    "revision": rev["name"],
                    "version_number": rev["version_number"],
                    **entry,
                })
        combined.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return combined

    frappe.throw(_("Specify revision_name or agreement."))


@frappe.whitelist()
def download_revision_document(revision_name):
    if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
        raise frappe.PermissionError

    doc = frappe.get_doc("Aintrix Agreement Revision", revision_name)
    doc.check_permission("read")
    record_revision_download(revision_name)

    file = frappe.get_doc("File", doc.document_file)
    return {
        "file_url": file.file_url,
        "file_name": file.file_name,
        "integrity_sha256": doc.integrity_sha256,
    }

