"""Unit tests for Aintrix Brand Assignment."""

import frappe
from frappe.tests import IntegrationTestCase


class TestAintrixBrandAssignment(IntegrationTestCase):
    def test_brand_assignment_exists(self):
        self.assertTrue(frappe.db.table_exists("Aintrix Brand Assignment"))
