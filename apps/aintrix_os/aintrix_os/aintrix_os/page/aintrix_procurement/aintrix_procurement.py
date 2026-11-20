"""Compare actual native draft quotation lines without ranking or awarding them."""

import frappe
from frappe import _
from frappe.utils import getdate

from aintrix_os.lab_reporting import company_scope
from aintrix_os.report_exports import download_report


@frappe.whitelist(methods=["GET"])
def compare_request(company, request_name):
    company_scope(company)
    request = frappe.get_doc("Material Request", request_name)
    request.check_permission("read")
    if request.company != company or request.docstatus != 0 or request.material_request_type != "Purchase":
        frappe.throw(_("Select a draft Purchase request in this Company."))
    quotes = frappe.get_list(
        "Supplier Quotation", filters={"company": company, "docstatus": 0},
        fields=["name", "supplier", "currency", "valid_till"], limit=0,
    )
    by_name = {quote.name: quote for quote in quotes}
    items = {item.name: item for item in request.items}
    company_currency = frappe.db.get_value("Company", company, "default_currency")
    today = getdate()
    lines = frappe.get_all(
        "Supplier Quotation Item",
        filters={"parenttype": "Supplier Quotation", "parent": ["in", list(by_name)], "material_request": request.name},
        fields=["parent", "material_request_item", "item_code", "qty", "uom", "rate", "net_amount"],
        order_by="parent asc, idx asc", limit=0,
    ) if by_name else []
    for line in lines:
        quote = by_name[line.parent]
        item = items.get(line.material_request_item)
        line.supplier = quote.supplier
        line.currency = quote.currency
        line.comparable = bool(
            item and line.item_code == item.item_code and line.qty == item.qty and line.uom == item.uom
            and quote.currency == company_currency and (not quote.valid_till or getdate(quote.valid_till) >= today)
        )
    reviews = frappe.get_list("Aintrix Vendor Review", filters={"company": company, "purchase_request": request.name},
                              fields=["name", "supplier", "review_status", "modified"], limit=0)
    responded = {line.supplier for line in lines}
    return {"request": request.name, "rows": lines, "vendor_reviews": reviews,
            "missing_responses": sorted({row.supplier for row in reviews} - responded),
            "unquoted_items": [item.item_code for name, item in items.items()
                               if name not in {line.material_request_item for line in lines}]}


@frappe.whitelist(methods=["GET"])
def export_comparison(company, request_name, file_type="CSV"):
    result = compare_request(company, request_name)
    frappe.permissions.can_export("Supplier Quotation", raise_exception=True)
    download_report("Draft Quotation Comparison", ["Quotation", "Supplier", "Item", "Quantity", "Unit", "Currency", "Rate", "Net amount", "Comparable"],
                    [[row.parent, row.supplier, row.item_code, row.qty, row.uom, row.currency, row.rate,
                      row.net_amount, str(row.comparable)] for row in result["rows"]], file_type)
