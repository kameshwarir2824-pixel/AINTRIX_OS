"""Bounded synthetic financial source validation. Never creates accounting entries."""

import csv
import re
from collections import Counter
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import PurePosixPath
from zipfile import BadZipFile, ZipFile
from xml.etree.ElementTree import iterparse, ParseError

import frappe

from aintrix_os.lab_reporting import company_scope, reporting_dates
from aintrix_os.report_exports import download_report

HEADERS = ("reference", "company", "posting_date", "account", "cost_center", "currency", "debit", "credit")
MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 1000
VALIDATOR_VERSION = "synthetic-v3"
# Shared storage also retains transaction evidence; it is not a file validation.
TRANSACTION_STAGE_KEY_PREFIX = "txn:"


def check_worksheet(content):
    """Validate actual cell coordinates without trusting XLSX dimension metadata."""
    try:
        xml = content.decode("utf-8-sig")
    except UnicodeError as exc:
        raise ValueError("Use UTF-8 worksheet XML.") from exc
    if "\x00" in xml or re.search(r"<!\s*(?:DOCTYPE|ENTITY)", xml, re.IGNORECASE):
        raise ValueError("Worksheet XML declarations/entities are not supported.")
    coordinates, row_numbers = set(), set()
    current_row = None
    last_row, last_column = 0, 0
    try:
        for event, element in iterparse(StringIO(xml), events=("start", "end")):
            tag = element.tag.rsplit("}", 1)[-1]
            if event == "start" and tag == "row":
                raw = element.get("r", "")
                if not re.fullmatch(r"[1-9][0-9]{0,3}", raw) or not last_row < int(raw) <= MAX_ROWS + 1 or raw in row_numbers:
                    raise ValueError("Worksheet exceeds row limits or has ambiguous row coordinates.")
                current_row = int(raw)
                last_row, last_column = current_row, 0
                row_numbers.add(raw)
            elif event == "start" and tag == "c":
                reference = element.get("r", "")
                match = re.fullmatch(r"[A-H]([1-9][0-9]{0,3})", reference)
                column = ord(reference[0]) - ord("A") + 1 if match else 0
                if not match or int(match.group(1)) != current_row or reference in coordinates or column <= last_column:
                    raise ValueError("Worksheet exceeds eight columns or has ambiguous cell coordinates.")
                coordinates.add(reference)
                last_column = column
            elif event == "start" and tag == "f":
                raise ValueError("Formula cells are not supported.")
            elif event == "end":
                if tag == "row":
                    current_row = None
                element.clear()
    except ParseError as exc:
        raise ValueError("Use valid worksheet XML.") from exc


def read_source(filename, content):
    """Reject executable cells, archive expansion, ambiguous headers and truncation."""
    if not isinstance(content, bytes) or not content or len(content) > MAX_BYTES:
        raise ValueError("Source must contain 1 byte to 2 MiB.")
    suffix = PurePosixPath(filename).suffix.lower()
    if suffix == ".csv":
        try:
            text = content.decode("utf-8-sig")
            if "\x00" in text:
                raise ValueError("NUL bytes are not supported.")
            table = list(csv.reader(StringIO(text, newline=""), strict=True))
        except (UnicodeError, csv.Error) as exc:
            raise ValueError("Use a valid UTF-8 CSV file.") from exc
    elif suffix == ".xlsx":
        from openpyxl.utils.exceptions import InvalidFileException
        try:
            with ZipFile(BytesIO(content)) as archive:
                members = archive.infolist()
                if (len(members) > 100 or sum(item.file_size for item in members) > 8 * MAX_BYTES
                        or any(item.flag_bits & 1 for item in members)
                        or any("externalLinks/" in item.filename or "vbaProject" in item.filename for item in members)):
                    raise ValueError("Unsupported or oversized workbook archive.")
            from openpyxl import load_workbook
            book = load_workbook(BytesIO(content), read_only=True, data_only=False, keep_links=False)
            try:
                if len(book.sheetnames) != 1:
                    raise ValueError("Use exactly one worksheet.")
                sheet = book.active
                if sheet.max_row and sheet.max_row > MAX_ROWS + 1 or sheet.max_column and sheet.max_column > len(HEADERS):
                    raise ValueError("Workbook exceeds row or column limits.")
                # Read-only openpyxl uses this physical worksheet part. Inspect
                # its bounded XML, then discard untrusted declared dimensions.
                with ZipFile(BytesIO(content)) as archive:
                    check_worksheet(archive.read(sheet._worksheet_path))
                sheet.reset_dimensions()
                table = []
                for cells in sheet.iter_rows():
                    if len(table) > MAX_ROWS:
                        raise ValueError("Use at most 1,000 source rows.")
                    if any(cell.data_type in ("f", "e") for cell in cells):
                        raise ValueError("Formula and error cells are not supported.")
                    if len(cells) > len(HEADERS):
                        raise ValueError("Use exactly eight worksheet columns.")
                    table.append([cell.value if cell.value is not None else "" for cell in cells])
            finally:
                book.close()
        except (BadZipFile, OSError, KeyError, InvalidFileException, SyntaxError) as exc:
            raise ValueError("Use a valid XLSX workbook.") from exc
    else:
        raise ValueError("Only CSV and XLSX are supported.")
    if not table or tuple(table[0]) != HEADERS:
        raise ValueError("Headers must exactly match the synthetic template, in order.")
    if not 1 <= len(table) - 1 <= MAX_ROWS:
        raise ValueError("Use 1 to 1,000 source rows.")
    if any(len(row) != len(HEADERS) for row in table[1:]):
        raise ValueError("Each row must have exactly eight columns.")
    return [dict(zip(HEADERS, row)) for row in table[1:]]


