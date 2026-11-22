"""AINTRIX OS - Entity Taxonomy, Structural Hierarchy, Statutory Profiles and Legal Entity Isolation."""

import csv
import io
import re

import frappe
from frappe import _

INITIAL_VENTURE_ENTITIES = [
    {
        "sequence": 1,
        "name": "Aintrix Global Private Limited",
        "entity_type": "Private Limited",
        "legal_status": "Incorporated",
        "is_legal_entity": True,
        "clause_id": "SRS-CLAUSE-0006",
        "context": "Initial entity 1 from SRS §2.1: Primary holding / global entity",
    },
    {
        "sequence": 2,
        "name": "Ryze Works Private Limited",
        "entity_type": "Private Limited",
        "legal_status": "Incorporated",
        "is_legal_entity": True,
        "clause_id": "SRS-CLAUSE-0007",
        "context": "Initial entity 2 from SRS §2.1: Operating venture entity",
    },
    {
        "sequence": 3,
        "name": "Shadows Sphere — exact incorporated legal name to be confirmed",
        "entity_type": "Venture Workspace",
        "legal_status": "To Be Confirmed",
        "is_legal_entity": False,
        "clause_id": "SRS-CLAUSE-0008",
        "context": "Initial entity 3 from SRS §2.1: Venture workspace pending incorporation confirmation",
    },
    {
        "sequence": 4,
        "name": "CREO — legal entity to be confirmed",
        "entity_type": "Venture Workspace",
        "legal_status": "To Be Confirmed",
        "is_legal_entity": False,
        "clause_id": "SRS-CLAUSE-0009",
        "context": "Initial entity 4 from SRS §2.1: Venture workspace pending incorporation confirmation",
    },
    {
        "sequence": 5,
        "name": "Aintrix Academy — legal entity to be confirmed",
        "entity_type": "Venture Workspace",
        "legal_status": "To Be Confirmed",
        "is_legal_entity": False,
        "clause_id": "SRS-CLAUSE-0010",
        "context": "Initial entity 5 from SRS §2.1: Educational venture pending incorporation confirmation",
    },
    {
        "sequence": 6,
        "name": "Reverse Engineering venture — legal entity to be confirmed",
        "entity_type": "Venture Workspace",
        "legal_status": "To Be Confirmed",
        "is_legal_entity": False,
        "clause_id": "SRS-CLAUSE-0011",
        "context": "Initial entity 6 from SRS §2.1: R&D venture pending incorporation confirmation",
    },
    {
        "sequence": 7,
        "name": "Deskbot venture — legal entity to be confirmed",
        "entity_type": "Venture Workspace",
        "legal_status": "To Be Confirmed",
        "is_legal_entity": False,
        "clause_id": "SRS-CLAUSE-0012",
        "context": "Initial entity 7 from SRS §2.1: Automation venture pending incorporation confirmation",
    },
]

STRUCTURAL_TAXONOMY_TIERS = {
    "Incorporated Legal Entity": {
        "doctype": "Company",
        "profile_doctype": "Aintrix Entity Profile",
        "is_legal_entity": True,
        "clause_id": "SRS-CLAUSE-0013",
        "description": "Separately incorporated legal entity with statutory identifiers and filing requirements.",
    },
    "Brand": {
        "doctype": "Aintrix Brand Assignment",
        "native_doctype": "Brand",
        "is_legal_entity": False,
        "clause_id": "SRS-CLAUSE-0014",
        "description": "Commercial trading name or mark owned by an incorporated Company.",
    },
    "Product": {
        "doctype": "Aintrix Product Assignment",
        "native_doctype": "Item",
        "is_legal_entity": False,
        "clause_id": "SRS-CLAUSE-0015",
        "description": "Commercial offering or asset delivered under a Brand and Company.",
    },
    "Department": {
        "doctype": "Department",
        "is_legal_entity": False,
        "clause_id": "SRS-CLAUSE-0016",
        "description": "Functional team or operational cost center within an incorporated Company.",
    },
    "Project": {
        "doctype": "Project",
        "is_legal_entity": False,
        "clause_id": "SRS-CLAUSE-0017",
        "description": "Time-bounded operational initiative within an incorporated Company.",
    },
    "Business Unit": {
        "doctype": "Aintrix Business Unit",
        "is_legal_entity": False,
        "clause_id": "SRS-CLAUSE-0018",
        "description": "Sub-divisional operational business hierarchy within an incorporated Company.",
    },
}


