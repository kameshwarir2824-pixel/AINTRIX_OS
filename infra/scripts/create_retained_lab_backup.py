"""Keep development snapshots outside Frappe's temporary-backup rotation.

Run from Bench sites directory. Optional AINTRIX_BACKUP_SITE may select only
the retained historical recovery site; never the protected baseline.
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import frappe
from aintrix_os.backup_retention import preserve, seal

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
        if any(path.is_file() for path in temporary.iterdir()):
            preserve(temporary, preserved)
    # new_backup() unconditionally rotates temporary files. Use the installed
    # native on-demand generator directly so this procedure never deletes copies.
    from frappe.utils.backups import BackupGenerator
    generator = BackupGenerator(frappe.conf.db_name, frappe.conf.db_user, frappe.conf.db_password,
        backup_path=str(target.resolve()), db_socket=frappe.conf.db_socket, db_host=frappe.conf.db_host,
        db_port=frappe.conf.db_port, db_type=frappe.conf.db_type)
    generator.get_backup(older_than=0, ignore_files=False, force=True)
    for suffix in ("-database.sql.gz", "-files.tar", "-private-files.tar", "-site_config_backup.json"):
        assert any(path.is_file() and path.name.endswith(suffix) for path in target.iterdir()), "Incomplete backup set"
    seal(target)
    print("RETAINED_BACKUP_DIRECTORY=" + str(target.resolve()))
finally:
    frappe.destroy()
