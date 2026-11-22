"""Central Delegation of Authority matrix models with strict separation of duties."""

import frappe
from frappe import _
from frappe.model.document import Document

SITE = "aintrix-phase2-workflow.localhost"

TECHNICAL_ADMIN_KEYWORDS = (
    "system manager",
    "developer",
    "technical administrator",
    "administrator",
    "devops",
    "database administrator"
)


class AintrixDelegationAuthority(Document):
    def validate(self):
        if frappe.local.site != SITE or frappe.session.user != "Administrator":
            frappe.throw(_("Delegation of Authority matrix is restricted to the disposable lab."), frappe.PermissionError)

        # Technical administration must be separated from business authority (SRS §3.4)
        role_lower = (self.role_title or "").lower().strip()
        if self.authority_dimension in ("Financial Approval", "Legal Signing Authority"):
            if any(tech in role_lower for tech in TECHNICAL_ADMIN_KEYWORDS):
                frappe.throw(
                    _("Segregation of duties violation: Technical administration ({0}) cannot hold financial approval or legal signing authority.")
                    .format(self.role_title)
                )

        if self.min_amount < 0:
            frappe.throw(_("Min Amount cannot be negative."))
        if self.max_amount < 0:
            frappe.throw(_("Max Amount cannot be negative."))
        if self.max_amount > 0 and self.max_amount < self.min_amount:
            frappe.throw(_("Max Amount must be greater than or equal to Min Amount."))

        if self.escalation_hours < 0:
            frappe.throw(_("Escalation hours cannot be negative."))

    def on_trash(self):
        frappe.throw(_("Delegation of Authority matrix records are retained for audit. Deactivate instead."))


@frappe.whitelist(methods=["GET"])
def evaluate_authority(company, role_title, authority_dimension, transaction_category, amount=0, risk_level="Low", agreement_type="None"):
    """Evaluate whether a role holds authority under the central DoA matrix."""
    if frappe.local.site != SITE or frappe.session.user != "Administrator":
        frappe.throw(_("Authority evaluation is restricted to the disposable lab."), frappe.PermissionError)

    filters = {
        "company": company,
        "role_title": role_title,
        "authority_dimension": authority_dimension,
        "transaction_category": transaction_category,
        "is_active": 1
    }
    entries = frappe.get_all(
        "Aintrix Delegation Authority",
        filters=filters,
        fields=[
            "name", "company", "role_title", "authority_dimension", "transaction_category",
            "agreement_type", "risk_level", "can_request", "can_review", "can_recommend",
            "can_approve", "can_sign", "can_release_funds", "min_amount", "max_amount",
            "two_person_required", "escalation_hours", "delegation_permitted"
        ]
    )

    matching = []
    amount = float(amount or 0)
    for entry in entries:
        # Check agreement type match if specified
        if entry.agreement_type and entry.agreement_type != "None" and agreement_type != "None":
            if entry.agreement_type != agreement_type:
                continue
        # Check amount limits
        if entry.max_amount > 0 and amount > entry.max_amount:
            continue
        if amount < entry.min_amount:
            continue
        matching.append(entry)

    return {
        "authorized": bool(matching),
        "matches": matching,
        "two_person_required": any(m.two_person_required for m in matching),
        "max_permitted_amount": max([m.max_amount for m in matching], default=0)
    }
