"""Disposable login presentation; native Frappe authentication stays authoritative."""
import frappe
from aintrix_os.ui_assets import asset_url


def update_context(context):
    request = getattr(frappe.local, "request", None)
    if (frappe.local.site != "aintrix-phase2-workflow.localhost" or not request
            or request.path.rstrip("/") != "/login"):
        return
    context.body_class = (context.get("body_class", "") + " aintrix-login").strip()
    context.logo = "/assets/aintrix_os/images/aintrix.svg"
    context.app_name = "AINTRIX OS"
    context.title = "Sign in · AINTRIX OS"
    context.favicon = "/assets/aintrix_os/images/aintrix.svg"
    context.web_include_css = [*context.get("web_include_css", []), asset_url("css/login.css")]
    context.web_include_js = [*context.get("web_include_js", []), asset_url("js/login_branding.js")]
