"""Snapshot hashes of retained evidence around a disposable-site test run."""
import hashlib
import json
import os
import sys
from pathlib import Path

import frappe
from aintrix_os.lab_reporting import environment_identity

TABLES = ("Aintrix Access Proposal", "Aintrix Proposal Expiry", "Aintrix Delegation Authority",
          "Aintrix Financial Import", "Aintrix Agreement Revision", "Aintrix Summary Audit")
frappe.init(site="aintrix-phase2-workflow.localhost", sites_path=".")
frappe.connect()
try:
    frappe.set_user("Administrator")
    environment_identity()
    snapshot = Path(os.environ["AINTRIX_AUDIT_SNAPSHOT"])
    hashes = {}
    for table in TABLES:
        hashes[table] = {row.name: hashlib.sha256(json.dumps(row, sort_keys=True, default=str).encode()).hexdigest()
                         for row in frappe.get_all(table, fields=["*"], limit=0)}
    if sys.argv[1] == "capture":
        if snapshot.exists():
            raise RuntimeError("Use a new snapshot path; existing evidence is retained.")
        snapshot.write_text(json.dumps(hashes, sort_keys=True), encoding="utf-8")
        print("PASS captured retained evidence hashes", {table: len(rows) for table, rows in hashes.items()})
    elif sys.argv[1] == "verify":
        before = json.loads(snapshot.read_text(encoding="utf-8"))
        failures = {table: [name for name, digest in rows.items() if hashes[table].get(name) != digest]
                    for table, rows in before.items()}
        assert not any(failures.values()), failures
        print("PASS all pre-existing audit evidence unchanged", {table: len(rows) for table, rows in before.items()})
    else:
        raise RuntimeError("Choose capture or verify")
finally:
    frappe.db.rollback()
    frappe.destroy()
