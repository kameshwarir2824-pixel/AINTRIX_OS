"""Hide two orphaned default sidebar links on the isolated aligned trial."""

import os

import frappe
from frappe.desk.doctype.custom_sidebar.custom_sidebar import (
    get_site_sidebar_layer,
    save_site_sidebar,
)

SITE = "aintrix-aligned.localhost"
ORPHANS = (
    ("System", "DocType", "Background Task"),
    ("Subcontracting", "Workspace", "Subcontracting"),
)


def main():
    os.chdir("sites")
    frappe.init(site=SITE, sites_path=".")
    try:
        frappe.connect()
        frappe.set_user("Administrator")
        for module, doctype, destination in ORPHANS:
            if frappe.db.exists(doctype, destination):
                continue
            rows = get_site_sidebar_layer(module)
            matches = [
                row for row in rows
                if row.get("link_type") == doctype and row.get("link_to") == destination
            ]
            if len(matches) != 1:
                raise RuntimeError(f"Unexpected sidebar matches for {module}: {destination}")
            if not matches[0]["hidden"]:
                matches[0]["hidden"] = 1
                save_site_sidebar(module, items=rows)
            verified = get_site_sidebar_layer(module)
            assert any(
                row.get("link_type") == doctype
                and row.get("link_to") == destination
                and row.get("hidden")
                for row in verified
            )
            print(f"{module}: hid orphaned {doctype} target {destination}")
        frappe.db.commit()
    finally:
        frappe.destroy()


if __name__ == "__main__":
    main()
