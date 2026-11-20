"""Keep development snapshots outside Frappe's temporary-backup rotation.

Run from Bench sites directory. Optional AINTRIX_BACKUP_SITE may select only
the retained historical recovery site; never the protected baseline.
"""
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
import frappe

site = os.environ.get("AINTRIX_BACKUP_SITE", "aintrix-phase2-workflow.localhost")
assert site in ("aintrix-phase2-workflow.localhost", "aintrix-person-capacity-recovery.localhost")
config = json.loads((Path(site) / "site_config.json").read_text())
baseline = json.loads(Path("aintrix-phase2.localhost/site_config.json").read_text())
assert config["db_name"] != baseline["db_name"]
frappe.init(site, sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
try:
    assert frappe.db.sql("select database()")[0][0] == config["db_name"]
    assert frappe.are_emails_muted()
    if site == "aintrix-phase2-workflow.localhost":
        from aintrix_os.lab_reporting import environment_identity
        environment_identity()
    else:
        source = json.loads(Path("aintrix-phase2-workflow.localhost/site_config.json").read_text())
        assert config["db_name"] != source["db_name"]
        assert not frappe.db.get_single_value("System Settings", "enable_scheduler")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    target = Path(".aintrix-retained-backups") / (site + "-" + stamp)
    target.mkdir(parents=True, exist_ok=False, mode=0o700)
    temporary = Path(frappe.get_site_path("private", "backups"))
    if temporary.exists():
        preserved = target / "preexisting-temporary-backups"
        preserved.mkdir(mode=0o700)
        for path in temporary.iterdir():
            if path.is_file():
                shutil.copy2(path, preserved / path.name)
    from frappe.utils.backups import new_backup
    new_backup(backup_path=str(target.resolve()), ignore_files=False, force=True)
    assert len(list(target.iterdir())) >= 4
    print("RETAINED_BACKUP_DIRECTORY=" + str(target.resolve()))
finally:
    frappe.destroy()
