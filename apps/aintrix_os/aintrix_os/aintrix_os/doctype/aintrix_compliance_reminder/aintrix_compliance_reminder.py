"""Idempotent local due-date events for synthetic compliance obligations."""

from hashlib import sha256

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from aintrix_os.aintrix_os.doctype.aintrix_proposal_expiry.aintrix_proposal_expiry import scheduled_lab_context

OBLIGATION = "Aintrix Compliance Obligation"
REMINDER = "Aintrix Compliance Reminder"


class AintrixComplianceReminder(Document):
    def autoname(self):
        self.name = "CMP-RMD-" + sha256(f"{self.obligation}:{getdate(self.due_date)}".encode()).hexdigest()[:32]

    def validate(self):
        if not scheduled_lab_context():
            raise frappe.PermissionError
        if not self.is_new():
            frappe.throw(_("Compliance reminder history cannot be edited."))
        obligation = frappe.get_doc(OBLIGATION, self.obligation, for_update=True)
        active_date = getdate(obligation.due_date)
        if obligation.status != "Pending" or active_date != getdate(self.due_date) or active_date > getdate():
            frappe.throw(_("The obligation must have a matching due review."))
        self.recorded_on = getdate()

    def on_trash(self):
        frappe.throw(_("Compliance reminder history is retained."))


def record_due_obligations():
    if not scheduled_lab_context():
        return
    obligation = frappe.qb.DocType(OBLIGATION)
    reminder = frappe.qb.DocType(REMINDER)
    today = getdate()
    rows = (
        frappe.qb.from_(obligation)
        .left_join(reminder).on((reminder.obligation == obligation.name) & (reminder.due_date == obligation.due_date))
        .select(obligation.name)
        .where((obligation.status == "Pending") & (obligation.due_date <= today) & reminder.name.isnull())
        .orderby(obligation.due_date, obligation.name).limit(500)
    ).run(pluck=True)
    for name in rows:
        candidate = frappe.get_doc(OBLIGATION, name, for_update=True)
        if candidate.status == "Pending" and getdate(candidate.due_date) <= today:
            frappe.get_doc(doctype=REMINDER, obligation=name, due_date=candidate.due_date).insert(ignore_if_duplicate=True)
