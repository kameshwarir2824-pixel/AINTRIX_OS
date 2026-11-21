"""Read immutable continuity-plan chains without inferring business readiness."""
import frappe
from frappe.utils import getdate
from aintrix_os.lab_reporting import require_lab_reporting, company_scope
from aintrix_os.report_exports import download_report

DOCTYPE = "Aintrix Continuity Record"


@frappe.whitelist(methods=["GET"])
def get_history(name):
    require_lab_reporting()
    record = frappe.get_doc(DOCTYPE, name)
    record.check_permission("read")
    company_scope(record.company)
    rows = frappe.get_list(DOCTYPE, filters={"company": record.company},
        fields=["name", "company", "title", "project", "supersedes", "version_number", "recorded_at", "creation",
                "revision_reason", "recovery_owner", "dependencies", "review_date", "exercise_date", "exercise_outcome"], limit=5001)
    if len(rows) > 5000:
        frappe.throw("Continuity history is limited to 5,000 records per Company.")
    records = {row.name: row for row in rows}
    successors = {row.supersedes: row.name for row in rows if row.supersedes}
    root, seen = record.name, set()
    while records[root].supersedes:
        if root in seen or records[root].supersedes not in records:
            frappe.throw("Continuity history has an unavailable predecessor or cycle.")
        seen.add(root)
        root = records[root].supersedes
    history, current, seen = [], root, set()
    while current:
        if current in seen:
            frappe.throw("Continuity history contains a cycle.")
        seen.add(current)
        history.append(records[current])
        current = successors.get(current)
    latest = history[-1]
    return {"company": record.company, "selected": name, "current": latest.name, "rows": history,
            "review_due": getdate(latest.review_date) <= getdate(),
            "exercise_evidence_recorded": bool(latest.exercise_date and latest.exercise_outcome),
            "business_readiness_evaluated": False, "as_of": getdate()}


@frappe.whitelist(methods=["GET"])
def export_history(name, file_type="CSV"):
    result = get_history(name)
    frappe.permissions.can_export(DOCTYPE, raise_exception=True)
    download_report("Continuity Plan Revisions", ["Record", "Predecessor", "Version", "Recorded at", "Reason",
        "Owner", "Dependencies", "Review date", "Exercise date", "Exercise outcome"],
        [[row.name, row.supersedes, row.version_number, row.recorded_at, row.revision_reason, row.recovery_owner,
          row.dependencies, row.review_date, row.exercise_date, row.exercise_outcome] for row in result["rows"]], file_type)
