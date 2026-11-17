"""Local mock completion receipts. No signature or consent is generated."""

from hashlib import sha256

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime

from aintrix_os.lab_commercial import SITE

TYPE = "Aintrix Mock Signature"


def require_mock_access():
    if frappe.local.site != SITE or frappe.session.user != "Administrator":
        raise frappe.PermissionError


def request_name(revision, sequence):
    return "MOCK-SIGN-" + sha256(f"{revision}:{sequence}".encode()).hexdigest()[:32]


def local_mock_receipt(request, document_hash):
    return sha256(f"synthetic-only:{request.name}:{document_hash}".encode()).hexdigest()


class AintrixMockSignature(Document):
    def autoname(self):
        self.name = request_name(self.revision, self.sequence)

    def validate(self):
        require_mock_access()
        previous = self.get_doc_before_save()
        if previous:
            if previous.status != "Pending" or frappe.flags.aintrix_mock_signature_action != self.status:
                frappe.throw(_("Use the mock request actions to record or cancel it."))
            return
        if self.status != "Pending" or self.receipt or self.completed_at:
            frappe.throw(_("New mock requests must start Pending."))
        if not (self.signer_role or "").strip() or not self.sequence or self.sequence < 1 or getdate(self.expires_on) < getdate():
            frappe.throw(_("Enter a synthetic role, a positive sequence and a current expiry date."))
        if frappe.db.exists(TYPE, self.name):
            frappe.throw(_("This revision already has a request at that sequence."))

    def on_trash(self):
        frappe.throw(_("Mock signature requests are retained for audit."))


@frappe.whitelist(methods=["POST"])
def transition(name, action):
    require_mock_access()
    states = {"complete": "Mock Completed", "cancel": "Cancelled"}
    if action not in states:
        frappe.throw(_("Unknown mock signature action."))
    request = frappe.get_doc(TYPE, name, for_update=True)
    request.check_permission("write")
    target = states[action]
    if request.status == target:
        return {"status": request.status, "receipt": request.receipt}
    if request.status != "Pending":
        frappe.throw(_("The mock request is already finalized."))
    if action == "complete":
        if getdate(request.expires_on) < getdate():
            frappe.throw(_("The mock request has expired."))
        if request.sequence > 1 and frappe.db.get_value(
            TYPE, request_name(request.revision, request.sequence - 1), "status"
        ) != "Mock Completed":
            frappe.throw(_("Complete the preceding mock request first."))
        revision = frappe.get_doc("Aintrix Agreement Revision", request.revision)
        revision.check_permission("read")
        file = frappe.get_doc("File", revision.document_file)
        file.check_permission("read")
        content = file.get_content()
        digest = sha256(content.encode() if isinstance(content, str) else content).hexdigest()
        if digest != revision.integrity_sha256:
            frappe.throw(_("The private document no longer matches the revision hash."))
        request.receipt = local_mock_receipt(request, digest)
        request.completed_at = now_datetime()
    request.status = target
    frappe.flags.aintrix_mock_signature_action = target
    try:
        request.save()
    finally:
        frappe.flags.pop("aintrix_mock_signature_action", None)
    return {"status": request.status, "receipt": request.receipt}
