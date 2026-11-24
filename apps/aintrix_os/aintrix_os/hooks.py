from aintrix_os.ui_assets import asset_url

app_name = "aintrix_os"
app_title = "AINTRIX OS"
app_publisher = "AINTRIX"
app_description = "AINTRIX OS Frappe application foundation"
app_license = "All rights reserved"
required_apps = ["erpnext"]

after_install = "aintrix_os.site_security.disable_builtin_mcp"
after_migrate = ["aintrix_os.site_security.disable_builtin_mcp", "aintrix_os.crm_audit.enable_source_history"]

doctype_js = {"Company": "public/js/company_registry.js", "Opportunity": "public/js/opportunity_follow_up.js",
              "Aintrix Operations Issue": "public/js/operations_mitigation.js"}
before_request = [
    "aintrix_os.lab_pdf.set_lab_pdf_origin",
    "aintrix_os.registry_files.guard_v2_agreement_upload",
]
app_include_css = [
    asset_url("css/aurora.css"),
    asset_url("css/registry.css")
]
app_include_js = [asset_url("js/aurora_shell.js")]
app_home = "/desk/aintrix-home"
app_logo_url = "/assets/aintrix_os/images/aintrix.svg"
add_to_apps_screen = [{
    "name": app_name, "title": app_title, "logo": app_logo_url,
    "route": app_home, "sequence_id": 0.5,
    "has_permission": "aintrix_os.aurora.has_app_permission",
}]

override_whitelisted_methods = {
    "frappe.core.doctype.user_permission.user_permission.clear_user_permissions": "aintrix_os.lab_governance.clear_user_permissions",
    "frappe.core.doctype.user_permission.user_permission.add_user_permissions": "aintrix_os.lab_governance.add_user_permissions",
    "frappe.desk.reportview.export_query": "aintrix_os.registry_export.export_query",
    "upload_file": "aintrix_os.registry_files.upload_private_agreement_file",
    "frappe.handler.upload_file": "aintrix_os.registry_files.upload_private_agreement_file",
}

extend_doctype_class = {"File": ["aintrix_os.registry_files.AgreementFilePrivacy"]}

permission_query_conditions = {
    "Employee": "aintrix_os.lab_commercial.query_condition",
    "Lead": "aintrix_os.lab_commercial.query_condition",
    "Opportunity": "aintrix_os.lab_commercial.query_condition",
    "Supplier": "aintrix_os.lab_commercial.query_condition",
    "Supplier Quotation": "aintrix_os.lab_commercial.query_condition",
    "Material Request": "aintrix_os.lab_commercial.query_condition",
}

has_permission = {
    "Employee": "aintrix_os.lab_commercial.has_document_permission",
    "Lead": "aintrix_os.lab_commercial.has_document_permission",
    "Opportunity": "aintrix_os.lab_commercial.has_document_permission",
    "Supplier": "aintrix_os.lab_commercial.has_document_permission",
    "Supplier Quotation": "aintrix_os.lab_commercial.has_document_permission",
    "Material Request": "aintrix_os.lab_commercial.has_document_permission",
}

scheduler_events = {
    "daily_long": [
        "aintrix_os.aintrix_os.doctype.aintrix_compliance_reminder.aintrix_compliance_reminder.record_due_obligations",
        "aintrix_os.aintrix_os.doctype.aintrix_proposal_expiry.aintrix_proposal_expiry.record_expired_proposals",
        "aintrix_os.aintrix_os.doctype.aintrix_renewal_reminder.aintrix_renewal_reminder.record_due_renewals",
    ],
}

doc_events = {
    "User Permission": {method: "aintrix_os.lab_governance.deny_company_permission_change" for method in
                        ("before_insert", "before_validate", "on_trash")},
    "*": {method: "aintrix_os.lab_governance.deny_unapproved_posting" for method in
          ("before_insert", "before_validate", "before_submit", "on_submit", "on_change", "on_trash")},
    "Employee": {"validate": "aintrix_os.lab_commercial.validate_employee"},
    "File": {"before_validate": "aintrix_os.registry_files.require_private_registry_file"},
    "Lead": {"validate": "aintrix_os.lab_commercial.validate_crm"},
    "Opportunity": {"validate": "aintrix_os.lab_commercial.validate_crm"},
    "Material Request": {
        "validate": "aintrix_os.lab_commercial.validate_purchase_draft",
        "before_submit": "aintrix_os.lab_commercial.validate_purchase_draft",
    },
    "Supplier Quotation": {
        "validate": "aintrix_os.lab_commercial.validate_purchase_draft",
        "before_submit": "aintrix_os.lab_commercial.validate_purchase_draft",
    },
}

update_website_context = "aintrix_os.login_branding.update_context"
