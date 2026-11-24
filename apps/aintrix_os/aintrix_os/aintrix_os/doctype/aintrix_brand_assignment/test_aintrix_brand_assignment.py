"""Unit tests for Aintrix Brand Assignment."""

import frappe
from frappe.tests import IntegrationTestCase

# These schema-presence tests do not need ERPNext accounting fixtures.
IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Item", "Brand"]


class TestAintrixBrandAssignment(IntegrationTestCase):
    def test_brand_assignment_exists(self):
        self.assertTrue(frappe.db.table_exists("Aintrix Brand Assignment"))
