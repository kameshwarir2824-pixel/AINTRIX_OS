"""Database checks for the isolated Phase 2 registry."""

import unittest

import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.phase2_demo import ALPHA, BETA, GROUP, PROFILE, SITE, UNIT, seed


IGNORE_TEST_RECORD_DEPENDENCIES = ['Company']


@unittest.skipIf(
    frappe.local.site == "aintrix-phase2-workflow.localhost",
    "Legacy baseline-only registry seed is incompatible with the disposable workflow site; protected baseline is not modified.",
)
class TestAintrixEntityProfile(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        self.assertEqual(frappe.local.site, SITE)
        frappe.set_user("Administrator")
        seed()

    def test_idempotent_hierarchy(self):
        seed()
        self.assertEqual(frappe.db.count(PROFILE, {"company": ALPHA}), 1)
        for company in (ALPHA, BETA):
            self.assertEqual(frappe.db.get_value("Company", company, "parent_company"), GROUP)
        self.assertFalse(frappe.db.exists("Company", UNIT))
        self.assertTrue(frappe.db.exists("Department", {"department_name": UNIT, "company": ALPHA}))

    def test_invalid_code(self):
        profile = frappe.get_doc(doctype=PROFILE, company=ALPHA, entity_code="bad code")
        with self.assertRaises(frappe.ValidationError):
            profile.insert()

    def test_identity_and_retention(self):
        profile = frappe.get_doc(PROFILE, "DMA")
        profile.company = BETA
        with self.assertRaises(frappe.ValidationError):
            profile.save()
        with self.assertRaises(frappe.ValidationError):
            frappe.delete_doc(PROFILE, "DMA")

    def test_guest_denied(self):
        frappe.set_user("Guest")
        try:
            self.assertFalse(frappe.has_permission(PROFILE, "read", doc="DMA"))
            self.assertFalse(frappe.has_permission(PROFILE, "write", doc="DMA"))
        finally:
            frappe.set_user("Administrator")

    def test_duplicate_identities(self):
        with self.assertRaises(frappe.DuplicateEntryError):
            frappe.get_doc(doctype=PROFILE, company=BETA, entity_code="DMA").insert()
        with self.assertRaises(frappe.UniqueValidationError):
            frappe.get_doc(doctype=PROFILE, company=ALPHA, entity_code="NEW").insert()

    def test_inactive_and_history(self):
        profile = frappe.get_doc(PROFILE, "DMA")
        profile.inactive = 1
        profile.save(ignore_version=False)
        self.assertEqual(frappe.db.get_value(PROFILE, "DMA", "inactive"), 1)
        self.assertTrue(frappe.db.exists("Version", {"ref_doctype": PROFILE, "docname": "DMA"}))
        self.assertEqual(frappe.db.get_value("Company", ALPHA, "parent_company"), GROUP)



    def test_bad_company_link(self):
        with self.assertRaises(frappe.LinkValidationError):
            frappe.get_doc(doctype=PROFILE, company="Missing Demo Company", entity_code="NEW").insert()

    def test_transaction_company_cannot_be_parent(self):
        company = frappe.get_doc("Company", BETA)
        company.parent_company = ALPHA
        with self.assertRaises(frappe.ValidationError):
            company.save()

    def test_restricted_desk_user_denied(self):
        user = frappe.get_doc(
            doctype="User", email="phase2-restricted@example.invalid",
            first_name="Phase Two Restricted", user_type="System User", send_welcome_email=0,
        ).insert()
        frappe.set_user(user.name)
        try:
            self.assertFalse(frappe.has_permission(PROFILE, "read", doc="DMA"))
            self.assertFalse(frappe.has_permission(PROFILE, "write", doc="DMA"))
            self.assertFalse(frappe.has_permission(PROFILE, "create"))
            self.assertFalse(frappe.has_permission("Company", "read", doc=ALPHA))
        finally:
            frappe.set_user("Administrator")


    def test_group_cannot_parent_itself(self):
        frappe.db.savepoint("self_parent")
        try:
            group = frappe.get_doc("Company", GROUP)
            group.parent_company = GROUP
            with self.assertRaises(frappe.ValidationError):
                group.save()
        finally:
            frappe.db.rollback(save_point="self_parent")
        self.assertFalse(frappe.db.get_value("Company", GROUP, "parent_company"))

    def test_nested_reassignment_and_cycle_denial(self):
        frappe.db.savepoint("test_reassignment")
        try:
            subgroup = frappe.get_doc(
                doctype="Company", company_name="Demo Hierarchy Test Group", abbr="DHT",
                country="India", default_currency="INR", is_group=1, parent_company=GROUP,
            ).insert()
            company = frappe.get_doc("Company", ALPHA)
            company.parent_company = subgroup.name
            company.save()
            self.assertEqual(frappe.db.get_value("Company", ALPHA, "parent_company"), subgroup.name)
            self.assertEqual(frappe.db.get_value(PROFILE, "DMA", "company"), ALPHA)

            group = frappe.get_doc("Company", GROUP)
            group.parent_company = subgroup.name
            with self.assertRaises(frappe.ValidationError):
                group.save()
        finally:
            frappe.db.rollback(save_point="test_reassignment")
        self.assertEqual(frappe.db.get_value("Company", ALPHA, "parent_company"), GROUP)

    def test_registry_attachment_cannot_be_made_public(self):
        name = frappe.db.get_value(
            "File", {"attached_to_doctype": PROFILE, "attached_to_name": "DMA", "is_private": 1}
        )
        self.assertIsNotNone(name)
        attachment = frappe.get_doc("File", name)
        original_url = attachment.file_url
        attachment.is_private = 0
        with self.assertRaisesRegex(frappe.ValidationError, "must be private"):
            attachment.save()
        self.assertEqual(frappe.db.get_value("File", name, "file_url"), original_url)
        self.assertEqual(frappe.db.get_value("File", name, "is_private"), 1)
