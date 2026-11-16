"""Phase 1 site security policy."""

import frappe


def disable_builtin_mcp():
    """Clear Frappe's MCP opt-in after installation or migration."""
    if not frappe.get_meta("System Settings").has_field("enable_mcp"):
        return
    if frappe.db.get_single_value("System Settings", "enable_mcp"):
        # A restored site can still be mid-onboarding. Update only the policy
        # field so unrelated mandatory setup fields do not block migration.
        frappe.db.set_single_value("System Settings", "enable_mcp", 0)
