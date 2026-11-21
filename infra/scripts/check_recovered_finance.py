"""Compare stable native accounting/reference tables after closure restoration."""
import hashlib
import json
import os
from pathlib import Path
import frappe

target = os.environ.get("AINTRIX_RECOVERY_SITE", "aintrix-closure-recovery.localhost")
assert target in ("aintrix-closure-recovery.localhost", "aintrix-atomic-recovery.localhost", "aintrix-import-recovery.localhost", "aintrix-final-import-recovery.localhost", "aintrix-import-lifecycle-recovery.localhost")
sites = ("aintrix-phase2-workflow.localhost", target)
tables = ("Account", "Cost Center", "Currency", "Fiscal Year", "GL Entry", "Journal Entry", "Journal Entry Account")
baseline = json.loads(Path("aintrix-phase2.localhost/site_config.json").read_text())["db_name"]
databases, snapshots = set(), []
for site in sites:
    frappe.init(site, sites_path=".")
    frappe.connect()
    try:
        frappe.set_user("Administrator")
        database = frappe.db.sql("select database()")[0][0]
        assert database == frappe.conf.db_name and database != baseline and database not in databases
        assert frappe.are_emails_muted()
        databases.add(database)
        snapshot = {}
        for doctype in tables:
            rows = frappe.get_all(doctype, fields=["*"], order_by="name", limit=0)
            for row in rows:
                row.pop("idx", None)
            snapshot[doctype] = (len(rows), hashlib.sha256(frappe.as_json(rows).encode()).hexdigest())
        snapshots.append(snapshot)
    finally:
        frappe.db.rollback()
        frappe.destroy()
assert snapshots[0] == snapshots[1]
print("PASS seven additional restored native accounting/reference tables; counts:", {key: value[0] for key, value in snapshots[0].items()})
