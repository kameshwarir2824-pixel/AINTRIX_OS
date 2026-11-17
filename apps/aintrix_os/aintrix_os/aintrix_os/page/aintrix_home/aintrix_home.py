import frappe


@frappe.whitelist(methods=["GET"])
def get_modules():
    if frappe.local.site != "aintrix-phase2-workflow.localhost" or frappe.session.user != "Administrator":
        frappe.throw("AINTRIX Home is restricted to the disposable lab.", frappe.PermissionError)

    modules = []
    for label, doctype in (
        ("Legal Entity Registry", "Aintrix Entity Profile"),
        ("Access Proposals", "Aintrix Access Proposal"),
        ("Agreement Register", "Aintrix Agreement"),
        ("Strategic Goals", "Aintrix Strategic Goal"),
        ("Operations Issues", "Aintrix Operations Issue"),
        ("Budget Scenarios", "Aintrix Budget Scenario"),
    ):
        if not frappe.db.exists("DocType", doctype) or not frappe.has_permission(doctype, "read"):
            continue
        recent = frappe.get_list(doctype, fields=["name", "modified"], order_by="modified desc", limit=1)
        modules.append({"label": label, "doctype": doctype, "total": frappe.db.count(doctype), "recent": recent})
    return modules
