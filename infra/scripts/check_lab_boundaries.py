"""Read-only identity and prohibited-side-effect checks; run from Bench sites."""
import frappe

sites = ("aintrix-phase2.localhost", "aintrix-phase2-workflow.localhost",
         "aintrix-capacity-calendar-recovery.localhost", "aintrix-native-gl-test.localhost", "aintrix-closure-recovery.localhost",
         "aintrix-atomic-recovery.localhost", "aintrix-import-recovery.localhost", "aintrix-final-import-recovery.localhost", "aintrix-import-lifecycle-recovery.localhost")
databases = set()
for site in sites:
    frappe.init(site, sites_path=".")
    frappe.connect()
    try:
        frappe.set_user("Administrator")
        actual = frappe.db.sql("select database()")[0][0]
        assert actual == frappe.conf.db_name and actual not in databases
        databases.add(actual)
        assert not frappe.db.get_single_value("System Settings", "enable_mcp")
        if site == sites[0]:
            assert sorted(frappe.get_all("Aintrix Entity Profile", pluck="name")) == ["DMA", "DMB", "DMG"]
            assert not frappe.db.exists("DocType", "Aintrix Working Calendar")
            assert not frappe.db.exists("DocType", "Aintrix Continuity Record")
            assert not frappe.db.exists("DocType", "Aintrix Financial Import")
            assert not frappe.get_meta("Lead").track_changes
        else:
            assert frappe.conf.mute_emails
            assert frappe.db.count("GL Entry") == 0
            assert frappe.db.count("Purchase Order") == 0
            assert frappe.db.count("Email Queue") == 0
            assert frappe.db.count("Journal Entry", {"docstatus": 1}) == 0
        if site == sites[1]:
            assert frappe.get_meta("Lead").track_changes
            assert frappe.db.count("User Permission", {"allow": "Company"}) == 0
            for doctype in ("Material Request", "Supplier Quotation"):
                assert frappe.db.count(doctype, {"docstatus": 1}) == 0
        if site in ("aintrix-closure-recovery.localhost", "aintrix-atomic-recovery.localhost", "aintrix-import-recovery.localhost", "aintrix-final-import-recovery.localhost", "aintrix-import-lifecycle-recovery.localhost"):
            assert frappe.get_meta("Lead").track_changes
            assert not frappe.db.get_single_value("System Settings", "enable_scheduler")
        print(f"PASS {site}: connected identity, MCP and applicable preservation/side-effect assertions")
    finally:
        frappe.db.rollback()
        frappe.destroy()
print(f"PASS {len(databases)} distinct retained schemas; no secrets returned")
