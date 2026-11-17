"""Compare actual native draft quotation lines without ranking or awarding them."""

import frappe
from frappe import _
from frappe.utils import getdate

from aintrix_os.lab_reporting import company_scope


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
    if not quotes:
        return {"request": request.name, "rows": []}
    by_name = {quote.name: quote for quote in quotes}
    items = {item.name: item for item in request.items}
    company_currency = frappe.db.get_value("Company", company, "default_currency")
    today = getdate()
    lines = frappe.get_all(
        "Supplier Quotation Item",
        filters={"parenttype": "Supplier Quotation", "parent": ["in", list(by_name)], "material_request": request.name},
        fields=["parent", "material_request_item", "item_code", "qty", "uom", "rate", "net_amount"],
        order_by="parent asc, idx asc", limit=0,
    )
    for line in lines:
        quote = by_name[line.parent]
        item = items.get(line.material_request_item)
        line.supplier = quote.supplier
        line.currency = quote.currency
        line.comparable = bool(
            item and line.item_code == item.item_code and line.qty == item.qty and line.uom == item.uom
            and quote.currency == company_currency and (not quote.valid_till or getdate(quote.valid_till) >= today)
        )
    return {"request": request.name, "rows": lines}
