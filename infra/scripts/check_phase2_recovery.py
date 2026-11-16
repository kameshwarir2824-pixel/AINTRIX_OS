"""Compare non-secret Phase 2 recovery evidence. Run from the Bench sites directory."""

import hashlib
from pathlib import Path

import frappe

PROFILE = "Aintrix Entity Profile"
COMPANIES = ["Demo Group", "Demo Venture Alpha", "Demo Venture Beta"]


def snapshot(site):
    frappe.init(site, sites_path=".")
    try:
        frappe.connect()
        profiles = frappe.get_all(
            PROFILE, fields=["name", "entity_code", "company", "inactive", "registered_name", "registration_reference"], order_by="name",
        )
        companies = frappe.get_all(
            "Company", filters={"name": ["in", COMPANIES]},
            fields=["name", "parent_company", "is_group", "lft", "rgt"], order_by="name",
        )
        department = frappe.get_all(
            "Department", filters={"department_name": "Demo Operational Unit"},
            fields=["name", "company"], order_by="name",
        )
        history = frappe.get_all(
            "Version", filters={"ref_doctype": PROFILE}, fields=["docname", "data"], order_by="name",
        )
        files = frappe.get_all(
            "File", filters={"attached_to_doctype": PROFILE},
            fields=["file_url", "is_private", "attached_to_name"], order_by="name",
        )
        attachments = {}
        for folder in ("public/files", "private/files"):
            root = Path(frappe.get_site_path(folder))
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    attachments[f"{folder}/{path.relative_to(root).as_posix()}"] = hashlib.sha256(
                        path.read_bytes()
                    ).hexdigest()

        assert not frappe.db.get_single_value("System Settings", "enable_mcp")
        assert frappe.is_setup_complete()
        assert frappe.conf.db_host == "db" and frappe.conf.db_password
        indexes = frappe.db.sql("SHOW INDEX FROM `tabAintrix Entity Profile`", as_dict=True)
        unique = {row.Column_name for row in indexes if not row.Non_unique}
        assert {"name", "company", "entity_code"} <= unique
        return profiles, companies, department, history, attachments, files

    finally:
        frappe.destroy()


active = snapshot("aintrix-phase2.localhost")
recovered = snapshot("aintrix-phase2-recovery.localhost")
assert active == recovered
assert [row.entity_code for row in recovered[0]] == ["DMA", "DMB", "DMG"]
assert len(recovered[1]) == 3 and len(recovered[2]) == 1
print(f"Profiles, Company tree, Department, unique indexes and configuration match.")
print(f"Profile history rows: {len(recovered[3])}; attachment hashes compared: {len(recovered[4])}.")


