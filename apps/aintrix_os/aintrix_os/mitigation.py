"""Synthetic mitigation commands using the issue and its existing native Task."""
import frappe
from frappe.utils import now_datetime
from aintrix_os.lab_reporting import company_scope
from aintrix_os.lab_commercial import SITE


@frappe.whitelist(methods=["POST"])
def transition(issue, action, expected_modified, reason=""):
    if frappe.local.site != SITE or frappe.session.user != "Administrator":
        raise frappe.PermissionError
    if action not in ("Start", "Complete", "Reopen"):
        frappe.throw("Select a supported mitigation action.")
    if not isinstance(reason, str):
        frappe.throw("Mitigation evidence must be text.")
    record = frappe.get_doc("Aintrix Operations Issue", issue, for_update=True)
    record.check_permission("write")
    company_scope(record.company)
    if not expected_modified or str(record.modified) != str(expected_modified):
        frappe.throw("The issue changed. Reload before retrying.", frappe.TimestampMismatchError)
    if record.kind != "Risk" or not record.task:
        frappe.throw("Select a risk with an existing mitigation Task.")
    if not record.responsible_owner or not record.responsible_owner.endswith("@example.invalid"):
        frappe.throw("Select a synthetic mitigation owner.")
    if action in ("Complete", "Reopen") and not reason.strip():
        frappe.throw("Record completion evidence or a reopening reason.")
    if len(reason) > 2000:
        frappe.throw("Limit mitigation evidence to 2,000 characters.")
    task = frappe.get_doc("Task", record.task, for_update=True)
    task.check_permission("write")
    if task.company != record.company or (task.project and frappe.db.get_value("Project", task.project, "company") != record.company):
        frappe.throw("Mitigation Task and Project must belong to the risk Company.")
    if task.status == "Cancelled":
        frappe.throw("Cancelled Tasks cannot run mitigation transitions.")
    if action == "Reopen":
        if record.status != "Resolved" or task.status != "Completed":
            frappe.throw("Reopening requires a resolved risk and completed mitigation Task.")
        task.status = "Open"
        record.status = "Monitoring"
    else:
        if record.status == "Resolved":
            frappe.throw("Use Reopen before changing a resolved mitigation.")
        if action == "Start" and task.status == "Completed":
            frappe.throw("A completed Task cannot be started again without reopening.")
        task.status = "Completed" if action == "Complete" else "Working"
        record.status = "Resolved" if action == "Complete" else "Monitoring"
    evidence = f"{now_datetime()} | {frappe.session.user} | {action}: {reason.strip()}"
    record.resolution_notes = ((record.resolution_notes or "") + "\n" + evidence).strip()
    previous_flag = frappe.flags.aintrix_reopening_issue
    try:
        frappe.flags.aintrix_reopening_issue = record.name if action == "Reopen" else None
        task.save()
        record.save()
    finally:
        frappe.flags.aintrix_reopening_issue = previous_flag
    return {"issue": record.name, "status": record.status, "task": task.name,
            "task_status": task.status, "modified": record.modified}
