"""Record local renewal reminders; no notification or renewal is executed."""

from hashlib import sha256

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from aintrix_os.aintrix_os.doctype.aintrix_proposal_expiry.aintrix_proposal_expiry import scheduled_lab_context

AGREEMENT = "Aintrix Agreement"
REMINDER = "Aintrix Renewal Reminder"


def is_due(agreement, today):
    return (
        agreement.agreement_status == "Draft" and not agreement.renewal_reviewed
        and agreement.renewal_date and getdate(agreement.renewal_date) <= today
    )


class AintrixRenewalReminder(Document):
    def autoname(self):
        key = f"{self.agreement}:{getdate(self.review_date)}"
        self.name = "RNW-" + sha256(key.encode()).hexdigest()[:32]

    def validate(self):
        if not scheduled_lab_context():
            frappe.throw(_("Renewal reminders can only be recorded by the disposable lab scheduler."), frappe.PermissionError)
        if not self.is_new():
            frappe.throw(_("Renewal reminders cannot be edited."))
        agreement = frappe.get_doc(AGREEMENT, self.agreement, for_update=True)
        today = getdate()
        if not is_due(agreement, today) or getdate(self.review_date) != getdate(agreement.renewal_date):
            frappe.throw(_("The agreement has no matching due renewal review."))
        self.recorded_on = today

    def on_trash(self):
        frappe.throw(_("Renewal reminders are retained as audit history."))


def record_due_renewals():
    if not scheduled_lab_context():
        return

    agreement = frappe.qb.DocType(AGREEMENT)
    reminder = frappe.qb.DocType(REMINDER)
    today = getdate()
    rows = (
        frappe.qb.from_(agreement)
        .left_join(reminder).on((reminder.agreement == agreement.name) & (reminder.review_date == agreement.renewal_date))
        .select(agreement.name)
        .where(
            (agreement.agreement_status == "Draft") & (agreement.renewal_reviewed == 0)
            & (agreement.renewal_date <= today) & reminder.name.isnull()
        )
        .orderby(agreement.renewal_date, agreement.name)
        .limit(500)
    ).run(pluck=True)
    for name in rows:
        candidate = frappe.get_doc(AGREEMENT, name, for_update=True)
        if is_due(candidate, today):
            frappe.get_doc(doctype=REMINDER, agreement=name, review_date=candidate.renewal_date).insert(
                ignore_if_duplicate=True
            )
