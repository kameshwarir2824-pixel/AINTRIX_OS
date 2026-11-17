app_name = "aintrix_os"
app_title = "AINTRIX OS"
app_publisher = "AINTRIX"
app_description = "AINTRIX OS Frappe application foundation"
app_license = "All rights reserved"
required_apps = ["erpnext"]

after_install = "aintrix_os.site_security.disable_builtin_mcp"
after_migrate = "aintrix_os.site_security.disable_builtin_mcp"

doctype_js = {"Company": "public/js/company_registry.js"}
before_request = [
    "aintrix_os.lab_pdf.set_lab_pdf_origin",
    "aintrix_os.registry_files.guard_v2_agreement_upload",
]
app_include_css = ["/assets/aintrix_os/css/registry.css"]

override_whitelisted_methods = {
    "frappe.desk.reportview.export_query": "aintrix_os.registry_export.export_query",
    "upload_file": "aintrix_os.registry_files.upload_private_agreement_file",
    "frappe.handler.upload_file": "aintrix_os.registry_files.upload_private_agreement_file",
}

extend_doctype_class = {"File": ["aintrix_os.registry_files.AgreementFilePrivacy"]}

scheduler_events = {
    "daily_long": [
        "aintrix_os.aintrix_os.doctype.aintrix_proposal_expiry.aintrix_proposal_expiry.record_expired_proposals",
        "aintrix_os.aintrix_os.doctype.aintrix_renewal_reminder.aintrix_renewal_reminder.record_due_renewals",
    ],
}

doc_events = {
    "File": {"before_validate": "aintrix_os.registry_files.require_private_registry_file"},
}
