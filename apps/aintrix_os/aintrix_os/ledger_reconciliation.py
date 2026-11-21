"""Read-only reference and period-balance diagnostics; no accounting policy."""
from collections import defaultdict
from decimal import Decimal
import frappe


def inspect_rows(company, rows):
    if frappe.session.user != "Administrator" or frappe.local.site not in (
        "aintrix-phase2-workflow.localhost", "aintrix-native-gl-test.localhost"
    ):
        raise frappe.PermissionError
    frappe.get_doc("Company", company).check_permission("read")
    if any(row.company != company for row in rows):
        raise frappe.PermissionError
    if len(rows) > 1000:
        frappe.throw("Narrow the diagnostics to at most 1,000 GL rows.")
    accounts = {row.name: row for row in frappe.get_list("Account", filters={"name": ["in", sorted({r.account for r in rows})]},
        fields=["name", "company", "is_group", "disabled"], limit=0)} if rows else {}
    center_names = sorted({row.cost_center for row in rows if row.cost_center})
    centers = {row.name: row.company for row in frappe.get_list("Cost Center", filters={"name": ["in", center_names]},
        fields=["name", "company"], limit=0)} if center_names else {}
    references = defaultdict(set)
    for row in rows:
        references[row.voucher_type].add(row.voucher_no)
    verified = {}
    for doctype, names in references.items():
        if not doctype or not frappe.db.exists("DocType", doctype) or not frappe.get_meta(doctype).has_field("company"):
            verified[doctype] = set()
            continue
        verified[doctype] = set(frappe.get_list(doctype, filters={"name": ["in", sorted(names)], "company": company}, pluck="name", limit=0))
    diagnostics = []
    debit, credit = Decimal(0), Decimal(0)
    for row in rows:
        debit += Decimal(str(row.debit or 0))
        credit += Decimal(str(row.credit or 0))
        issues = []
        account = accounts.get(row.account)
        if not account or account.company != company or account.is_group:
            issues.append("Missing or incompatible account reference")
        elif account.disabled:
            issues.append("Account currently disabled; historical posting validity not inferred")
        if row.cost_center and centers.get(row.cost_center) != company:
            issues.append("Missing or incompatible Cost Center reference")
        if row.voucher_no not in verified.get(row.voucher_type, set()):
            issues.append("Missing or unsupported Company voucher reference")
        diagnostics.append({"entry": row.name, "issues": issues, "cost_center_unassigned": not bool(row.cost_center)})
    return {"rows": diagnostics, "entry_count": len(rows), "debit": debit, "credit": credit,
        "period_balanced": debit == credit if rows else None,
        "review_count": sum(bool(row["issues"]) for row in diagnostics),
        "unassigned_cost_center_count": sum(row["cost_center_unassigned"] for row in diagnostics),
        "bank_reconciled": None, "bank_reconciliation_evaluated": False, "accounting_policy_evaluated": False}
