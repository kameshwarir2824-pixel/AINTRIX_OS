"""Validate presentation options before the Phase 1 wkhtmltopdf boundary."""

import re
from collections.abc import Mapping

import frappe

LENGTH = re.compile(r"[0-9]{1,3}(?:\.[0-9]{1,3})?(?:mm|cm|in|pt|px)?", re.ASCII)
HOST = re.compile(r"[A-Za-z0-9][A-Za-z0-9.:-]{0,252}", re.ASCII)
PAGE_SIZES = {"A3", "A4", "A5", "B4", "B5", "Letter", "Legal", "Executive", "Tabloid", "Custom"}
LENGTHS = {"margin-top", "margin-right", "margin-bottom", "margin-left", "page-height", "page-width"}
PRESENTATION = LENGTHS | {"header-spacing", "orientation", "page-size"}


def _valid_length(value, *, unitless=False):
    if not isinstance(value, str) or not LENGTH.fullmatch(value):
        return False
    number = re.match(r"[0-9.]+", value).group()
    return float(number) <= 500 and (not unitless or number == value)


def _valid_option(key, value):
    if key in LENGTHS:
        return _valid_length(value)
    if key == "header-spacing":
        return _valid_length(value, unitless=True)
    if key == "orientation":
        return isinstance(value, str) and value.lower() in {"portrait", "landscape"}
    if key == "page-size":
        return isinstance(value, str) and value in PAGE_SIZES
    if key == "password":
        return isinstance(value, str) and 0 < len(value) <= 128
    if key == "proxy":
        return value == "http://0.0.0.0:0"
    if key == "bypass-proxy-for":
        return isinstance(value, list) and len(value) <= 32 and all(
            isinstance(host, str) and HOST.fullmatch(host) for host in value
        )
    if key == "load-error-handling":
        return value == "ignore"
    return False


def validate_pdf_options(options, *, presentation_only=False):
    """Reject unrecognized keys and invalid values with a request-safe error."""
    if not isinstance(options, Mapping):
        frappe.throw("Invalid PDF renderer options.")
    for key, value in options.items():
        if (presentation_only and key not in PRESENTATION) or not _valid_option(key, value):
            frappe.throw("Invalid PDF renderer option.")
    return dict(options)
