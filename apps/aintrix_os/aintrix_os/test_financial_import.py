"""Synthetic import contract tests; no posted accounting documents."""
import csv
from datetime import date
from io import BytesIO, StringIO
import re
from zipfile import ZipFile

import frappe
from frappe.tests import IntegrationTestCase

from aintrix_os.financial_import import HEADERS, MAX_BYTES, match_rows, preview, read_source, validate_rows


class TestFinancialImport(IntegrationTestCase):
    def source(self, **changes):
        row = dict(zip(HEADERS, ["synthetic-1", "Workflow Test Venture", "2099-06-01", "Expense", "Main", "INR", "100.10", "0"]))
        return {**row, **changes}

    def validate(self, rows, **changes):
        context = dict(company="Workflow Test Venture", currency="INR", start=date(2099, 6, 1), end=date(2099, 6, 30),
            accounts={"Expense": dict(is_group=0, disabled=0, account_currency="INR")}, centers={"Main"},
            fiscal_periods=[(date(2099, 1, 1), date(2099, 12, 31))])
        return validate_rows(rows, **{**context, **changes})

    def csv(self, rows):
        stream = StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(HEADERS)
        writer.writerows([[row[key] for key in HEADERS] for row in rows])
        return stream.getvalue().encode("utf-8")

    def test_csv_xlsx_equivalence_and_exact_amounts(self):
        from openpyxl import Workbook
        rows = [self.source(), self.source(reference="synthetic-2", debit="0", credit="20.05")]
        book = Workbook()
        sheet = book.active
        sheet.append(HEADERS)
        for row in rows:
            sheet.append([row[key] for key in HEADERS])
        output = BytesIO()
        book.save(output)
        parsed = read_source("synthetic.csv", self.csv(rows))
        self.assertEqual(parsed, read_source("synthetic.xlsx", output.getvalue()))
        result = self.validate(parsed)
        self.assertEqual(result["valid_row_debit"], "100.10")
        self.assertEqual(result["valid_row_credit"], "20.05")
        self.assertEqual(result["status"], "VALIDATED_ONLY")
        self.assertFalse(result["posted"])
        self.assertFalse(result["native_accounting_validation_executed"])

    def test_duplicates_and_row_errors_do_not_count_as_valid(self):
        result = self.validate([self.source(), self.source(), self.source(reference="other", company="Other", currency="USD", account="foreign", cost_center="foreign", posting_date="2099-07-01", debit="NaN")])
        self.assertEqual(result["invalid_row_count"], 3)
        self.assertIsNone(result["valid_rows_balanced"])
        self.assertEqual(result["valid_row_debit"], "0")
        self.assertGreaterEqual(len(result["rows"][2]["errors"]), 6)

    def test_period_currency_and_amount_boundaries(self):
        for changes in [dict(posting_date="2099-02-30"), dict(posting_date="2099-6-01"), dict(debit="-1"),
                dict(debit="Infinity"), dict(debit="0"), dict(credit="1"), dict(debit="1.0000001")]:
            self.assertEqual(self.validate([self.source(**changes)])["status"], "INVALID")
        self.assertEqual(self.validate([self.source(posting_date="2099-06-30")])["status"], "VALIDATED_ONLY")
        self.assertEqual(self.validate([self.source()], fiscal_periods=[])["status"], "INVALID")
        self.assertEqual(self.validate([self.source()], fiscal_periods=[(date(2099, 1, 1), date(2100, 1, 1))] * 2)["status"], "INVALID")
        self.assertEqual(self.validate([self.source()], accounts={"Expense": dict(is_group=0, disabled=0, account_currency="USD")})["status"], "INVALID")

    def test_reject_malformed_and_executable_sources(self):
        from openpyxl import Workbook
        for name, content in [("x.xls", b"bad"), ("x.csv", b"bad"), ("x.csv", b"a" * (MAX_BYTES + 1)),
                ("x.xlsx", b"not zip"), ("x.csv", self.csv([])), ("x.csv", self.csv([self.source()]) + b"extra\n")]:
            with self.assertRaises(ValueError):
                read_source(name, content)
        book = Workbook()
        sheet = book.active
        sheet.append(HEADERS)
        sheet.append(["=1+1", "", "", "", "", "", "", ""])
        output = BytesIO()
        book.save(output)
        with self.assertRaises(ValueError):
            read_source("x.xlsx", output.getvalue())
        book.create_sheet("hidden").sheet_state = "hidden"
        output = BytesIO()
        book.save(output)
        with self.assertRaises(ValueError):
            read_source("x.xlsx", output.getvalue())

    def test_understated_xlsx_dimensions_do_not_hide_cells(self):
        from openpyxl import Workbook
        for row, column, value in [(3, 1, "=1+1"), (2, 9, "=1+1"), (1002, 1, "hidden over-limit row")]:
            book = Workbook()
            book.active.append(HEADERS)
            book.active.append([self.source()[key] for key in HEADERS])
            book.active.cell(row=row, column=column, value=value)
            original = BytesIO()
            book.save(original)
            forged = BytesIO()
            with ZipFile(BytesIO(original.getvalue())) as archive, ZipFile(forged, "w") as output:
                for item in archive.infolist():
                    content = archive.read(item.filename)
                    if item.filename == "xl/worksheets/sheet1.xml":
                        content = re.sub(rb'<dimension ref="[^"]+"', b'<dimension ref="A1:H2"', content)
                    output.writestr(item.filename, content)
            with self.assertRaises(ValueError):
                read_source("forged.xlsx", forged.getvalue())

    def test_private_file_preview_and_denials_leave_no_accounting_writes(self):
        from frappe.utils.file_manager import save_file
        from aintrix_os.lab_reporting import environment_identity
        frappe.set_user("Administrator")
        environment_identity()
        company = "Workflow Test Venture"
        before = {dt: frappe.db.count(dt) for dt in ("GL Entry", "Journal Entry", "Data Import")}
        account = frappe.get_list("Account", filters={"company": company, "is_group": 0, "disabled": 0, "account_currency": "INR"}, pluck="name", limit=1)[0]
        center = frappe.get_list("Cost Center", filters={"company": company, "is_group": 0, "disabled": 0}, pluck="name", limit=1)[0]
        from erpnext.accounts.utils import get_fiscal_years
        year = get_fiscal_years(company=company)[0]
        start, end = str(year.year_start_date), str(year.year_end_date)
        source = save_file("synthetic-validation.csv", self.csv([self.source(account=account, cost_center=center, posting_date=start)]), "Company", company, is_private=1)
        result = preview(company, source.name, start, end)
        self.assertEqual(result["status"], "VALIDATED_ONLY")
        from aintrix_os.financial_import import stage
        validated_stage = stage(company, source.name, start, end)
        self.assertEqual(validated_stage["status"], "VALIDATED_ONLY")
        self.assertFalse(validated_stage["posted"])
        from openpyxl import Workbook
        book = Workbook()
        book.active.append(HEADERS)
        source_row = self.source(account=account, cost_center=center, posting_date=start)
        book.active.append([source_row[key] for key in HEADERS])
        output = BytesIO()
        book.save(output)
        workbook = save_file("synthetic-validated-stage.xlsx", output.getvalue(), "Company", company, is_private=1)
        workbook_stage = stage(company, workbook.name, start, end)
        self.assertEqual(workbook_stage["status"], "VALIDATED_ONLY")
        self.assertNotEqual(workbook_stage["name"], validated_stage["name"])
        self.assertFalse(workbook_stage["posted"])
        self.assertEqual(len(result["source_sha256"]), 64)
        self.assertEqual(result["row_count"], 1)
        self.assertFalse(result["posting_enabled"])
        other_company = frappe.get_list("Company", filters={"name": ["!=", company]}, pluck="name", limit=1)[0]
        with self.assertRaises(frappe.PermissionError):
            preview(other_company, source.name, start, end)
        public = save_file("synthetic-public.csv", self.csv([self.source()]), "Company", company, is_private=0)
        with self.assertRaises(frappe.PermissionError):
            preview(company, public.name, "2099-06-01", "2099-06-30")
        for user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                preview(company, source.name, "2099-06-01", "2099-06-30")
        frappe.set_user("Administrator")
        self.assertEqual(before, {dt: frappe.db.count(dt) for dt in before})

    def test_exact_ambiguous_missing_and_invalid_ledger_matches(self):
        source = self.source()
        validated = self.validate([source])
        ledger = [{**source, "name": "synthetic-gl-1"}]
        result = match_rows(validated, ledger)
        self.assertEqual(result["rows"][0]["status"], "EXACT_FIELDS_MATCH")
        self.assertEqual(result["ledger_entries_without_unique_match"], [])
        self.assertFalse(result["reconciliation_established"])
        self.assertIsNone(result["bank_reconciled"])
        ambiguous = match_rows(validated, ledger + [{**source, "name": "synthetic-gl-2"}])
        self.assertEqual(ambiguous["rows"][0]["status"], "AMBIGUOUS")
        duplicate_source = self.validate([source, self.source(reference="different-id")])
        self.assertTrue(all(row["status"] == "AMBIGUOUS" for row in match_rows(duplicate_source, ledger)["rows"]))
        self.assertEqual(match_rows(validated, [dict(ledger[0], credit="1")])["rows"][0]["status"], "UNMATCHED")
        invalid = self.validate([self.source(debit="NaN")])
        self.assertEqual(match_rows(invalid, ledger)["rows"][0]["status"], "INVALID_SOURCE")

    def test_staging_is_idempotent_immutable_private_and_never_posts(self):
        from aintrix_os.financial_import import get_history, stage
        from frappe.utils.file_manager import save_file
        from aintrix_os.lab_reporting import environment_identity
        frappe.set_user("Administrator")
        environment_identity()
        company = "Workflow Test Venture"
        source = save_file("synthetic-stage.csv", self.csv([self.source(reference="staging-fixture")]), "Company", company, is_private=1)
        before = {dt: frappe.db.count(dt) for dt in ("GL Entry", "Journal Entry")}
        first = stage(company, source.name, "2099-06-01", "2099-06-30")
        second = stage(company, source.name, "2099-06-01", "2099-06-30")
        self.assertEqual(first["name"], second["name"])
        self.assertTrue(second["reused"])
        self.assertFalse(first["posted"])
        record = frappe.get_doc("Aintrix Financial Import", first["name"])
        self.assertEqual(record.status, "INVALID")
        self.assertEqual(record.owner, "Administrator")
        self.assertFalse(frappe.parse_json(record.validation_snapshot)["approved"])
        self.assertEqual(len([row for row in get_history(company, "2099-06-01", "2099-06-30") if row.name == first["name"]]), 1)
        for changes in ({"is_private": 0}, {"file_url": "/private/files/other.csv"}, {"attached_to_name": "other"}):
            source.reload().update(changes)
            with self.assertRaises(frappe.ValidationError):
                source.save()
        source.reload()
        self.assertTrue(source.is_private)
        with self.assertRaises(frappe.ValidationError):
            source.delete()
        with self.assertRaises(frappe.PermissionError):
            record.save()
        with self.assertRaises(frappe.ValidationError):
            record.delete()
        for user in ("Guest", "phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            with self.assertRaises(frappe.PermissionError):
                stage(company, source.name, "2099-06-01", "2099-06-30")
            with self.assertRaises(frappe.PermissionError):
                get_history(company, "2099-06-01", "2099-06-30")
        frappe.set_user("Administrator")
        self.assertEqual(before, {dt: frappe.db.count(dt) for dt in before})
