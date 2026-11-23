"""Restore retained capacity/calendar evidence into a new unpublished schema.

Run in the backend from bench root. Root password is read from stdin; set
AINTRIX_RETAINED_BACKUP to the validated retained snapshot directory.
"""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys

target = os.environ.get("AINTRIX_RECOVERY_SITE", "aintrix-rc1-recovery.localhost")
assert target in ("aintrix-capacity-calendar-recovery.localhost", "aintrix-closure-recovery.localhost", "aintrix-atomic-recovery.localhost", "aintrix-import-recovery.localhost", "aintrix-final-import-recovery.localhost", "aintrix-import-lifecycle-recovery.localhost", "aintrix-rc1-recovery.localhost")
sites = Path("sites")
assert not (sites / target).exists(), "Refusing to overwrite an existing recovery target"
root_password = sys.stdin.read().strip()
assert root_password
backup = Path(os.environ["AINTRIX_RETAINED_BACKUP"]).resolve()
retained = (sites / ".aintrix-retained-backups").resolve()
assert backup.is_relative_to(retained)
from aintrix_os.backup_retention import verify
verify(backup)
sql = list(backup.glob("*-database.sql.gz"))
public = [path for path in backup.glob("*-files.tar") if not path.name.endswith("-private-files.tar")]
private = list(backup.glob("*-private-files.tar"))
assert len(sql) == len(public) == len(private) == 1
log = retained / (target + "-restore.log")


def run(step, arguments):
    result = subprocess.run(["bench", *arguments], capture_output=True, text=True)
    if result.returncode:
        log.write_text(result.stdout + result.stderr)
        log.chmod(0o600)
        raise SystemExit("Recovery preparation failed at " + step + "; inspect private retained log")


run("new-site", ["new-site", target, "--db-host", "db", "--mariadb-user-host-login-scope", "%",
    "--db-root-password", root_password, "--admin-password", secrets.token_urlsafe(32)])
config_path = sites / target / "site_config.json"
config = json.loads(config_path.read_text())
assert all(config["db_name"] != json.loads((sites / site / "site_config.json").read_text())["db_name"]
           for site in ("aintrix-phase2.localhost", "aintrix-phase2-workflow.localhost"))
config.update(mute_emails=1, pause_scheduler=1, allow_tests=1)
config_path.write_text(json.dumps(config, indent=2))
run("restore", ["--site", target, "restore", str(sql[0]), "--with-public-files", str(public[0]),
    "--with-private-files", str(private[0]), "--db-root-password", root_password])
run("disable-scheduler", ["--site", target, "disable-scheduler"])
run("migrate", ["--site", target, "migrate"])
print("PASS new capacity/calendar recovery site restored and migrated; distinct database, muted mail, scheduler disabled")
