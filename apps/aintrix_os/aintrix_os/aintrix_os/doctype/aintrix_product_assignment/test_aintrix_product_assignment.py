"""Unit tests for Aintrix Product Assignment."""

import frappe
from frappe.tests import IntegrationTestCase


class TestAintrixProductAssignment(IntegrationTestCase):
    def test_product_assignment_exists(self):
        self.assertTrue(frappe.db.table_exists("Aintrix Product Assignment"))
