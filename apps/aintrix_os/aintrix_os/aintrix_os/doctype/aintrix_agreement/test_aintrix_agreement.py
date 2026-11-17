import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.registry_files import require_private_registry_file

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "User"]


class TestAintrixAgreement(IntegrationTestCase):
    def test_rejects_public_file_link(self):
        file = frappe.new_doc("File")
        file.attached_to_doctype = "Aintrix Agreement"
        file.is_private = 0
        with self.assertRaises(frappe.ValidationError):
            require_private_registry_file(file)

    def test_allows_private_file_link(self):
        file = frappe.new_doc("File")
        file.attached_to_doctype = "Aintrix Agreement"
        file.is_private = 1
        require_private_registry_file(file)
