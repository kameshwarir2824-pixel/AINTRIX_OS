"""Local-only infrastructure checks invoked through Bench, never HTTP."""

import frappe

MARKER = "aintrix-phase1-smoke"
PAYLOAD = b"AINTRIX synthetic infrastructure smoke fixture\n"


def seed():
    """Create deterministic public and private files on the development site."""
    for private in (0, 1):
        filename = _filename(private)
        if not frappe.db.exists("File", {"file_name": filename, "is_private": private}):
            frappe.get_doc(
                {
                    "doctype": "File",
                    "file_name": filename,
                    "is_private": private,
                    "content": PAYLOAD,
                }
            ).insert()
    frappe.db.commit()
    return verify()


def verify():
    """Verify recovered file records and bytes through the storage API."""
    for private in (0, 1):
        name = frappe.db.get_value(
            "File", {"file_name": _filename(private), "is_private": private}
        )
        if not name:
            raise RuntimeError("Synthetic file record missing")
        content = frappe.get_doc("File", name).get_content()
        if isinstance(content, str):
            content = content.encode()
        if content != PAYLOAD:
            raise RuntimeError("Synthetic file content mismatch")
    return MARKER


def _filename(private):
    return f"{MARKER}-{private}.txt"


def queue_probe():
    """Wait for a worker to complete an independent database/file read."""
    from time import monotonic, sleep

    job = frappe.enqueue("aintrix_os.smoke.verify", queue="short", timeout=30)
    deadline = monotonic() + 30
    while monotonic() < deadline:
        if job.is_finished:
            if job.return_value() != MARKER:
                raise RuntimeError("Worker returned an unexpected result")
            return MARKER
        if job.is_failed:
            raise RuntimeError(f"Worker job failed: {job.id}")
        sleep(0.5)
    raise TimeoutError(f"Worker job did not finish: {job.id}")
