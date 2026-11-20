"""Measure Command Centre SQL and memory in the disposable site's Bench process."""

import json
import resource
from time import perf_counter
import tracemalloc

import frappe

from aintrix_os.aintrix_os.page.aintrix_command.aintrix_command import get_summary

SITE = "aintrix-phase2-workflow.localhost"
COMPANY = "Workflow Test Venture"


def statements():
    return int(frappe.db.sql("SHOW SESSION STATUS LIKE 'Questions'")[0][1])


def sample(arguments):
    start_sql = statements()
    tracemalloc.reset_peak()
    start = perf_counter()
    data = get_summary(**arguments)
    duration_ms = (perf_counter() - start) * 1000
    _, peak = tracemalloc.get_traced_memory()
    return duration_ms, statements() - start_sql - 1, peak, data


def run(label, arguments, attempts=100):
    baseline = None
    durations, sql_counts, peaks = [], [], []
    for _ in range(attempts):
        duration, count, peak, data = sample(arguments)
        if baseline is None:
            baseline = data
        assert data == baseline, label
        durations.append(duration)
        sql_counts.append(count)
        peaks.append(peak)
    durations.sort()
    observation = {
        "scenario": label,
        "samples": attempts,
        "p50_ms": round(durations[49], 1),
        "p95_ms": round(durations[94], 1),
        "p99_ms": round(durations[98], 1),
        "sql_min": min(sql_counts),
        "sql_max": max(sql_counts),
        "python_traced_peak_mib": round(max(peaks) / 1048576, 2),
        "process_rss_high_water_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 2),
        "response_bytes": len(frappe.as_json(baseline).encode()),
    }
    print(json.dumps(observation), flush=True)


def main():
    frappe.init(SITE, sites_path=".")
    try:
        frappe.connect()
        frappe.set_user("Administrator")
        from aintrix_os.lab_reporting import environment_identity
        environment_identity()
        assert frappe.are_emails_muted()
        print(json.dumps({"company": COMPANY,
                          "risk_rows": frappe.db.count("Aintrix Operations Issue", {"company": COMPANY}),
                          "person_allocation_rows": frappe.db.count("Aintrix Capacity Allocation", {"employee": ["is", "set"]}),
                          "database": "disposable synthetic site", "instrumentation": "in-process Python tracemalloc and MariaDB Questions"}), flush=True)
        tracemalloc.start()
        cold, sql, peak, _ = sample({"company": COMPANY})
        print(json.dumps({"scenario": "first request in Bench process", "ms": round(cold, 1),
                          "sql": sql, "python_traced_peak_mib": round(peak / 1048576, 2)}), flush=True)
        run("warm Company", {"company": COMPANY})
        run("warm Group and recorded-date window", {
            "scope": "Group", "from_date": "2026-01-01", "to_date": "2090-01-01",
        })
        for index in range(120):
            frappe.get_doc(
                doctype="Aintrix Operations Issue", company=COMPANY, kind="Risk",
                title=f"Synthetic uncommitted performance risk {index}", description="Rollback-only fixture",
                responsible_owner="phase2-workflow-restricted@example.invalid", review_date="2090-01-01",
                likelihood="Low", impact="Low", mitigation="Review locally",
            ).insert()
        run("warm Company plus 120 uncommitted risks", {"company": COMPANY})
    finally:
        if frappe.db:
            frappe.db.rollback()
        frappe.destroy()


main()
