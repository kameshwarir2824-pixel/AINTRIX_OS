from frappe.tests import IntegrationTestCase

from .aintrix_access_proposal import is_expired

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "User"]


class TestAintrixAccessProposal(IntegrationTestCase):
    def test_expiry_includes_last_valid_day(self):
        self.assertFalse(is_expired("2026-11-17", "2026-11-16"))
        self.assertFalse(is_expired("2026-11-17", "2026-11-17"))
        self.assertTrue(is_expired("2026-11-17", "2026-11-18"))