def validate_rows(rows, company, currency, start, end, accounts, centers, fiscal_periods):
    """Pure calculation using explicitly authorized native master snapshots."""
    references = Counter(str(row["reference"]).strip() for row in rows)
    seen = set()
    result = []
    totals = {"debit": Decimal(0), "credit": Decimal(0)}
    for number, source in enumerate(rows, 2):
        row = {key: str(value).strip() for key, value in source.items()}
        errors = []
        reference = row["reference"]
        if not reference or len(reference) > 140:
            errors.append("reference: required, maximum 140 characters")
        if references[reference] > 1:
            errors.append("reference: duplicate in source")
        fingerprint = sha256(frappe.as_json(row).encode()).hexdigest()
        if fingerprint in seen:
            errors.append("row: duplicate content in source")
        seen.add(fingerprint)
        if row["company"] != company:
            errors.append("company: must match selected Company")
        if row["currency"] != currency:
            errors.append("currency: must match Company currency")
        account = accounts.get(row["account"])
        if not account or account["is_group"] or account["disabled"]:
            errors.append("account: select an enabled leaf Account in this Company")
        elif account["account_currency"] and account["account_currency"] != currency:
            errors.append("account: account currency is incompatible")
        if row["cost_center"] not in centers:
            errors.append("cost_center: select an enabled leaf Cost Center in this Company")
        try:
            raw_date = source["posting_date"]
            if isinstance(raw_date, datetime):
                if raw_date.time().isoformat() != "00:00:00":
                    raise ValueError
                posting_date = raw_date.date()
            elif isinstance(raw_date, date):
                posting_date = raw_date
            else:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["posting_date"]):
                    raise ValueError
                posting_date = date.fromisoformat(row["posting_date"])
            if not start <= posting_date <= end:
                errors.append("posting_date: outside selected period")
            if sum(begin <= posting_date <= finish for begin, finish in fiscal_periods) != 1:
                errors.append("posting_date: requires exactly one enabled Company fiscal year")
            row["posting_date"] = posting_date.isoformat()
        except (ValueError, TypeError):
            errors.append("posting_date: use YYYY-MM-DD or a date cell")
        amounts = {}
        for field in ("debit", "credit"):
            try:
                amount = Decimal(row[field])
                if not amount.is_finite() or amount < 0 or amount > Decimal("999999999999.999999") or amount.as_tuple().exponent < -6:
                    raise ValueError
                amounts[field] = amount
                row[field] = format(amount, "f")
            except (InvalidOperation, ValueError):
                errors.append(field + ": use a finite nonnegative amount with at most six decimal places")
        if len(amounts) == 2 and ((amounts["debit"] > 0) == (amounts["credit"] > 0)):
            errors.append("amount: exactly one of debit or credit must be positive")
        if not errors:
            for field in totals:
                totals[field] += amounts[field]
        result.append({"source_row": number, "values": row, "errors": errors, "valid": not errors})
    invalid = sum(not row["valid"] for row in result)
    return {"status": "INVALID" if invalid else "VALIDATED_ONLY", "rows": result,
            "row_count": len(result), "invalid_row_count": invalid, "valid_row_count": len(result) - invalid,
            "valid_row_debit": format(totals["debit"], "f"), "valid_row_credit": format(totals["credit"], "f"),
            "valid_rows_balanced": totals["debit"] == totals["credit"] if not invalid else None,
            "posting_enabled": False, "posted": False, "approved": False, "validator_version": VALIDATOR_VERSION,
            "parser_completed": True, "source_errors": [],
            "native_accounting_validation_executed": False, "duplicate_scope": "within this source file only",
            "limitations": "Synthetic validation template; not an approved import standard. Preview is not persisted until explicitly staged. Duplicate row checks cover this file only. No approval or posting."}


