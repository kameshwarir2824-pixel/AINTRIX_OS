"""Create an unpublished, separately credentialed native-accounting test database.

Run inside the backend from bench root, with the DB root password on stdin.
Never reuses an existing target or mutates either running lab.
"""
import json
from pathlib import Path
import secrets
import subprocess
import sys

target = "aintrix-native-gl-test.localhost"
sites = Path("sites")
if (sites / target).exists():
    raise SystemExit("Target already exists; inspect and reuse its evidence explicitly.")
root_password = sys.stdin.read().strip()
assert root_password
backup = sites / "aintrix-phase2-workflow.localhost/private/backups/20261118_125542-aintrix-phase2-workflow_localhost-database.sql.gz"
assert backup.is_file()


def run(args):
    result = subprocess.run(["bench", *args], capture_output=True, text=True)
    if result.returncode:
        # Subprocess arguments contain credentials; never print them or raw tracebacks.
        raise SystemExit("Isolated site preparation failed at " + args[0] + "; inspect private Bench logs.")


run(["new-site", target, "--db-host", "db", "--mariadb-user-host-login-scope", "%",
     "--db-root-password", root_password, "--admin-password", secrets.token_urlsafe(32)])
config_path = sites / target / "site_config.json"
config = json.loads(config_path.read_text())
assert all(config["db_name"] != json.loads((sites / name / "site_config.json").read_text())["db_name"]
           for name in ("aintrix-phase2.localhost", "aintrix-phase2-workflow.localhost"))
config.update(mute_emails=1, pause_scheduler=1, allow_tests=1)
config_path.write_text(json.dumps(config, indent=2))
run(["--site", target, "restore", str(backup.resolve()), "--db-root-password", root_password])
print("PASS isolated native GL database restored; unpublished, mail muted, scheduler paused")
