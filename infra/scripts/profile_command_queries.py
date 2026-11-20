"""Attribute first-process, cleared-site-cache and warm Command Centre SQL.

Only counts/table categories are printed; SQL text, parameters and records are not.
Profiling timings include Python stack inspection and are not latency benchmarks.
"""
import json
import re
import sys
from collections import Counter
from time import perf_counter
import frappe
from aintrix_os.aintrix_os.page.aintrix_command.aintrix_command import get_summary

frappe.init("aintrix-phase2-workflow.localhost", sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
original = frappe.db.sql
categories, tables = Counter(), Counter()


def profiled(query, *args, **kwargs):
    frame = sys._getframe(1)
    files = []
    while frame:
        files.append(frame.f_code.co_filename)
        frame = frame.f_back
    if any("/model/meta.py" in path for path in files):
        category = "metadata loading"
    elif any("/permissions.py" in path or "/permission_query.py" in path for path in files):
        category = "permission evaluation"
    elif any("/aintrix_command.py" in path for path in files):
        category = "report queries and query compilation"
    else:
        category = "other framework"
    categories[category] += 1
    found = re.findall(r"(?:from|join)\s+`([^`]+)`", str(query), re.I)
    tables.update(found or ["other statement"])
    return original(query, *args, **kwargs)


try:
    frappe.db.sql = profiled
    for label in ("first process call after connect/set_user", "cleared site cache", "warm"):
        if label == "cleared site cache":
            frappe.clear_cache()
        categories.clear()
        tables.clear()
        start = perf_counter()
        data = get_summary(company="Workflow Test Venture")
        print(json.dumps({"scenario": label, "instrumented_ms": round((perf_counter()-start)*1000,1),
            "sql_calls": sum(categories.values()), "categories": dict(categories),
            "top_tables": tables.most_common(8), "response_bytes": len(frappe.as_json(data).encode()),
            "panels": len(data["panels"])}), flush=True)
finally:
    frappe.db.sql = original
    frappe.db.rollback()
    frappe.destroy()
