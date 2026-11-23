import time
import frappe
from frappe.tests import IntegrationTestCase
from aintrix_os.lab_reporting import environment_identity
from aintrix_os.lab_governance import preview, execute, deny_unapproved_posting, deny_company_permission_change


class TestLabGovernance(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        environment_identity()
        if not frappe.db.exists("Company", "Workflow Test Venture"):
            frappe.get_doc(
                doctype="Company",
                company_name="Workflow Test Venture",
                abbr="WTV",
                country="India",
                default_currency="INR",
            ).insert(ignore_permissions=True)
        if not frappe.db.exists("Company", "Workflow Setup Company"):
            frappe.get_doc(
                doctype="Company",
                company_name="Workflow Setup Company",
                abbr="WSC",
                country="India",
                default_currency="INR",
            ).insert(ignore_permissions=True)
        if not frappe.get_all("Aintrix Access Proposal", limit=1):
            frappe.get_doc(
                doctype="Aintrix Access Proposal",
                company="Workflow Test Venture",
                principal="phase2-workflow-restricted@example.invalid",
                purpose="Synthetic lab governance test fixture",
                valid_from="2026-11-20",
                valid_until="2026-11-30",
            ).insert(ignore_permissions=True)
        if not frappe.get_all("Aintrix Funding Request", limit=1):
            from aintrix_os.funding_governance import create_funding_request
            create_funding_request(
                source_company="Workflow Setup Company",
                destination_company="Workflow Test Venture",
                amount=50000.0,
                purpose="Synthetic lab governance fixture",
                classification="Loan",
                requester="venture-ceo-synthetic@example.invalid",
            )
        frappe.db.commit()

    def test_previews_never_provision_or_approve(self):
        before = frappe.get_all("User Permission", fields=["name", "user", "allow", "for_value", "modified"], order_by="name")
        for doctype, action in (("Aintrix Access Proposal", "Grant"), ("Aintrix Funding Request", "Approve")):
            name = frappe.get_all(doctype, pluck="name", limit=1)[0]
            state = frappe.get_doc(doctype, name).as_dict()
            result = preview(doctype, name)
            self.assertFalse(result["enabled"])
            self.assertFalse(result["business_authority_verified"])
            with self.assertRaises(frappe.PermissionError):
                execute(doctype, name, action)
            self.assertEqual(frappe.get_doc(doctype, name).as_dict(), state)
        self.assertEqual(frappe.get_all("User Permission", fields=["name", "user", "allow", "for_value", "modified"], order_by="name"), before)
        for actor in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(actor)
            with self.assertRaises(frappe.PermissionError):
                preview("Aintrix Access Proposal", "unknown")

    def test_native_journal_submit_is_denied_before_ledger(self):
        self.assertEqual(frappe.db.count("GL Entry"), 0)
        company = frappe.get_doc("Company", "Workflow Test Venture")
        entry = frappe.get_doc(doctype="Journal Entry", company=company.name, posting_date="2026-11-17",
            user_remark="Synthetic denied-posting fixture", accounts=[
                {"account": company.default_expense_account, "cost_center": company.cost_center, "debit_in_account_currency": 1},
                {"account": company.default_cash_account, "cost_center": company.cost_center, "credit_in_account_currency": 1},
            ]).insert()
        with self.assertRaises(frappe.PermissionError):
            entry.submit()
        self.assertEqual(frappe.db.get_value("Journal Entry", entry.name, "docstatus"), 0)
        self.assertEqual(frappe.db.count("GL Entry"), 0)
        for doctype in ("GL Entry", "Payment Ledger Entry", "Stock Ledger Entry", "Purchase Order"):
            with self.assertRaises(frappe.PermissionError):
                deny_unapproved_posting(frappe._dict(doctype=doctype, docstatus=1), "before_insert")

    def test_worker_preview_and_denied_execution(self):
        name = frappe.get_all("Aintrix Access Proposal", pluck="name", limit=1)[0]
        jobs = [(frappe.enqueue("aintrix_os.lab_governance.preview", queue="short", timeout=30,
                    doctype="Aintrix Access Proposal", name=name), False),
                (frappe.enqueue("aintrix_os.lab_governance.execute", queue="short", timeout=30,
                    doctype="Aintrix Access Proposal", name=name, action="Grant"), True)]
        for job, denied in jobs:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if job.is_finished or job.is_failed:
                    break
                time.sleep(0.2)
            if denied:
                self.assertTrue(job.is_failed)
                self.assertIn("Governed execution is disabled", job.exc_info)
            else:
                self.assertTrue(job.is_finished)
                self.assertFalse(job.return_value()["enabled"])
        self.assertEqual(frappe.db.count("Email Queue"), 0)

    def test_direct_company_permission_creation_and_revocation_are_disabled(self):
        from aintrix_os.lab_governance import clear_user_permissions, add_user_permissions
        before = frappe.db.count("User Permission", {"allow": "Company"})
        with self.assertRaises(frappe.PermissionError):
            frappe.get_doc(doctype="User Permission", user="phase2-workflow-restricted@example.invalid",
                allow="Company", for_value="Workflow Test Venture").insert()
        with self.assertRaises(frappe.PermissionError):
            deny_company_permission_change(frappe._dict(allow="Company", name=None), "on_trash")
        with self.assertRaises(frappe.PermissionError):
            clear_user_permissions("phase2-workflow-restricted@example.invalid", "Company")
        with self.assertRaises(frappe.PermissionError):
            add_user_permissions({"user": "phase2-workflow-restricted@example.invalid", "doctype": "Company",
                                  "docname": "Workflow Test Venture", "apply_to_all_doctypes": 1})
        self.assertEqual(frappe.db.count("User Permission", {"allow": "Company"}), before)