@frappe.whitelist(methods=["POST"])
def preview(company, source_file, from_date, to_date):
    company_scope(company)
    start, end = reporting_dates(from_date, to_date)
    document = frappe.get_doc("File", source_file)
    document.check_permission("read")
    if (not document.is_private or document.is_folder or document.attached_to_doctype != "Company"
            or document.attached_to_name != company or not (document.file_url or "").startswith("/private/files/")):
        frappe.throw("Select a private local source attached to the selected Company.", frappe.PermissionError)
    if document.file_size is None or document.file_size > MAX_BYTES:
        frappe.throw("Source must contain 1 byte to 2 MiB.")
    # Read exact bytes: File.get_content may decode text and change checksum semantics.
    document.validate_file_path()
    with open(document.get_full_path(), "rb") as stream:
        content = stream.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        frappe.throw("Source exceeds 2 MiB; no partial checksum will be retained.")
    for doctype in ("Account", "Cost Center", "Fiscal Year"):
        frappe.has_permission(doctype, "read", throw=True)
    accounts = {row.name: row for row in frappe.get_list("Account", filters={"company": company},
        fields=["name", "is_group", "disabled", "account_currency"], limit=0)}
    centers = set(frappe.get_list("Cost Center", filters={"company": company, "is_group": 0, "disabled": 0}, pluck="name", limit=0))
    # Native ERPNext: an empty Fiscal Year Company table means all Companies.
    from erpnext.accounts.utils import get_fiscal_years
    years = get_fiscal_years(company=company, verbose=0)
    periods = [(frappe.utils.getdate(year.year_start_date), frappe.utils.getdate(year.year_end_date)) for year in years]
    try:
        rows = read_source(document.file_name, content)
        result = validate_rows(rows, company, frappe.db.get_value("Company", company, "default_currency"), start, end, accounts, centers, periods)
    except ValueError as exc:
        result = {"status": "REJECTED_SOURCE", "rows": [], "row_count": None,
            "valid_row_count": None, "invalid_row_count": None, "valid_row_debit": None, "valid_row_credit": None,
            "valid_rows_balanced": None, "parser_completed": False, "source_errors": [str(exc)],
            "validator_version": VALIDATOR_VERSION, "posting_enabled": False, "posted": False, "approved": False,
            "native_accounting_validation_executed": False, "duplicate_scope": "not evaluated: source could not be parsed",
            "limitations": "Rejected source; no row counts, accounting validity, approval or posting are established."}
    return {**result, "source_file": document.name, "source_sha256": sha256(content).hexdigest(),
            "source_size_bytes": len(content), "source_size_metadata_consistent": document.file_size == len(content),
            "source_format": PurePosixPath(document.file_name).suffix.lower(), "company": company, "from_date": start, "to_date": end}


@frappe.whitelist(methods=["POST"])
def export_errors(company, source_file, from_date, to_date, file_type="CSV"):
    result = preview(company, source_file, from_date, to_date)
    frappe.permissions.can_export("File", raise_exception=True)
    errors = [[result["source_sha256"], row["source_row"], "; ".join(row["errors"])] for row in result["rows"] if row["errors"]]
    errors += [[result["source_sha256"], "File", error] for error in result["source_errors"]]
    download_report("Synthetic Import Errors", ["Source SHA256", "Source row", "Errors"], errors, file_type)


@frappe.whitelist(methods=["GET"])
def template(company, file_type="CSV"):
    company_scope(company)
    frappe.permissions.can_export("File", raise_exception=True)
    download_report("Synthetic Validation Template", list(HEADERS), [], file_type)


def match_rows(validation, ledger_rows):
    """Exact accounting-field diagnostics; matching never establishes reconciliation."""
    from collections import defaultdict
    candidates = defaultdict(list)
    def key(row):
        return (str(row["posting_date"]), row["account"], row.get("cost_center") or "",
                Decimal(str(row["debit"])), Decimal(str(row["credit"])))
    for row in ledger_rows:
        candidates[key(row)].append(row["name"])
    source_candidates = Counter(key(row["values"]) for row in validation["rows"] if row["valid"])
    matched, results = set(), []
    for row in validation["rows"]:
        names = candidates.get(key(row["values"]), []) if row["valid"] else []
        if not row["valid"]:
            status = "INVALID_SOURCE"
        elif not names:
            status = "UNMATCHED"
        elif len(names) != 1 or source_candidates[key(row["values"])] != 1:
            status = "AMBIGUOUS"
        else:
            status = "EXACT_FIELDS_MATCH"
            matched.update(names)
        results.append({"source_row": row["source_row"], "status": status, "candidate_entries": names})
    return {"rows": results, "counts": dict(Counter(row["status"] for row in results)),
        "ledger_entries_without_unique_match": [row["name"] for row in ledger_rows if row["name"] not in matched],
        "bank_reconciled": None, "reconciliation_established": False,
        "matching_fields": ["posting_date", "account", "cost_center", "debit", "credit"],
        "limitations": "Exact field comparison only; source reference, counterparty, bank evidence, approval and posting authenticity are not established."}


