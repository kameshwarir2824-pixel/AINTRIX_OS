"""Small report downloads using already-authorized, bounded source rows."""

import csv
from io import StringIO

import frappe


def download_report(title, headers, rows, file_type):
    if file_type not in ("CSV", "XLSX"):
        frappe.throw("Choose CSV or XLSX.")
    data = [headers]
    for row in rows:
        safe = []
        for value in row:
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                value = "'" + value
            safe.append(value)
        data.append(safe)
    if file_type == "XLSX":
        from frappe.utils.xlsxutils import make_xlsx

        content = make_xlsx(data, title[:31]).getvalue()
    else:
        buffer = StringIO(newline="")
        csv.writer(buffer).writerows(data)
        content = buffer.getvalue().encode("utf-8-sig")
    frappe.local.response.update(
        filename=title + "." + file_type.lower(), filecontent=content, type="binary",
    )
