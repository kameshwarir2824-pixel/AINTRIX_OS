import frappe
from frappe.tests import IntegrationTestCase
from aintrix_os.aurora import get_context, has_app_permission


class TestAurora(IntegrationTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")

    def test_context_matches_existing_authority(self):
        frappe.set_user("Administrator")
        context = get_context()
        self.assertTrue(has_app_permission())
        self.assertEqual(set(context["companies"]), set(frappe.get_list("Company", pluck="name", limit=0)))
        self.assertTrue(all(row.get("route") or row.get("doctype") for row in context["modules"]))

    def test_guest_and_restricted_denied(self):
        for actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(actor)
            self.assertFalse(has_app_permission())
            with self.assertRaises(frappe.PermissionError):
                get_context()

    def test_unknown_site_denied(self):
        frappe.set_user("Administrator")
        site = frappe.local.site
        try:
            frappe.local.site = "unknown.invalid"
            self.assertFalse(has_app_permission())
            with self.assertRaises(frappe.PermissionError):
                get_context()
        finally:
            frappe.local.site = site
