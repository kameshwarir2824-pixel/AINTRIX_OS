"""Verify Chromium denial against an exact candidate with no database or network."""

import os
import sys
from unittest.mock import patch

import frappe
from frappe.utils.pdf import get_chrome_pdf
from frappe.utils.print_utils import (
    download_chromium,
    find_or_download_chromium_executable,
)


def deny_side_effects(event, _args):
    if event in {"socket.connect", "subprocess.Popen", "os.exec", "os.posix_spawn"}:
        raise AssertionError(f"Unexpected side effect: {event}")


def assert_denied(operation):
    try:
        operation()
    except RuntimeError as error:
        assert str(error) == "Chromium PDF rendering is disabled in this Phase 1 image."
    else:
        raise AssertionError(f"Chromium operation succeeded: {operation}")


def main():
    frappe.local.conf = frappe._dict(developer_mode=False)
    frappe.local.form_dict = frappe._dict()
    sys.addaudithook(deny_side_effects)
    for path in (None, "", "/missing/chromium", "/bin/true", "/usr/lib/chromium/chromium-headless-shell"):
        settings = frappe._dict(
            chromium_path=path,
            use_persistent_chromium=True,
            chromium_download_url="https://example.invalid/unused",
        )
        with patch.object(frappe, "get_common_site_config", return_value=settings):
            assert_denied(find_or_download_chromium_executable)
            assert_denied(download_chromium)
            assert_denied(lambda: get_chrome_pdf(frappe._dict(), "<p>Synthetic</p>", {}, None, "chrome"))
    assert not os.path.exists("chromium")
    print("Chromium renderer, browser lookup and direct downloader denied without spawn, connection or cache")


if __name__ == "__main__":
    main()
