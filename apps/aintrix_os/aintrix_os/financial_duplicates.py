"""Read-only cross-file duplicate candidates, never an accounting deduplication policy."""
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256

import frappe

from aintrix_os.lab_reporting import company_scope, reporting_dates
from aintrix_os.report_exports import download_report
from aintrix_os.financial_import import TRANSACTION_STAGE_KEY_PREFIX

MAX_IMPORTS=100
MAX_SNAPSHOT_BYTES=8*1024*1024
MAX_RECORDED_ROWS=5000


def find_candidates(records):
    """Newest evidence per byte checksum; different references are not conflated."""
    grouped=defaultdict(dict)
    selected=set()
    scanned=eligible=0
    for record in records:
        snapshot=frappe.parse_json(record.validation_snapshot)
        if not isinstance(snapshot,dict) or snapshot.get("company")!=record.company or snapshot.get("source_sha256")!=record.source_sha256:
            raise ValueError("Staged source snapshot identity is inconsistent.")
        identity=(record.source_sha256,record.get("source_format") or snapshot.get("source_format") or "legacy-unspecified",
                  str(snapshot.get("from_date")),str(snapshot.get("to_date")))
        if identity in selected:continue
        selected.add(identity)
        if snapshot.get("status")=="REJECTED_SOURCE":continue
        rows=snapshot.get("rows")
        if not isinstance(rows,list):raise ValueError("Staged source rows are invalid.")
        scanned+=len(rows)
        if scanned>MAX_RECORDED_ROWS:raise ValueError("Narrow the duplicate report to at most 5,000 recorded rows.")
        for row in rows:
            if row.get("valid") is not True:continue
            values=row.get("values") or {}
            try:
                if values["company"]!=record.company:raise ValueError
                posting_date=date.fromisoformat(values["posting_date"]).isoformat()
                debit,credit=(Decimal(str(values[field])) for field in ("debit","credit"))
                if any(not amount.is_finite() or amount<0 or amount>Decimal("999999999999.999999") or amount.as_tuple().exponent < -6 for amount in (debit,credit)):raise ValueError
                debit,credit=debit.normalize(),credit.normalize()
                key=(record.company,values["reference"].strip(),posting_date,values["account"],values["cost_center"],values["currency"],debit,credit)
            except (KeyError,TypeError,ValueError,InvalidOperation) as exc:
                raise ValueError("Staged source contains invalid normalized values.") from exc
            eligible+=1
            # Input is ordered newest first. Revalidation of identical bytes is
            # history, not another source occurrence or a second transaction.
            grouped[key].setdefault(record.source_sha256,dict(import_name=record.name,source_file=record.source_file,
                source_sha256=record.source_sha256,source_row=row["source_row"]))
    candidates=[]
    for key,occurrences in grouped.items():
        if len(occurrences)<2:continue
        company,reference,posting_date,account,center,currency,debit,credit=key
        candidates.append(dict(fingerprint=sha256(frappe.as_json([str(value) for value in key]).encode()).hexdigest(),
            company=company,reference=reference,posting_date=posting_date,account=account,cost_center=center,currency=currency,
            debit=format(debit,"f"),credit=format(credit,"f"),review_required=True,
            occurrences=sorted(occurrences.values(),key=lambda row:(row["source_sha256"],row["import_name"]))))
    candidates.sort(key=lambda row:row["fingerprint"])
    return dict(candidates=candidates,candidate_group_count=len(candidates),recorded_rows_scanned=scanned,eligible_row_observations=eligible,
        duplicate_policy_applied=False,records_merged=False,posting_enabled=False,
        comparison_rule="Exact normalized reference, Company, date, Account, Cost Center, currency, debit and credit across distinct byte checksums.",
        limitations="Review candidates only. Newest evidence is selected per checksum, file format and reporting period before excluding invalid/rejected rows. Different references and unapproved business matching rules are not inferred. Equal bytes across validator revisions count once per normalized row.")


@frappe.whitelist(methods=["GET"])
def get_candidates(company,from_date,to_date):
    company_scope(company)
    start,end=reporting_dates(from_date,to_date)
    frappe.has_permission("Aintrix Financial Import","read",throw=True)
    # Bounded metadata query before loading any potentially large JSON snapshots.
    # SQL columns are fixed and all scope/date values are bound parameters.
    sizes=frappe.db.sql("""select name,length(validation_snapshot) as snapshot_bytes
        from `tabAintrix Financial Import` where company=%s and period_start>=%s and period_end<=%s
        and stage_key not like %s
        order by creation desc,name desc limit 101""",(company,start,end,TRANSACTION_STAGE_KEY_PREFIX + "%"),as_dict=True)
    if len(sizes)>MAX_IMPORTS or sum(row.snapshot_bytes or 0 for row in sizes)>MAX_SNAPSHOT_BYTES:
        frappe.throw("Narrow the duplicate report to 100 imports and 8 MiB of evidence.")
    records=frappe.get_list("Aintrix Financial Import",filters={"company":company,"name":["in",[row.name for row in sizes]]},
        fields=["name","company","source_file","source_sha256","validation_snapshot"],order_by="creation desc,name desc",limit=MAX_IMPORTS) if sizes else []
    if len(records)!=len(sizes):raise frappe.PermissionError
    if records:
        from pathlib import PurePosixPath
        frappe.has_permission("File","read",throw=True)
        files={row.name:row for row in frappe.get_list("File",filters={"name":["in",list({r.source_file for r in records})]},
            fields=["name","file_name","is_private","attached_to_doctype","attached_to_name"],limit=MAX_IMPORTS)}
        for record in records:
            source=files.get(record.source_file)
            if not source or not source.is_private or source.attached_to_doctype!="Company" or source.attached_to_name!=company:raise frappe.PermissionError
            record.source_format=PurePosixPath(source.file_name).suffix.lower()
    try:result=find_candidates(records)
    except ValueError as exc:frappe.throw(str(exc))
    return dict(company=company,from_date=start,to_date=end,source_import_count=len(records),**result)


@frappe.whitelist(methods=["GET"])
def export_candidates(company,from_date,to_date,file_type="CSV"):
    result=get_candidates(company,from_date,to_date)
    frappe.permissions.can_export("Aintrix Financial Import",raise_exception=True)
    download_report("Potential Cross-file Import Duplicates",["Reference (candidate only)","Date","Account","Cost Center","Currency","Debit","Credit","Import","Source SHA256","Source row"],
        [[row["reference"],row["posting_date"],row["account"],row["cost_center"],row["currency"],row["debit"],row["credit"],source["import_name"],source["source_sha256"],source["source_row"]]
         for row in result["candidates"] for source in row["occurrences"]],file_type)