@frappe.whitelist(methods=["POST"])
def compare_ledger(company, source_file, from_date, to_date):
    validation = preview(company, source_file, from_date, to_date)
    if not validation["parser_completed"]:
        return {"company": company, "source_sha256": validation["source_sha256"], "comparison_available": False,
                "reason": "Source could not be parsed", "rows": [], "counts": {}, "reconciliation_established": False}
    from aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting import get_ledger
    ledger = get_ledger(company, from_date, to_date)
    return {"company": company, "currency": ledger["currency"], "source_sha256": validation["source_sha256"],
        "from_date": ledger["from_date"], "to_date": ledger["to_date"], **match_rows(validation, ledger["rows"])}


@frappe.whitelist(methods=["POST"])
def stage(company, source_file, from_date, to_date):
    company_scope(company)
    # Consistent lock order: Company, source File, import key. Serializes retries
    # and uses current reads rather than a stale duplicate-check snapshot.
    frappe.get_doc("Company", company, for_update=True).check_permission("read")
    frappe.get_doc("File", source_file, for_update=True).check_permission("read")
    result = preview(company, source_file, from_date, to_date)
    key = sha256(frappe.as_json([result["validator_version"], result["source_format"], company, result["source_sha256"], str(result["from_date"]), str(result["to_date"])]).encode()).hexdigest()
    existing = frappe.db.get_value("Aintrix Financial Import", key, "name", for_update=True)
    if existing:
        record = frappe.get_doc("Aintrix Financial Import", existing, for_update=True)
        record.check_permission("read")
        return {"name": record.name, "status": record.status, "reused": True, "posted": False}
    old_flag = frappe.flags.aintrix_financial_stage
    try:
        frappe.flags.aintrix_financial_stage = True
        record = frappe.get_doc(doctype="Aintrix Financial Import", company=company, source_file=source_file,
            source_sha256=result["source_sha256"], period_start=result["from_date"], period_end=result["to_date"],
            status=result["status"], validation_snapshot=frappe.as_json(result), stage_key=key).insert()
    finally:
        frappe.flags.aintrix_financial_stage = old_flag
    return {"name": record.name, "status": record.status, "reused": False, "posted": False}


@frappe.whitelist(methods=["GET"])
def get_history(company, from_date, to_date):
    company_scope(company)
    start, end = reporting_dates(from_date, to_date)
    rows = frappe.get_list("Aintrix Financial Import", filters={"company": company, "period_start": [">=", start], "period_end": ["<=", end],
                 "stage_key": ["not like", TRANSACTION_STAGE_KEY_PREFIX + "%"]},
        fields=["name", "company", "source_file", "source_sha256", "period_start", "period_end", "status", "owner", "creation"],
        order_by="creation desc, name desc", limit=1001)
    if len(rows) > 1000:
        frappe.throw("Narrow import history to at most 1,000 records.")
    return rows


@frappe.whitelist(methods=["GET"])
def export_history(company, from_date, to_date, file_type="CSV"):
    rows = get_history(company, from_date, to_date)
    frappe.permissions.can_export("Aintrix Financial Import", raise_exception=True)
    download_report("Staged Import Validation History", ["Import", "Company", "File", "SHA256", "From", "To", "Validation status (not posting)", "Submitted by", "Recorded at"],
        [[row.name, row.company, row.source_file, row.source_sha256, row.period_start, row.period_end, row.status, row.owner, row.creation] for row in rows], file_type)


def protect_staged_source(doc, deleting=False):
    """Native File guards run before metadata changes or filesystem removal."""
    if (doc.is_new() or not frappe.db.exists("DocType", "Aintrix Financial Import")):
        return
    frappe.db.get_value("File", doc.name, "name", for_update=True)
    referenced = frappe.db.get_value("Aintrix Financial Import", {"source_file": doc.name}, "name", for_update=True)
    if referenced and (deleting or any(doc.has_value_changed(field) for field in
            ("file_url", "file_name", "is_private", "content_hash", "attached_to_doctype", "attached_to_name"))):
        frappe.throw("Staged financial source evidence is immutable and must remain private.")
