"""Exercise the disposable site's two local reminder and expiry jobs twice."""

import json
from time import monotonic, sleep

import frappe
from rq.job import Job

from frappe.utils.background_jobs import create_job_id, get_redis_conn


SITE = "aintrix-phase2-workflow.localhost"
PROPOSAL = "Aintrix Access Proposal"
EXPIRY = "Aintrix Proposal Expiry"
PRINCIPAL = "phase2-workflow-restricted@example.invalid"
METHOD = "aintrix_os.aintrix_os.doctype.aintrix_proposal_expiry.aintrix_proposal_expiry.record_expired_proposals"
RENEWAL_METHOD = "aintrix_os.aintrix_os.doctype.aintrix_renewal_reminder.aintrix_renewal_reminder.record_due_renewals"
COMPLIANCE_METHOD = "aintrix_os.aintrix_os.doctype.aintrix_compliance_reminder.aintrix_compliance_reminder.record_due_obligations"


def permission_state():
    return (
        frappe.db.count("User Permission", {"user": PRINCIPAL}),
        sorted(frappe.get_roles(PRINCIPAL)),
        bool(frappe.has_permission("Aintrix Entity Profile", "read", user=PRINCIPAL)),
    )


def run_job(scheduled):
    assert scheduled.enqueue(force=True)
    job_id = create_job_id(scheduled.rq_job_id)
    deadline = monotonic() + 30
    while monotonic() < deadline:
        job = Job.fetch(job_id, connection=get_redis_conn())
        status = job.get_status()
        if status == "finished":
            frappe.db.rollback()
            return
        assert status not in {"failed", "canceled", "stopped"}, status
        sleep(0.25)
    raise AssertionError("Scheduled expiry did not finish")


def main():
    frappe.init(site=SITE, sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    assert frappe.local.site == SITE
    assert frappe.are_emails_muted()
    scheduled = frappe.get_doc("Scheduled Job Type", {"method": METHOD})
    assert scheduled.frequency == "Daily Long"
    before = permission_state()
    assert not before[2]
    expired = frappe.get_doc(
        doctype=PROPOSAL, company="Workflow Test Venture", principal=PRINCIPAL,
        purpose="Synthetic scheduler verification", valid_from="2000-01-01", valid_until="2000-01-02",
    ).insert()
    frappe.db.commit()
    run_job(scheduled)
    expiry = frappe.get_doc(EXPIRY, expired.name)
    assert str(expiry.valid_until) == "2000-01-02"
    count = frappe.db.count(EXPIRY)
    run_job(scheduled)
    assert frappe.db.count(EXPIRY) == count
    assert permission_state() == before
    from aintrix_os.aintrix_os.page.aintrix_access_review.aintrix_access_review import get_review

    access_row = next(row for row in get_review(expired.company, "Expired")["rows"] if row.name == expired.name)
    assert access_row.expiry_event.name == expiry.name
    mail_count = frappe.db.count("Email Queue")
    agreement = frappe.get_doc(
        doctype="Aintrix Agreement", title="Synthetic scheduler renewal fixture", category="Synthetic",
        company="Workflow Test Venture", responsible_owner=PRINCIPAL, counterparty="Synthetic Party",
        effective_date="2000-01-01", expiry_date="2000-02-01", renewal_date="2000-01-15",
    ).insert()
    file = frappe.get_doc(
        doctype="File", attached_to_doctype=agreement.doctype, attached_to_name=agreement.name,
        is_private=1, file_name=f"{agreement.name}-scheduler.txt", content=f"Synthetic renewal revision {agreement.name}",
    ).insert()
    revision = frappe.get_doc(
        doctype="Aintrix Agreement Revision", agreement=agreement.name, document_file=file.name,
        reason="Synthetic scheduler evidence",
    ).insert()
    frappe.db.commit()
    renewal = frappe.get_doc("Scheduled Job Type", {"method": RENEWAL_METHOD})
    assert renewal.frequency == "Daily Long"
    run_job(renewal)
    filters = {"agreement": agreement.name, "review_date": "2000-01-15"}
    assert frappe.db.count("Aintrix Renewal Reminder", filters) == 1
    run_job(renewal)
    assert frappe.db.count("Aintrix Renewal Reminder", filters) == 1
    from aintrix_os.aintrix_os.page.aintrix_command.aintrix_command import get_summary

    renewal_panel = next(panel for panel in get_summary(agreement.company)["panels"] if panel["label"] == "Due agreement renewals")
    assert frappe.db.exists("Aintrix Agreement", {"name": agreement.name, **renewal_panel["filters"]})
    obligation = frappe.get_doc(
        doctype="Aintrix Compliance Obligation", title="Synthetic scheduler compliance fixture",
        company="Workflow Test Venture", category="Synthetic", responsible_owner=PRINCIPAL, due_date="2000-01-15",
    ).insert()
    frappe.db.commit()
    compliance = frappe.get_doc("Scheduled Job Type", {"method": COMPLIANCE_METHOD})
    assert compliance.frequency == "Daily Long"
    compliance_filters = {"obligation": obligation.name, "due_date": "2000-01-15"}
    for _ in range(2):
        run_job(compliance)
        assert frappe.db.count("Aintrix Compliance Reminder", compliance_filters) == 1
    follow_up = frappe.get_doc(
        doctype="Task", company=obligation.company, subject=f"Synthetic compliance follow-up {obligation.name}",
    ).insert()
    meeting = frappe.get_doc(
        doctype="Aintrix Meeting Record", company=obligation.company, organizer=PRINCIPAL,
        title=f"Synthetic review of {obligation.name}", meeting_date="2026-11-17",
        agenda="Review the synthetic obligation", compliance_obligation=obligation.name, follow_up_task=follow_up.name,
    ).insert()
    assert frappe.db.get_value(meeting.doctype, meeting.name, "follow_up_task") == follow_up.name
    assert frappe.db.get_value(meeting.doctype, meeting.name, "compliance_obligation") == obligation.name
    assert frappe.db.count("Email Queue") == mail_count
    frappe.db.commit()
    print(json.dumps({
        "expiry_event": expiry.name, "renewal_agreement": agreement.name,
        "renewal_revision": revision.name,
        "compliance_obligation": obligation.name,
        "meeting": meeting.name, "follow_up": follow_up.name,
        "repeat_runs": "no duplicates", "permissions": "unchanged", "outbound_mail": "unchanged",
    }))


main()
