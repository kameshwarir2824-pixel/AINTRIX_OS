"""Compare the expanded lab and its separate recovery site from Bench's sites directory."""

from hashlib import sha256
import json
import os
from pathlib import Path
from time import monotonic, sleep

import frappe

SOURCE = "aintrix-phase2-workflow.localhost"
TARGET = os.environ.get("AINTRIX_RECOVERY_SITE", "aintrix-expanded-recovery.localhost")
BASELINE = "aintrix-phase2.localhost"
NATIVE = ("Company", "Department", "Employee", "Lead", "Opportunity", "Supplier", "Material Request", "Material Request Item",
          "Task", "Project", "File", "Version")
if TARGET in ("aintrix-closure-recovery.localhost", "aintrix-atomic-recovery.localhost", "aintrix-import-recovery.localhost", "aintrix-final-import-recovery.localhost", "aintrix-import-lifecycle-recovery.localhost", "aintrix-rc1-recovery.localhost"):
    NATIVE += ("Property Setter",)


def configuration(site):
    return json.loads((Path(site) / "site_config.json").read_text())


def snapshot(site):
    frappe.init(site, sites_path=".")
    try:
        frappe.connect()
        frappe.set_user("Administrator")
        assert frappe.is_setup_complete()
        assert frappe.are_emails_muted()
        assert frappe.conf.db_host == "db"
        assert not frappe.db.get_single_value("System Settings", "enable_mcp")
        modules = frappe.get_all("DocType", filters={"module": "Aintrix OS", "issingle": 0}, pluck="name")
        evidence = {}
        for doctype in sorted(set(modules) | set(NATIVE)):
            rows = frappe.get_all(doctype, fields=["*"], order_by="name")
            if not frappe.get_meta(doctype).istable:
                # Native migration can normalize the unused top-level row index.
                for row in rows:
                    row.pop("idx", None)
            evidence[doctype] = (len(rows), sha256(frappe.as_json(rows).encode()).hexdigest())

        files = {}
        for folder in ("public/files", "private/files"):
            root = Path(frappe.get_site_path(folder))
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    files[f"{folder}/{path.relative_to(root).as_posix()}"] = sha256(path.read_bytes()).hexdigest()
        return tuple(frappe.get_installed_apps()), evidence, files
    finally:
        frappe.destroy()


def main():
    configs = [configuration(site) for site in (SOURCE, TARGET, BASELINE)]
    assert len({config["db_name"] for config in configs}) == 3
    assert all(config.get("db_password") for config in configs)
    assert configs[0]["db_password"] != configs[1]["db_password"]
    source = snapshot(SOURCE)
    restored = snapshot(TARGET)
    if source != restored:
        mismatches = sorted(name for name in source[1].keys() | restored[1].keys() if source[1].get(name) != restored[1].get(name))
        file_mismatches = sorted(name for name in source[2].keys() | restored[2].keys() if source[2].get(name) != restored[2].get(name))
        raise AssertionError(f"App equality: {source[0] == restored[0]}; table differences: {mismatches}; file differences: {file_mismatches}")
    assert {"frappe", "erpnext", "aintrix_os"} <= set(restored[0])
    assert all(restored[1][name][0] > 0 for name in (
        "Aintrix Vendor Review", "Aintrix Compliance Obligation", "Aintrix Meeting Record",
        "Aintrix Capacity Allocation", "Aintrix Continuity Record", "Aintrix Mock Signature",
        "Aintrix Funding Request", "Aintrix Summary Audit",
    ))
    frappe.init(TARGET, sites_path=".")
    try:
        frappe.connect()
        frappe.set_user("Administrator")
        assert frappe.db.get_single_value("System Settings", "enable_scheduler") == 0
        expected = restored[1]["Aintrix Agreement Revision"][0]
        from aintrix_os.person_capacity import summarize_windows

        person_rows = frappe.get_all(
            "Aintrix Capacity Allocation", filters={"employee": ["is", "set"]},
            fields=["name", "supersedes", "employee", "period_start", "period_end", "daily_capacity", "daily_allocated"],
        )
        assert person_rows
        for employee in {row.employee for row in person_rows}:
            windows = [row for row in person_rows if row.employee == employee]
            totals = summarize_windows(
                windows, min(row.period_start for row in windows), max(row.period_end for row in windows),
            )
            assert not totals["conflict"] and totals["remaining_hours"] >= 0
        if TARGET in ("aintrix-capacity-calendar-recovery.localhost", "aintrix-closure-recovery.localhost", "aintrix-atomic-recovery.localhost", "aintrix-import-recovery.localhost", "aintrix-final-import-recovery.localhost", "aintrix-import-lifecycle-recovery.localhost"):
            from aintrix_os.calendar_capacity import calculate_days
            calendars = frappe.get_all("Aintrix Working Calendar", pluck="name")
            assert calendars
            for name in calendars:
                calendar = frappe.get_doc("Aintrix Working Calendar", name)
                days = calculate_days(calendar, [], calendar.effective_from, calendar.effective_to)
                assert sum(row["capacity_hours"] is not None for row in days) == len(calendar.days)
                assert all(row["remaining_hours"] is None for row in days if row["capacity_hours"] is None)
        if TARGET in ("aintrix-closure-recovery.localhost", "aintrix-atomic-recovery.localhost", "aintrix-import-recovery.localhost", "aintrix-final-import-recovery.localhost", "aintrix-import-lifecycle-recovery.localhost", "aintrix-rc1-recovery.localhost"):
            assert frappe.get_meta("Lead").track_changes
            revisions = frappe.get_all("Aintrix Continuity Record", filters={"supersedes": ["is", "set"]},
                fields=["name", "supersedes", "company", "version_number", "recorded_at"])
            assert revisions
            for revision in revisions:
                assert revision.recorded_at and revision.version_number >= 1
                assert frappe.db.get_value("Aintrix Continuity Record", revision.supersedes, "company") == revision.company
        assert frappe.db.exists("Aintrix Mock Signature", {
            "status": "Mock Completed", "callback_payload_hash": ["is", "set"],
        })
        job = frappe.enqueue("frappe.client.get_count", queue="short", timeout=30, doctype="Aintrix Agreement Revision")
        deadline = monotonic() + 30
        while monotonic() < deadline:
            if job.is_finished:
                assert job.return_value() == expected
                break
            assert not job.is_failed
            sleep(0.25)
        else:
            raise TimeoutError("Restored-site worker read did not finish")
    finally:
        frappe.destroy()
    print(f"PASS {len(restored[1])} table snapshots, {len(restored[2])} file hashes, separate configuration and restored worker read")


main()
