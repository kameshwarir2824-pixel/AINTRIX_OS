"""Record when synthetic proposals first pass their validity window."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from aintrix_os.aintrix_os.doctype.aintrix_access_proposal.aintrix_access_proposal import is_expired

SITE = "aintrix-phase2-workflow.localhost"
PROPOSAL = "Aintrix Access Proposal"
EXPIRY = "Aintrix Proposal Expiry"


def scheduled_lab_context():
    return (
        frappe.local.site == SITE
        and frappe.session.user == "Administrator"
        and bool(frappe.job and frappe.job.frequency == "Daily Long")
    )


class AintrixProposalExpiry(Document):
    def validate(self):
        if not scheduled_lab_context():
            frappe.throw(_("Expiry events can only be recorded by the disposable lab scheduler."), frappe.PermissionError)
        if not self.is_new():
            frappe.throw(_("Proposal expiry history cannot be edited."))
        proposal = frappe.get_doc(PROPOSAL, self.proposal, for_update=True)
        if proposal.withdrawn or proposal.review_status == "Rejected" or not is_expired(proposal.valid_until):
            frappe.throw(_("Only expired, active proposals can be recorded."))
        self.valid_until = proposal.valid_until
        self.evaluated_on = getdate()

    def on_trash(self):
        frappe.throw(_("Proposal expiry history cannot be deleted."))


def record_expired_proposals():
    if not scheduled_lab_context():
        return

    proposal = frappe.qb.DocType(PROPOSAL)
    expiry = frappe.qb.DocType(EXPIRY)
    today = getdate()
    rows = (
        frappe.qb.from_(proposal)
        .left_join(expiry).on(expiry.name == proposal.name)
        .select(proposal.name)
        .where((proposal.withdrawn == 0) & (proposal.review_status != "Rejected") & (proposal.valid_until < today) & expiry.name.isnull())
        .orderby(proposal.valid_until, proposal.name)
        .limit(500)
    ).run(pluck=True)
    for name in rows:
        candidate = frappe.get_doc(PROPOSAL, name, for_update=True)
        if not candidate.withdrawn and candidate.review_status != "Rejected" and is_expired(candidate.valid_until, today):
            frappe.get_doc(doctype=EXPIRY, proposal=name).insert(ignore_if_duplicate=True)
