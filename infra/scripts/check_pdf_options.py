"""Exercise the PDF option boundary without launching the renderer."""

from unittest.mock import patch

import frappe
from frappe.utils import pdf


def main():
    frappe.local.flags = frappe._dict(mute_messages=True)
    assert pdf.pdfkit.api.PDFKit is pdf.FrappePDFKit
    kit = pdf.FrappePDFKit('<meta name="pdfkit-orientation" content="Landscape">', "string")
    assert "orientation" not in kit.options
    cases = (
        {"unknown-option": "fixture"},
        {"orientation": "invalid"},
        {"page-width": "501mm"},
        {"margin-top": 12},
        {"disable-javascript": False},
        {"disable-local-file-access": False},
    )
    for options in cases:
        with patch.object(pdf.pdfkit, "from_string", side_effect=AssertionError("renderer called")):
            try:
                pdf.get_pdf("<p>Synthetic</p>", options=options)
            except frappe.ValidationError as error:
                assert "Invalid PDF renderer option" in str(error)
            else:
                raise AssertionError(f"Unexpected acceptance: {options}")
    print("Metadata ignored; unknown, invalid, out-of-range and mandatory-control options denied before rendering")


if __name__ == "__main__":
    main()
