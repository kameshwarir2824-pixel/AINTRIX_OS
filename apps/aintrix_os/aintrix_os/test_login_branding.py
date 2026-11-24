from unittest.mock import patch
from types import SimpleNamespace
import frappe
from frappe.tests import IntegrationTestCase
from aintrix_os.login_branding import update_context
from aintrix_os.ui_assets import asset_url


class TestLoginBranding(IntegrationTestCase):
    def context(self):
        return frappe._dict(body_class='native', logo='/native.svg', web_include_css=[], web_include_js=[], disable_signup=1)

    def run_context(self, context, site, path):
        with patch.object(frappe.local, 'site', site), patch.object(frappe.local, 'request', SimpleNamespace(path=path), create=True):
            update_context(context)

    def test_disposable_login_only(self):
        context=self.context()
        self.run_context(context, 'aintrix-phase2-workflow.localhost', '/login')
        self.assertIn('aintrix-login',context.body_class)
        self.assertEqual(context.logo,'/assets/aintrix_os/images/aintrix.svg')
        self.assertEqual(context.disable_signup,1)
        self.assertEqual(context.web_include_css,[asset_url('css/login.css')])
        self.assertEqual(context.web_include_js,[asset_url('js/login_branding.js')])

    def test_protected_baseline_unchanged(self):
        context=self.context();before=dict(context)
        self.run_context(context,'aintrix-phase2.localhost','/login')
        self.assertEqual(dict(context),before)

    def test_other_pages_unchanged(self):
        context=self.context();before=dict(context)
        self.run_context(context,'aintrix-phase2-workflow.localhost','/counterparty-signing')
        self.assertEqual(dict(context),before)
