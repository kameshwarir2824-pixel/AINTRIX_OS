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
        ("Financial Import Evidence", "Aintrix Financial Import"),
        ("Vendor Reviews", "Aintrix Vendor Review"),
        ("Compliance Obligations", "Aintrix Compliance Obligation"),
        ("Meeting Records", "Aintrix Meeting Record"),
        ("Capacity Allocations", "Aintrix Capacity Allocation"),
        ("Working Calendars", "Aintrix Working Calendar"),
        ("Continuity Records", "Aintrix Continuity Record"),
        ("Mock Signature Requests", "Aintrix Mock Signature"),
        ("Funding Intake", "Aintrix Funding Request"),
    ):
        if not frappe.db.exists("DocType", doctype) or not frappe.has_permission(doctype, "read"):
            continue
        recent = frappe.get_list(doctype, fields=["name", "modified"], order_by="modified desc", limit=1)
        modules.append({"label": label, "doctype": doctype, "total": frappe.db.count(doctype), "recent": recent})
    if frappe.db.exists("Page", "aintrix-crm") and frappe.has_permission("Opportunity", "read"):
        modules.append({"label": "CRM Pipeline", "route": "/desk/aintrix-crm"})
    if frappe.db.exists("Page", "aintrix-command"):
        modules.append({"label": "Command Centre", "route": "/desk/aintrix-command"})
    if frappe.db.exists("Page", "aintrix-accounting"):
        modules.append({"label": "Accounting Inspection", "route": "/desk/aintrix-accounting"})
    if frappe.db.exists("Page", "aintrix-budget-inspection"):
        modules.append({"label": "Budget Inspection", "route": "/desk/aintrix-budget-inspection"})
    if frappe.db.exists("Page", "aintrix-kpi-portfolio"):
        modules.append({"label": "KPI Portfolio", "route": "/desk/aintrix-kpi-portfolio"})
    if frappe.db.exists("Page", "aintrix-operations"):
        modules.append({"label": "Operations", "route": "/desk/aintrix-operations"})
    if frappe.db.exists("Page", "aintrix-access-review"):
        modules.append({"label": "Access Review", "route": "/desk/aintrix-access-review"})
    if frappe.db.exists("Page", "aintrix-search"):
        modules.append({"label": "Unified Search", "route": "/desk/aintrix-search"})
    if frappe.db.exists("Page", "aintrix-procurement"):
        modules.append({"label": "Procurement Comparison", "route": "/desk/aintrix-procurement"})
    if frappe.db.exists("Page", "aintrix-organization"):
        modules.append({"label": "Organization", "route": "/desk/aintrix-organization"})
    return modules
