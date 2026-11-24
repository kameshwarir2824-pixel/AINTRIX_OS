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
    def write_context(self):
        from aintrix_os.lab_reporting import environment_identity
        frappe.set_user("Administrator")
        environment_identity()
        return "Workflow Test Venture"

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

    def test_rejected_sources_have_immutable_failure_evidence(self):
        from aintrix_os.financial_import import stage, export_errors, compare_ledger
        from frappe.utils.file_manager import save_file
        from hashlib import sha256
        company=self.write_context()
        counts={dt:frappe.db.count(dt) for dt in ("GL Entry","Journal Entry","Data Import")}
        for filename,content in [("rejected-headers.csv",b"wrong,headers\n1,2\n"), ("rejected-workbook.xlsx",b"not an XLSX archive"), ("rejected-encoding.csv",b"\xff\x00")]:
            source=save_file(filename,content,"Company",company,is_private=1)
            # Native File may transcode unsupported text encodings. The audit
            # checksum describes the actual managed source bytes, not a guessed
            # reconstruction of the upload transport.
            with open(source.get_full_path(),"rb") as stream:managed_content=stream.read()
            result=preview(company,source.name,"2099-06-01","2099-06-30")
            self.assertEqual(result["status"],"REJECTED_SOURCE")
            self.assertFalse(result["parser_completed"])
            self.assertIsNone(result["row_count"])
            self.assertEqual(result["source_sha256"],sha256(managed_content).hexdigest())
            saved=stage(company,source.name,"2099-06-01","2099-06-30")
            self.assertEqual(saved["status"],"REJECTED_SOURCE")
            self.assertEqual(stage(company,source.name,"2099-06-01","2099-06-30")["name"],saved["name"])
            retained=frappe.get_doc("Aintrix Financial Import",saved["name"])
            self.assertEqual(retained.owner,"Administrator")
            self.assertTrue(retained.creation)
            self.assertEqual(str(retained.period_start),"2099-06-01")
            self.assertEqual(str(retained.period_end),"2099-06-30")
            snapshot=frappe.parse_json(retained.validation_snapshot)
            self.assertTrue(snapshot["source_errors"])
            self.assertFalse(snapshot["posted"])
            self.assertFalse(compare_ledger(company,source.name,"2099-06-01","2099-06-30")["comparison_available"])
            for file_type in ("CSV","XLSX"):
                export_errors(company,source.name,"2099-06-01","2099-06-30",file_type)
                self.assertTrue(frappe.local.response.filecontent)
            with self.assertRaises(frappe.ValidationError):source.delete()
        self.assertEqual(counts,{dt:frappe.db.count(dt) for dt in counts})

    def test_file_format_is_part_of_validation_identity(self):
        from aintrix_os.financial_import import stage
        from frappe.utils.file_manager import save_file
        company=self.write_context()
        source=save_file("same-bytes.csv",self.csv([self.source(reference="format-identity")]),"Company",company,is_private=1)
        csv_stage=stage(company,source.name,"2099-06-01","2099-06-30")
        alias=frappe.get_doc(doctype="File",file_name="same-bytes.xlsx",file_url=source.file_url,is_private=1,attached_to_doctype="Company",attached_to_name=company).insert()
        xlsx_stage=stage(company,alias.name,"2099-06-01","2099-06-30")
        self.assertNotEqual(csv_stage["name"],xlsx_stage["name"])
        self.assertEqual(xlsx_stage["status"],"REJECTED_SOURCE")

    def test_normalized_cross_file_candidates_preserve_distinctions(self):
        from aintrix_os.financial_duplicates import find_candidates
        def evidence(name,checksum,**changes):
            values=self.source(**changes)
            return frappe._dict(name=name,company=values["company"],source_file="file-"+name,source_sha256=checksum,
                validation_snapshot=frappe.as_json(dict(company=values["company"],source_sha256=checksum,status="VALIDATED_ONLY",
                    rows=[dict(source_row=2,valid=True,values=values)])))
        first=evidence("newest","a"*64)
        older=evidence("older","a"*64)
        second=evidence("second","b"*64,debit="100.1000")
        result=find_candidates([first,second,older])
        self.assertEqual(result["candidate_group_count"],1)
        self.assertEqual(len(result["candidates"][0]["occurrences"]),2)
        self.assertNotIn("older",[r["import_name"] for r in result["candidates"][0]["occurrences"]])
        self.assertFalse(result["duplicate_policy_applied"])
        self.assertFalse(result["records_merged"])
        newest_invalid=evidence("invalid","a"*64)
        invalid_snapshot=frappe.parse_json(newest_invalid.validation_snapshot)
        invalid_snapshot["rows"][0]["valid"]=False
        newest_invalid.validation_snapshot=frappe.as_json(invalid_snapshot)
        self.assertEqual(find_candidates([newest_invalid,second,older])["candidate_group_count"],0)
        invalid_snapshot["status"]="REJECTED_SOURCE"
        invalid_snapshot["rows"]=[]
        newest_invalid.validation_snapshot=frappe.as_json(invalid_snapshot)
        self.assertEqual(find_candidates([newest_invalid,second,older])["candidate_group_count"],0)
        # A rejected reinterpretation as XLSX does not invalidate a distinct CSV
        # validation identity with the same raw bytes.
        newest_invalid.source_format=".xlsx"
        older.source_format=".csv"
        self.assertEqual(find_candidates([newest_invalid,second,older])["candidate_group_count"],1)
        for changes in (dict(reference="different"),dict(currency="USD"),dict(company="Other"),dict(debit="101")):
            self.assertEqual(find_candidates([first,evidence("other","c"*64,**changes)])["candidate_group_count"],0)
        for user in ("Guest","phase2-workflow-restricted@example.invalid"):
            frappe.set_user(user)
            from aintrix_os.financial_duplicates import get_candidates
            with self.assertRaises(frappe.PermissionError):get_candidates("Workflow Test Venture","2099-06-01","2099-06-30")
        frappe.set_user("Administrator")

    def test_actual_oversize_source_never_gets_partial_checksum_evidence(self):
        from aintrix_os.financial_import import stage
        from frappe.utils.file_manager import save_file
        company=self.write_context()
        source=save_file("synthetic-oversize.csv",b"x"*(MAX_BYTES+1),"Company",company,is_private=1)
        source.file_size=1
        source.save()
        before=frappe.db.count("Aintrix Financial Import")
        with self.assertRaises(frappe.ValidationError):stage(company,source.name,"2099-06-01","2099-06-30")
        self.assertEqual(frappe.db.count("Aintrix Financial Import"),before)
        source.delete()

    def test_file_reports_exclude_transaction_namespace(self):
        from aintrix_os.finance_governance import record_financial_transaction
        from aintrix_os.financial_duplicates import get_candidates
        from aintrix_os.financial_import import get_history
        company = self.write_context()
        transaction = record_financial_transaction(company=company, posting_date="2098-07-01",
            amount="1.00", currency="INR", category="Revenue", counterparty="Synthetic test party",
            description="Synthetic namespace compatibility test", payment_method="Cash")
        report = get_candidates(company, "2098-07-01", "2098-07-31")
        self.assertEqual(report["source_import_count"], 0)
        self.assertFalse(any(row.name == "txn:" + transaction["transaction_id"]
                             for row in get_history(company, "2098-07-01", "2098-07-31")))

    def test_file_report_still_denies_missing_staged_source(self):
        from aintrix_os.financial_duplicates import get_candidates
        company = self.write_context()
        previous = frappe.flags.aintrix_financial_stage
        try:
            frappe.flags.aintrix_financial_stage = True
            frappe.get_doc(doctype="Aintrix Financial Import", company=company,
                source_file="missing-synthetic-private-source", source_sha256="a" * 64,
                period_start="2098-08-01", period_end="2098-08-31", status="VALIDATED_ONLY",
                validation_snapshot="{}", stage_key=frappe.generate_hash(length=64)).insert(ignore_links=True)
        finally:
            frappe.flags.aintrix_financial_stage = previous
        with self.assertRaises(frappe.PermissionError):
            get_candidates(company, "2098-08-01", "2098-08-31")
