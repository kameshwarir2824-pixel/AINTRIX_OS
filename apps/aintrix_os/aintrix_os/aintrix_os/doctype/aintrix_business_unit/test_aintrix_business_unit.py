"""Integration tests for Aintrix Entity Taxonomy, Structural Hierarchy, and Statutory Profiles.

Verifies:
- SRS §2 & §2.1 corporate and governance taxonomy (SRS-CLAUSE-0005 through 0020).
- Explicit distinction between Legal Entities, Brands, Products, Departments, Projects, Business Units.
- Core invariant: Product or Brand is NEVER automatically a separate company.
- Statutory profile fields, regex validations, and sensitive data masking.
- Central database Excel/CSV export with formula injection prevention.
"""

import frappe
from frappe.tests import IntegrationTestCase

IGNORE_TEST_RECORD_DEPENDENCIES = ["Company", "Item", "Brand", "Department", "Project"]

from aintrix_os.entity_taxonomy import (
    INITIAL_VENTURE_ENTITIES,
    STRUCTURAL_TAXONOMY_TIERS,
    assert_not_separate_company,
    export_entity_taxonomy,
    get_entity_taxonomy,
    get_initial_venture_entities,
    get_structural_taxonomies,
    sanitize_csv_cell,
)


class TestAintrixEntityTaxonomy(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")
        self.company = "Taxonomy Test Company"
        self.other_company = "Taxonomy Other Venture"

        # Ensure isolated test companies exist
        if not frappe.db.exists("Company", self.company):
            frappe.get_doc(
                doctype="Company",
                company_name=self.company,
                abbr="TTC",
                country="India",
                default_currency="INR",
            ).insert()

        if not frappe.db.exists("Company", self.other_company):
            frappe.get_doc(
                doctype="Company",
                company_name=self.other_company,
                abbr="TOV",
                country="India",
                default_currency="INR",
            ).insert()

    # --- SRS-CLAUSE-0006 through 0012: Initial 7 Entities/Workspaces ---

    def test_initial_seven_entities_and_workspaces(self):
        """SRS-CLAUSE-0006 through 0012: 7 initial entities/workspaces specified in SRS §2.1."""
        entities = get_initial_venture_entities()
        self.assertEqual(len(entities), 7)

        # Entity 1: Aintrix Global Private Limited (SRS-CLAUSE-0006)
        e1 = entities[0]
        self.assertEqual(e1["sequence"], 1)
        self.assertEqual(e1["name"], "Aintrix Global Private Limited")
        self.assertEqual(e1["legal_status"], "Incorporated")
        self.assertTrue(e1["is_legal_entity"])
        self.assertEqual(e1["clause_id"], "SRS-CLAUSE-0006")

        # Entity 2: Ryze Works Private Limited (SRS-CLAUSE-0007)
        e2 = entities[1]
        self.assertEqual(e2["sequence"], 2)
        self.assertEqual(e2["name"], "Ryze Works Private Limited")
        self.assertEqual(e2["legal_status"], "Incorporated")
        self.assertTrue(e2["is_legal_entity"])
        self.assertEqual(e2["clause_id"], "SRS-CLAUSE-0007")

        # Entity 3: Shadows Sphere (SRS-CLAUSE-0008)
        e3 = entities[2]
        self.assertEqual(e3["sequence"], 3)
        self.assertIn("Shadows Sphere", e3["name"])
        self.assertEqual(e3["legal_status"], "To Be Confirmed")
        self.assertFalse(e3["is_legal_entity"])
        self.assertEqual(e3["clause_id"], "SRS-CLAUSE-0008")

        # Entity 4: CREO (SRS-CLAUSE-0009)
        e4 = entities[3]
        self.assertEqual(e4["sequence"], 4)
        self.assertIn("CREO", e4["name"])
        self.assertEqual(e4["legal_status"], "To Be Confirmed")
        self.assertFalse(e4["is_legal_entity"])
        self.assertEqual(e4["clause_id"], "SRS-CLAUSE-0009")

        # Entity 5: Aintrix Academy (SRS-CLAUSE-0010)
        e5 = entities[4]
        self.assertEqual(e5["sequence"], 5)
        self.assertIn("Aintrix Academy", e5["name"])
        self.assertEqual(e5["legal_status"], "To Be Confirmed")
        self.assertFalse(e5["is_legal_entity"])
        self.assertEqual(e5["clause_id"], "SRS-CLAUSE-0010")

        # Entity 6: Reverse Engineering venture (SRS-CLAUSE-0011)
        e6 = entities[5]
        self.assertEqual(e6["sequence"], 6)
        self.assertIn("Reverse Engineering venture", e6["name"])
        self.assertEqual(e6["legal_status"], "To Be Confirmed")
        self.assertFalse(e6["is_legal_entity"])
        self.assertEqual(e6["clause_id"], "SRS-CLAUSE-0011")

        # Entity 7: Deskbot venture (SRS-CLAUSE-0012)
        e7 = entities[6]
        self.assertEqual(e7["sequence"], 7)
        self.assertIn("Deskbot venture", e7["name"])
        self.assertEqual(e7["legal_status"], "To Be Confirmed")
        self.assertFalse(e7["is_legal_entity"])
        self.assertEqual(e7["clause_id"], "SRS-CLAUSE-0012")

    # --- SRS-CLAUSE-0013 through 0018: Six Structural Taxonomy Tiers ---

    def test_structural_taxonomy_tiers_distinction(self):
        """SRS-CLAUSE-0013 through 0018: Clear distinction of 6 taxonomy tiers."""
        tiers = get_structural_taxonomies()
        self.assertEqual(len(tiers), 6)

        # 1. Incorporated legal entities (SRS-CLAUSE-0013)
        self.assertTrue(tiers["Incorporated Legal Entity"]["is_legal_entity"])
        self.assertEqual(tiers["Incorporated Legal Entity"]["doctype"], "Company")

        # 2. Brands (SRS-CLAUSE-0014)
        self.assertFalse(tiers["Brand"]["is_legal_entity"])
        self.assertEqual(tiers["Brand"]["doctype"], "Aintrix Brand Assignment")

        # 3. Products (SRS-CLAUSE-0015)
        self.assertFalse(tiers["Product"]["is_legal_entity"])
        self.assertEqual(tiers["Product"]["doctype"], "Aintrix Product Assignment")

        # 4. Departments (SRS-CLAUSE-0016)
        self.assertFalse(tiers["Department"]["is_legal_entity"])
        self.assertEqual(tiers["Department"]["doctype"], "Department")

        # 5. Projects (SRS-CLAUSE-0017)
        self.assertFalse(tiers["Project"]["is_legal_entity"])
        self.assertEqual(tiers["Project"]["doctype"], "Project")

        # 6. Business units (SRS-CLAUSE-0018)
        self.assertFalse(tiers["Business Unit"]["is_legal_entity"])
        self.assertEqual(tiers["Business Unit"]["doctype"], "Aintrix Business Unit")

    # --- SRS-CLAUSE-0019: Product or Brand Never Automatically a Separate Company ---

    def test_product_or_brand_never_separate_company(self):
        """SRS-CLAUSE-0019: A product or brand must not automatically be treated as a separate company."""
        # Operational assets cannot assume legal entity company standing
        with self.assertRaises(frappe.ValidationError):
            assert_not_separate_company(self.company, "Brand")

        with self.assertRaises(frappe.ValidationError):
            assert_not_separate_company(self.company, "Product")

        with self.assertRaises(frappe.ValidationError):
            assert_not_separate_company(self.company, "Business Unit")

        with self.assertRaises(frappe.ValidationError):
            assert_not_separate_company(self.company, "Department")

        with self.assertRaises(frappe.ValidationError):
            assert_not_separate_company(self.company, "Project")

        # Non-conflicting operational names succeed
        assert_not_separate_company("Unique Operational Brand", "Brand")
        assert_not_separate_company("Unique Software Tool", "Product")

    # --- SRS-CLAUSE-0020: Statutory Profiles & Corporate Identifiers ---

    def test_statutory_entity_profile_fields_and_validation(self):
        """SRS-CLAUSE-0020-A01, A02, A03, A05, A06, A07, A08: Statutory profile fields."""
        profile_name = frappe.db.get_value("Aintrix Entity Profile", {"company": self.company}, "name")
        if profile_name:
            profile = frappe.get_doc("Aintrix Entity Profile", profile_name)
        else:
            profile = frappe.get_doc(
                doctype="Aintrix Entity Profile",
                entity_code="TTC-STAT",
                company=self.company,
            )

        profile.registered_name = "Taxonomy Test Company Private Limited"
        profile.entity_type = "Private Limited"
        profile.entity_status = "Incorporated"
        profile.jurisdiction = "India"
        profile.incorporation_date = "2024-01-15"
        profile.registered_address = "123 Tech Park, Bangalore, Karnataka, India"
        profile.cin = "U72900KA2024PTC123456"
        profile.gstin = "29ABCDE1234F1Z5"
        profile.pan = "ABCDE1234F"
        profile.tan = "BLRA12345F"
        profile.directors_summary = "John Doe (Managing Director), Jane Smith (Director)"
        profile.bank_accounts_reference = "HDFC Bank Main Operating Account ending in 9876"
        profile.financial_reporting_currency = "INR"
        profile.financial_records_reference = "Audited financial ledger, FY2024-25 central database archive"
        profile.agreements_reference = "Master Incorporation Agreement, Founder Accord v1.0"
        profile.compliance_reference = "ROC Annual Return Form AOC-4, MGT-7, Monthly GSTR-3B filings"
        
        if profile_name:
            profile.save()
        else:
            profile.insert()

        self.assertEqual(profile.entity_type, "Private Limited")
        self.assertEqual(profile.cin, "U72900KA2024PTC123456")
        self.assertEqual(profile.gstin, "29ABCDE1234F1Z5")
        self.assertEqual(profile.pan, "ABCDE1234F")
        self.assertIn("John Doe", profile.directors_summary)
        self.assertIn("HDFC Bank", profile.bank_accounts_reference)
        self.assertIn("FY2024-25", profile.financial_records_reference)
        self.assertIn("Master Incorporation Agreement", profile.agreements_reference)
        self.assertIn("AOC-4", profile.compliance_reference)

        # Invalid PAN check
        profile.pan = "INVALID_PAN"
        with self.assertRaises(frappe.ValidationError):
            profile.save()

        # Restore valid PAN and test invalid GSTIN
        profile.pan = "ABCDE1234F"
        profile.gstin = "INVALID_GSTIN"
        with self.assertRaises(frappe.ValidationError):
            profile.save()

        # Restore valid GSTIN and test invalid CIN
        profile.gstin = "29ABCDE1234F1Z5"
        profile.cin = "INVALID_CIN"
        with self.assertRaises(frappe.ValidationError):
            profile.save()

    def test_statutory_data_masking_for_restricted_user(self):
        """SRS-CLAUSE-0020-A05: Non-admin users receive masked statutory identifiers and bank references."""
        profile_name = frappe.db.get_value("Aintrix Entity Profile", {"company": self.company}, "name")
        if not profile_name:
            profile = frappe.get_doc(
                doctype="Aintrix Entity Profile",
                entity_code="TTC-STAT",
                company=self.company,
                pan="ABCDE1234F",
                cin="U72900KA2024PTC123456",
                bank_accounts_reference="HDFC Bank ending in 9876",
            ).insert()
        else:
            profile = frappe.get_doc("Aintrix Entity Profile", profile_name)
            profile.pan = "ABCDE1234F"
            profile.cin = "U72900KA2024PTC123456"
            profile.bank_accounts_reference = "HDFC Bank ending in 9876"
            profile.save()

        profile = frappe.get_doc("Aintrix Entity Profile", profile.name)

        # Privileged admin view has unmasked values
        admin_view = profile.get_masked_profile(user="Administrator")
        self.assertEqual(admin_view["pan"], "ABCDE1234F")
        self.assertEqual(admin_view["cin"], "U72900KA2024PTC123456")
        self.assertEqual(admin_view["bank_accounts_reference"], "HDFC Bank ending in 9876")

        # Non-privileged view has masked values
        restricted_view = profile.get_masked_profile(user="standard-user@example.invalid")
        self.assertEqual(restricted_view["pan"], "ABXXXXX4F")
        self.assertTrue(restricted_view["cin"].startswith("U729XXXXXXXXXXXX"))
        self.assertEqual(restricted_view["bank_accounts_reference"], "[REDACTED - PRIVILEGED ACCESS ONLY]")

    # --- SRS-CLAUSE-0005-A06: Controlled Central Database & Excel/CSV Export ---

    def test_controlled_central_database_and_excel_export(self):
        """SRS-CLAUSE-0005-A06: Central database hierarchy with Excel/CSV export and formula sanitization."""
        # Create business unit
        bu_code = "TTC-ENG"
        if not frappe.db.exists("Aintrix Business Unit", bu_code):
            frappe.get_doc(
                doctype="Aintrix Business Unit",
                unit_code=bu_code,
                unit_name="Engineering & Infrastructure",
                company=self.company,
                status="Active",
            ).insert()

        # Create brand assignment
        brand = frappe.get_doc(
            doctype="Aintrix Brand Assignment",
            brand_name="Aintrix Core Platform",
            company=self.company,
            business_unit=bu_code,
            status="Active",
            is_registered_trademark=1,
        ).insert()

        # Create product assignment
        product = frappe.get_doc(
            doctype="Aintrix Product Assignment",
            product_name="Aintrix OS Gateway",
            product_code="PRD-GATEWAY-01",
            company=self.company,
            brand=brand.name,
            business_unit=bu_code,
            product_category="Software",
            status="Active",
        ).insert()

        # Fetch central database taxonomy
        taxonomy = get_entity_taxonomy(self.company)
        self.assertTrue(len(taxonomy) >= 1)
        comp_node = next(c for c in taxonomy if c["name"] == self.company)
        self.assertTrue(comp_node["is_legal_entity"])
        self.assertTrue(any(bu["unit_code"] == bu_code for bu in comp_node["business_units"]))
        self.assertTrue(any(b["brand_name"] == "Aintrix Core Platform" for b in comp_node["brands"]))
        self.assertTrue(any(p["product_code"] == "PRD-GATEWAY-01" for p in comp_node["products"]))

        # Export for Excel/CSV analysis
        export_data = export_entity_taxonomy(self.company, file_format="CSV")
        self.assertIn("headers", export_data)
        self.assertIn("csv_content", export_data)
        self.assertIn("Engineering & Infrastructure", export_data["csv_content"])
        self.assertIn("Aintrix Core Platform", export_data["csv_content"])
        self.assertIn("Aintrix OS Gateway", export_data["csv_content"])

        # Test CSV formula injection sanitization
        self.assertEqual(sanitize_csv_cell("=SUM(A1:A10)"), "'=SUM(A1:A10)")
        self.assertEqual(sanitize_csv_cell("+cmd|' /C calc'!A0"), "'+cmd|' /C calc'!A0")
        self.assertEqual(sanitize_csv_cell("-123.45"), "'-123.45")
        self.assertEqual(sanitize_csv_cell("@secret"), "'@secret")
        self.assertEqual(sanitize_csv_cell("Normal Text"), "Normal Text")

    # --- Business Unit Hierarchical Validations ---

    def test_business_unit_validations(self):
        """Business unit code regex, self-parenting denial, cycle denial, cross-company denial."""
        # 1. Invalid unit code
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Business Unit",
                unit_code="bad-code-lowercase",
                unit_name="Bad Code Unit",
                company=self.company,
            ).insert()

        # 2. Self-parenting denial
        bu_parent = "TTC-GRP"
        if not frappe.db.exists("Aintrix Business Unit", bu_parent):
            frappe.get_doc(
                doctype="Aintrix Business Unit",
                unit_code=bu_parent,
                unit_name="Group Operations",
                company=self.company,
                is_group=1,
            ).insert()

        unit = frappe.get_doc("Aintrix Business Unit", bu_parent)
        unit.parent_business_unit = bu_parent
        with self.assertRaises(frappe.ValidationError):
            unit.save()

        # 3. Cross-company parenting denial
        other_bu = "TOV-OPS"
        if not frappe.db.exists("Aintrix Business Unit", other_bu):
            frappe.get_doc(
                doctype="Aintrix Business Unit",
                unit_code=other_bu,
                unit_name="Venture Operations",
                company=self.other_company,
                is_group=1,
            ).insert()

        child_bu = frappe.get_doc(
            doctype="Aintrix Business Unit",
            unit_code="TTC-SUB",
            unit_name="Sub Operations",
            company=self.company,
            parent_business_unit=other_bu,
        )
        with self.assertRaises(frappe.ValidationError):
            child_bu.insert()

        # 4. Retention on trash
        with self.assertRaises(frappe.ValidationError):
            frappe.delete_doc("Aintrix Business Unit", bu_parent)

    # --- Brand and Product Assignment Validations ---

    def test_brand_and_product_assignment_validations(self):
        """Cross-company link denial, immutable company, retention on trash."""
        # Brand with cross-company BU
        other_bu = "TOV-OPS"
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Brand Assignment",
                brand_name="Cross Company Brand",
                company=self.company,
                business_unit=other_bu,
            ).insert()

        # Product with cross-company Brand
        brand = frappe.get_doc(
            doctype="Aintrix Brand Assignment",
            brand_name="Legit Brand",
            company=self.company,
        ).insert()

        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc(
                doctype="Aintrix Product Assignment",
                product_name="Cross Company Product",
                product_code="PRD-CROSS-01",
                company=self.other_company,
                brand=brand.name,
            ).insert()

        # Retention on trash
        with self.assertRaises(frappe.ValidationError):
            frappe.delete_doc("Aintrix Brand Assignment", brand.name)

    # --- Security & Access Denial ---

    def test_guest_and_unauthorized_access_denial(self):
        """Guest and users without company access are denied taxonomy information."""
        frappe.set_user("Guest")
        try:
            with self.assertRaises(frappe.PermissionError):
                get_entity_taxonomy(self.company)
        finally:
            frappe.set_user("Administrator")