@frappe.whitelist()
def get_initial_venture_entities():
    """Returns the 7 initial entities/workspaces specified in SRS §2.1 (SRS-CLAUSE-0006 through 0012)."""
    return list(INITIAL_VENTURE_ENTITIES)


@frappe.whitelist()
def get_structural_taxonomies():
    """Returns the 6 structural taxonomy tiers defined in SRS §2.1 (SRS-CLAUSE-0013 through 0018)."""
    return dict(STRUCTURAL_TAXONOMY_TIERS)


def assert_not_separate_company(candidate_name, candidate_type):
    """Enforces SRS-CLAUSE-0019: A product or brand must not automatically be treated as a separate company.

    Raises ValidationError if any operational asset or organizational unit is attempted
    to be treated as an incorporated legal entity Company.
    """
    non_company_types = {"Brand", "Product", "Department", "Project", "Business Unit"}
    if candidate_type in non_company_types:
        if frappe.db.exists("Company", candidate_name):
            frappe.throw(
                _(
                    "A {0} ('{1}') must not automatically be treated as a separate company. "
                    "Operational assets and internal units cannot assume legal entity standing."
                ).format(candidate_type, candidate_name)
            )


def sanitize_csv_cell(value):
    """Prevents CSV formula injection for Excel exports (SRS-CLAUSE-0005-A06)."""
    if value is None:
        return ""
    str_val = str(value)
    if str_val and str_val[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + str_val
    return str_val


@frappe.whitelist()
def get_entity_taxonomy(company=None):
    """Returns structured entity hierarchy for the specified company or all authorized companies.

    Validates company isolation and distinguishes legal entities from operational assets.
    """
    user = frappe.session.user
    if user == "Guest":
        frappe.throw(_("Authentication required to access entity taxonomy."), frappe.PermissionError)

    roles = frappe.get_roles(user)
    is_admin = user == "Administrator" or "System Manager" in roles

    if company:
        if not is_admin and not frappe.has_permission("Company", "read", doc=company):
            frappe.throw(_("Access denied to Company {0}.").format(company), frappe.PermissionError)
        companies = [company]
    else:
        if not is_admin:
            user_companies = frappe.get_list("Company", fields=["name"], pluck="name")
            if not user_companies:
                frappe.throw(_("No authorized companies found for user."), frappe.PermissionError)
            companies = user_companies
        else:
            companies = frappe.get_all("Company", pluck="name", order_by="name asc")

    result = []
    for comp in companies:
        comp_doc = frappe.get_doc("Company", comp)
        profile_name = frappe.db.get_value("Aintrix Entity Profile", {"company": comp}, "name")
        profile = None
        if profile_name:
            p_doc = frappe.get_doc("Aintrix Entity Profile", profile_name)
            profile = p_doc.get_masked_profile(user)

        # 1. Legal Entity Root
        comp_node = {
            "node_type": "Company",
            "name": comp_doc.name,
            "abbr": comp_doc.abbr,
            "is_legal_entity": True,
            "parent_company": comp_doc.parent_company,
            "is_group": bool(comp_doc.is_group),
            "country": comp_doc.country,
            "default_currency": comp_doc.default_currency,
            "statutory_profile": profile,
            "business_units": [],
            "departments": [],
            "projects": [],
            "brands": [],
            "products": [],
        }

        # 2. Business Units (Aintrix Business Unit)
        if frappe.db.table_exists("Aintrix Business Unit"):
            bus = frappe.get_all(
                "Aintrix Business Unit",
                filters={"company": comp},
                fields=["name", "unit_code", "unit_name", "parent_business_unit", "is_group", "status"],
            )
            for bu in bus:
                bu["node_type"] = "Business Unit"
                bu["is_legal_entity"] = False
                comp_node["business_units"].append(bu)

        # 3. Departments (native Department)
        if frappe.db.table_exists("Department"):
            deps = frappe.get_all(
                "Department",
                filters={"company": comp},
                fields=["name", "department_name", "parent_department", "is_group"],
            )
            for d in deps:
                d["node_type"] = "Department"
                d["is_legal_entity"] = False
                comp_node["departments"].append(d)

        # 4. Projects (native Project)
        if frappe.db.table_exists("Project"):
            projs = frappe.get_all(
                "Project",
                filters={"company": comp},
                fields=["name", "project_name", "status"],
            )
            for p in projs:
                p["node_type"] = "Project"
                p["is_legal_entity"] = False
                comp_node["projects"].append(p)

        # 5. Brands (Aintrix Brand Assignment)
        if frappe.db.table_exists("Aintrix Brand Assignment"):
            brands = frappe.get_all(
                "Aintrix Brand Assignment",
                filters={"company": comp},
                fields=["name", "brand_name", "business_unit", "status", "is_registered_trademark"],
            )
            for b in brands:
                b["node_type"] = "Brand"
                b["is_legal_entity"] = False
                comp_node["brands"].append(b)

        # 6. Products (Aintrix Product Assignment)
        if frappe.db.table_exists("Aintrix Product Assignment"):
            prods = frappe.get_all(
                "Aintrix Product Assignment",
                filters={"company": comp},
                fields=["name", "product_code", "product_name", "brand", "business_unit", "status", "product_category"],
            )
            for pr in prods:
                pr["node_type"] = "Product"
                pr["is_legal_entity"] = False
                comp_node["products"].append(pr)

        result.append(comp_node)

    return result


@frappe.whitelist()
def export_entity_taxonomy(company=None, file_format="CSV"):
    """Exports entity taxonomy from controlled central database for Excel/CSV analysis (SRS-CLAUSE-0005-A06).

    Includes formula-injection sanitization and explicit legal entity status indicators.
    """
    taxonomy = get_entity_taxonomy(company)

    headers = [
        "Owning Company",
        "Node Type",
        "Is Legal Entity",
        "Identifier",
        "Display Name",
        "Parent Scope",
        "Status",
        "Statutory / Category Details",
    ]

    rows = []
    for comp in taxonomy:
        c_name = comp["name"]
        stat = comp.get("statutory_profile") or {}
        stat_detail = f"Type: {stat.get('entity_type', 'N/A')}; CIN: {stat.get('cin', 'N/A')}; Status: {stat.get('entity_status', 'N/A')}"
        rows.append([
            c_name,
            "Company",
            "YES",
            comp["abbr"] or c_name,
            c_name,
            comp["parent_company"] or "Root",
            "Active",
            stat_detail,
        ])

        for bu in comp["business_units"]:
            rows.append([
                c_name,
                "Business Unit",
                "NO",
                bu["unit_code"],
                bu["unit_name"],
                bu.get("parent_business_unit") or c_name,
                bu.get("status", "Active"),
                "Operational Business Unit",
            ])

        for d in comp["departments"]:
            rows.append([
                c_name,
                "Department",
                "NO",
                d["name"],
                d["department_name"],
                d.get("parent_department") or c_name,
                "Active",
                "Internal Department",
            ])

        for p in comp["projects"]:
            rows.append([
                c_name,
                "Project",
                "NO",
                p["name"],
                p["project_name"],
                c_name,
                p.get("status", "Open"),
                "Operational Project",
            ])

        for b in comp["brands"]:
            rows.append([
                c_name,
                "Brand",
                "NO",
                b["name"],
                b["brand_name"],
                b.get("business_unit") or c_name,
                b.get("status", "Active"),
                f"Trademark: {bool(b.get('is_registered_trademark'))}",
            ])

        for pr in comp["products"]:
            rows.append([
                c_name,
                "Product",
                "NO",
                pr["product_code"],
                pr["product_name"],
                pr.get("brand") or pr.get("business_unit") or c_name,
                pr.get("status", "Active"),
                f"Category: {pr.get('product_category', 'General')}",
            ])

    # Build CSV output
    output = io.StringIO()
    writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(headers)
    for row in rows:
        sanitized_row = [sanitize_csv_cell(cell) for cell in row]
        writer.writerow(sanitized_row)

    csv_data = output.getvalue()
    output.close()

    return {
        "headers": headers,
        "row_count": len(rows),
        "csv_content": csv_data,
        "format": "CSV",
    }
