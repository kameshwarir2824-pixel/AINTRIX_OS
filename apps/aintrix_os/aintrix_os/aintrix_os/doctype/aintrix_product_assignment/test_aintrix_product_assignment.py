"""Unit tests for Aintrix Product Assignment."""

import frappe
from frappe.tests import IntegrationTestCase

# These schema-presence tests do not need ERPNext accounting fixtures.
IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Item", "Brand"]


class TestAintrixProductAssignment(IntegrationTestCase):
    def test_product_assignment_exists(self):
        self.assertTrue(frappe.db.table_exists("Aintrix Product Assignment"))
