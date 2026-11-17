"""Resolve native document PDF assets through the isolated lab frontend."""

import frappe


def set_lab_pdf_origin():
    origins = {
        "aintrix-phase2.localhost": "http://frontend:8080",
        "aintrix-phase2-workflow.localhost": "http://aintrix-phase2-workflow-routing:8080",
    }
    origin = origins.get(frappe.local.site)
    if not origin:
        return
    if frappe.request.path != "/api/method/frappe.utils.print_format.download_pdf":
        return

    # Copy the request configuration so cached site settings remain untouched.
    # Leave document authorization and renderer options to the native endpoint.
    frappe.local.conf = frappe._dict(frappe.local.conf)
    frappe.local.conf.host_name = origin
