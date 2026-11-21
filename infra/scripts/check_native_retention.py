"""Exercise actual Frappe rotation against temporary synthetic files only."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import frappe
from frappe.utils import backups
from aintrix_os.backup_retention import preserve, verify

frappe.init("aintrix-phase2-workflow.localhost", sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
try:
    from aintrix_os.lab_reporting import environment_identity
    environment_identity()
    with TemporaryDirectory(prefix="aintrix-retention-fixture-") as temporary:
        root = Path(temporary)
        rotating = root / "rotating"
        rotating.mkdir()
        (rotating / "synthetic-recovery-point.txt").write_text("Synthetic retained recovery point")
        retained = root / "retained"
        expected = preserve(rotating, retained)
        # Only this fixture path is visible to the real installed deletion function.
        with patch.object(backups, "get_backup_path", return_value=str(rotating)), \
             patch.object(backups, "is_file_old", return_value=True):
            backups.delete_temp_backups()
        assert not list(rotating.iterdir())
        assert verify(retained)["files"] == expected["files"]
    print("PASS installed Frappe temporary rotation deleted only disposable fixtures; retained recovery point intact")
finally:
    frappe.destroy()
