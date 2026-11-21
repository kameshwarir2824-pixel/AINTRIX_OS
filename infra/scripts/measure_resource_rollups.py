"""Read-only in-process resource timings; counts and aggregate sizes only."""
import json
import math
from time import perf_counter
import frappe
from aintrix_os.aintrix_os.page.aintrix_organization.aintrix_organization import get_directory

frappe.init("aintrix-phase2-workflow.localhost", sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
try:
    def run():
        return get_directory("Workflow Test Venture", from_date="2026-11-18", to_date="2026-11-21")
    def questions():
        return int(frappe.db.sql("SHOW SESSION STATUS LIKE 'Questions'")[0][1])
    before=questions(); started=perf_counter(); report=run()
    cold_ms=(perf_counter()-started)*1000; cold_sql=questions()-before-1
    print(json.dumps(dict(scenario="first process resource call", ms=round(cold_ms,1), sql=cold_sql,
        employees=len(report["employees"]), effective_windows=len(report["project_allocations"]),
        projects=len(report["project_capacity"]), response_bytes=len(frappe.as_json(report).encode()))), flush=True)
    times=[]; statements=[]
    for _ in range(40):
        before=questions(); started=perf_counter(); run()
        times.append((perf_counter()-started)*1000); statements.append(questions()-before-1)
    times.sort()
    print(json.dumps(dict(scenario="warm resource rollups", samples=len(times),
        **{f"p{p}_ms":round(times[math.ceil(len(times)*p/100)-1],1) for p in (50,95,99)},
        sql_min=min(statements),sql_max=max(statements))), flush=True)
finally:
    frappe.db.rollback()
    frappe.destroy()
