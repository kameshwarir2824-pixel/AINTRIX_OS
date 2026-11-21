"""Local in-process search/export and actual short-worker timings; synthetic only."""
import json
import math
from time import perf_counter, monotonic, sleep
import frappe

frappe.init("aintrix-phase2-workflow.localhost", sites_path=".")
frappe.connect()
frappe.set_user("Administrator")


def quantiles(values):
    values = sorted(values)
    return {f"p{percent}_ms": round(values[math.ceil(len(values) * percent / 100) - 1], 1) for percent in (50, 95, 99)}


def questions():
    return int(frappe.db.sql("SHOW SESSION STATUS LIKE 'Questions'")[0][1])


def run(label, command, count=30):
    command()  # Prime supported metadata paths; no private-result cache.
    times, sql, sizes = [], [], []
    for _ in range(count):
        before = questions()
        start = perf_counter()
        value = command()
        times.append((perf_counter() - start) * 1000)
        sql.append(questions() - before - 1)
        sizes.append(len(value))
    print(json.dumps({"scenario": label, "samples": count, **quantiles(times), "sql_min": min(sql),
        "sql_max": max(sql), "payload_bytes_min": min(sizes), "payload_bytes_max": max(sizes)}))


try:
    from aintrix_os.lab_reporting import environment_identity
    from aintrix_os.aintrix_os.page.aintrix_search.aintrix_search import lookup
    from aintrix_os.crm_audit import export_history
    from frappe.utils import today
    environment_identity()
    run("warm authorized Company search; in-process", lambda: frappe.as_json(lookup("Workflow Test Venture", "Synthetic")).encode())

    def export():
        frappe.local.response = frappe._dict({"docs": []})
        export_history("Workflow Test Venture", today(), today(), file_type="CSV")
        content = frappe.response.filecontent
        return content.encode() if isinstance(content, str) else content

    run("warm authorized qualification CSV; in-process", export)
    values = []
    expected = frappe.db.count("Aintrix Continuity Record")
    for _ in range(20):
        start = perf_counter()
        job = frappe.enqueue("frappe.client.get_count", queue="short", timeout=30, doctype="Aintrix Continuity Record")
        deadline = monotonic() + 30
        while not (job.is_finished or job.is_failed):
            if monotonic() > deadline:
                raise TimeoutError("Worker measurement timed out")
            sleep(0.05)
        assert job.is_finished and job.return_value() == expected
        values.append((perf_counter() - start) * 1000)
    print(json.dumps({"scenario": "short worker enqueue through observed completion", "samples": 20,
        "poll_interval_ms": 50, **quantiles(values), "sql": "not instrumented across worker processes"}))
    for actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
        frappe.set_user(actor)
        job = frappe.enqueue("frappe.client.get_count", queue="short", timeout=30, doctype="Aintrix Continuity Record")
        deadline = monotonic() + 30
        while not (job.is_finished or job.is_failed):
            if monotonic() > deadline:
                raise TimeoutError("Negative worker test timed out")
            sleep(0.1)
        assert job.is_failed and "PermissionError" in job.exc_info
    print("PASS Guest/restricted native worker read denial; no private-result cache or outbound delivery")
finally:
    frappe.db.rollback()
    frappe.destroy()
