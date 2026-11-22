"""Synthetic access review records with no connection to permission grants."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime

SITE = "aintrix-phase2-workflow.localhost"


def is_expired(valid_until, as_of=None):
    """Validity includes the stated end date in the site's calendar."""
    return getdate(valid_until) < getdate(as_of)


class AintrixAccessProposal(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            frappe.throw(_("Access proposals are restricted to the disposable lab."), frappe.PermissionError)

        if not (self.principal or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic user."))

        if self.requester and self.requester != "Administrator" and not self.requester.endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic requester."))

        if getdate(self.valid_until) < getdate(self.valid_from):
            frappe.throw(_("Valid Until must be on or after Valid From."))

        if self.is_delegation:
            if not self.delegator or not self.delegator.endswith("@example.invalid"):
                frappe.throw(_("Delegator must be a synthetic user."))
            if not self.delegate or not self.delegate.endswith("@example.invalid"):
                frappe.throw(_("Delegate must be a synthetic user."))
            if self.delegator == self.delegate:
                frappe.throw(_("Delegator cannot self-assign delegation to themselves."))
            if not self.delegated_capability:
                frappe.throw(_("Select a delegated capability."))

        previous = self.get_doc_before_save()
        if previous and previous.withdrawn:
            frappe.throw(_("Withdrawn proposals cannot be edited."))

        if previous and previous.review_status == "Rejected":
            frappe.throw(_("Rejected proposals cannot be edited."))

        if previous and is_expired(previous.valid_until):
            if getdate(previous.valid_until) != getdate(self.valid_until) or getdate(previous.valid_from) != getdate(self.valid_from):
                frappe.throw(_("Expired proposal dates cannot change. Create a new proposal instead."))

        if previous and previous.review_status == "Reviewed":
            if self.withdrawn:
                self.reviewed_at = previous.reviewed_at
                self.review_owner = previous.review_owner
            else:
                fields = (
                    "company", "principal", "requester", "access_category", "purpose",
                    "review_status", "is_delegation", "delegator", "delegate", "delegated_capability"
                )
                dates = ("valid_from", "valid_until")
                if any(self.get(field) != previous.get(field) for field in fields) or any(
                    getdate(self.get(field)) != getdate(previous.get(field)) for field in dates
                ):
                    frappe.throw(_("Reviewed proposals can only be withdrawn."))
                self.reviewed_at = previous.reviewed_at
                self.review_owner = previous.review_owner
        elif self.review_status == "Rejected":
            if not previous or self.withdrawn or is_expired(self.valid_until):
                frappe.throw(_("Save a pending, unexpired proposal before rejecting it."))
            if not (self.rejection_reason or "").strip():
                frappe.throw(_("Rejection requires a documented reason."))
            self.reviewed_at = now_datetime()
            self.review_owner = frappe.session.user
        elif self.review_status == "Reviewed":
            if not previous or self.withdrawn or is_expired(self.valid_until):
                frappe.throw(_("Save a pending, unexpired proposal before reviewing it."))
            self.reviewed_at = now_datetime()
            self.review_owner = frappe.session.user
        else:
            self.review_status = "Pending"
            self.reviewed_at = None
            self.review_owner = None
            self.rejection_reason = None

    def on_trash(self):
        frappe.throw(_("Withdraw access proposals to retain their history."))


@frappe.whitelist(methods=["GET", "POST"])
def preview_access_change(proposal_name):
    """Simulate provisioning or revoking access without mutating live permissions."""
    if frappe.local.site != SITE or frappe.session.user != "Administrator":
        frappe.throw(_("Permission preview is restricted to the disposable lab."), frappe.PermissionError)

    proposal = frappe.get_doc("Aintrix Access Proposal", proposal_name)

    # Inspect current live user permissions and roles
    current_permissions = frappe.get_all(
        "User Permission",
        filters={"user": proposal.principal, "allow": "Company"},
        fields=["name", "for_value"]
    )
    current_roles = [
        r.role for r in frappe.get_all("Has Role", filters={"parent": proposal.principal}, fields=["role"])
    ]

    conflicts = []
    # Segregation of duties check: developer or technical administrator cannot hold financial approval
    if proposal.access_category in ("Financial", "Legal"):
        if "System Manager" in current_roles or "Administrator" in proposal.principal:
            conflicts.append("Separation of duties conflict: Technical administration cannot hold financial or legal authority.")

    # Self-approval check
    if proposal.requester == proposal.principal:
        conflicts.append("Self-approval conflict: Requester cannot self-approve access.")

    # Delegation check
    if proposal.is_delegation and proposal.delegator == proposal.delegate:
        conflicts.append("Self-delegation conflict: Delegator and delegate cannot be identical.")

    preview = {
        "proposal": proposal.name,
        "principal": proposal.principal,
        "company": proposal.company,
        "access_category": proposal.access_category,
        "is_delegation": proposal.is_delegation,
        "delegated_capability": proposal.delegated_capability if proposal.is_delegation else None,
        "current_companies": [p.for_value for p in current_permissions],
        "current_roles": current_roles,
        "proposed_company_scope": proposal.company,
        "proposed_role": f"Aintrix {proposal.access_category} User",
        "conflicts_detected": conflicts,
        "status": "BLOCKED_PENDING_ADR0002",
        "disclaimer": "PREVIEW ONLY — NO ACCESS GRANTED",
        "simulated_mutations": {
            "user_permissions_added": 0,
            "user_permissions_removed": 0,
            "roles_added": 0,
            "roles_removed": 0
        }
    }
    return preview
