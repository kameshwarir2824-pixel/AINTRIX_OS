"""Synthetic risk and blocker register linked to native ERPNext Tasks."""

import frappe
from frappe import _
from frappe.model.document import Document


class AintrixOperationsIssue(Document):
    def validate(self):
        if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
            frappe.throw(_("Operations issues are restricted to the disposable lab."), frappe.PermissionError)
        if not (self.responsible_owner or "").endswith("@example.invalid"):
            frappe.throw(_("Select a synthetic operations owner."))
        if self.kind == "Blocker" and not self.task:
            frappe.throw(_("A blocker must reference an ERPNext Task."))
        if self.kind == "Risk" and not (self.likelihood and self.impact and (self.mitigation or "").strip()):
            frappe.throw(_("Record risk likelihood, impact and mitigation."))
        if self.task:
            task = frappe.get_doc("Task", self.task)
            task.check_permission("read")
            if task.company != self.company or (
                task.project and frappe.db.get_value("Project", task.project, "company") != self.company
            ):
                frappe.throw(_("Task and Project must belong to the issue Company."))

        previous = self.get_doc_before_save()
        if previous and (previous.company, previous.kind) != (self.company, self.kind):
            frappe.throw(_("Company and record type are fixed after creation."))
        if previous and previous.status == "Resolved" and frappe.flags.aintrix_reopening_issue != self.name:
            frappe.throw(_("Resolved issues are retained as history."))
        if not previous and self.status != "Open":
            frappe.throw(_("New issues must start Open."))
        if self.status == "Resolved" and not (self.resolution_notes or "").strip():
            frappe.throw(_("Record resolution notes before resolving the issue."))

    def on_trash(self):
        frappe.throw(_("Operations issues are retained for audit."))
