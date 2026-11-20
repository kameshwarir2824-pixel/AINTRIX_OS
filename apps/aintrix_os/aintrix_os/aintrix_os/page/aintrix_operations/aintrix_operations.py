"""Join native Task assignments to the synthetic operations register."""

from collections import Counter

import frappe
from frappe.utils import getdate

from aintrix_os.lab_reporting import company_scope
from aintrix_os.report_exports import download_report


@frappe.whitelist(methods=["GET"])
def get_operations(company, assignee=None):
    company_scope(company)
    tasks = frappe.get_list(
        "Task", filters={"company": company},
        fields=["name", "subject", "status", "priority", "exp_start_date", "exp_end_date", "progress", "project"],
        order_by="exp_end_date asc, name asc", limit=0,
    )
    assignments = {}
    if tasks:
        rows = frappe.get_list(
            "ToDo", filters={
                "reference_type": "Task", "reference_name": ["in", [task.name for task in tasks]], "status": "Open",
            },
            fields=["reference_name", "allocated_to"], order_by="allocated_to asc, name asc", limit=0,
        )
        for row in rows:
            assignments.setdefault(row.reference_name, []).append(row.allocated_to)
    as_of = getdate()
    result = []
    for task in tasks:
        owners = assignments.get(task.name, [])
        if assignee and assignee not in owners:
            continue
        task.assignees = owners
        task.overdue = bool(
            task.status not in ("Completed", "Cancelled") and task.exp_end_date and getdate(task.exp_end_date) < as_of
        )
        result.append(task)
    issue_filters = {"company": company}
    if assignee:
        issue_filters["responsible_owner"] = assignee
    issues = frappe.get_list(
        "Aintrix Operations Issue", filters=issue_filters,
        fields=["name", "title", "kind", "status", "task", "likelihood", "impact", "mitigation", "responsible_owner", "resolution_notes"],
        order_by="modified desc, name desc", limit=0,
    )
    tasks_by_name = {task.name: task for task in tasks}
    for issue in issues:
        mitigation = tasks_by_name.get(issue.task)
        issue.mitigation_status = mitigation.status if mitigation else None
        issue.mitigation_due_date = mitigation.exp_end_date if mitigation else None
        issue.mitigation_start_date = mitigation.exp_start_date if mitigation else None
        issue.mitigation_progress = mitigation.progress if mitigation else None
        issue.mitigation_overdue = bool(mitigation and mitigation.status not in ("Completed", "Cancelled")
                                      and mitigation.exp_end_date and getdate(mitigation.exp_end_date) < as_of)
        issue.completion_mismatch = bool(issue.status == "Resolved" and mitigation and mitigation.status != "Completed")
    matrix = Counter(
        (row.likelihood, row.impact) for row in issues if row.kind == "Risk" and row.status != "Resolved"
    )
    projects = {}
    for task in result:
        key = task.project
        if not key:
            continue
        project = projects.setdefault(key, {"name": key, "tasks": 0, "completed": 0, "cancelled": 0, "overdue": 0})
        project["tasks"] += 1
        project["completed"] += task.status == "Completed"
        project["cancelled"] += task.status == "Cancelled"
        project["overdue"] += bool(task.overdue)
    for project in projects.values():
        eligible = project["tasks"] - project["cancelled"]
        project["completion_percent"] = project["completed"] / eligible * 100 if eligible else None
    return {
        "tasks": result, "issues": issues,
        "projects": list(projects.values()),
        "risk_matrix": [{"likelihood": key[0], "impact": key[1], "count": count} for key, count in sorted(matrix.items())],
    }


@frappe.whitelist(methods=["GET"])
def export_operations(company, assignee=None, file_type="CSV"):
    result = get_operations(company, assignee)
    for doctype in ("Task", "Aintrix Operations Issue"):
        frappe.permissions.can_export(doctype, raise_exception=True)
    download_report("Operations Mitigations", ["Issue", "Type", "Status", "Owner", "Task", "Task status", "Start", "Due", "Progress", "Overdue", "Completion mismatch"],
                    [[row.name, row.kind, row.status, row.responsible_owner, row.task, row.mitigation_status,
                      row.mitigation_start_date, row.mitigation_due_date, row.mitigation_progress,
                      str(row.mitigation_overdue), str(row.completion_mismatch)] for row in result["issues"]], file_type)
