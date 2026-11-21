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
        from frappe.desk.page.backups.backups import cleanup_old_backups
        count_rotating = root / "count-limited"
        count_rotating.mkdir()
        groups = {}
        for index in range(3):
            path = count_rotating / f"synthetic-point-{index}.txt"
            path.write_text(f"Synthetic count-retention point {index}")
            groups[str(index)] = [path]
        count_retained = root / "count-retained"
        count_expected = preserve(count_rotating, count_retained)
        cleanup_old_backups(groups, 1)
        assert len(list(count_rotating.iterdir())) == 1
        assert verify(count_retained)["files"] == count_expected["files"]
    print("PASS installed age-based and count-based Frappe rotations removed only temporary fixtures; retained recovery points intact")
finally:
    frappe.destroy()
