# Local setup

Run from repository root using a Linux-container Docker Engine and Docker Compose. The examples use POSIX shell syntax. Git Bash or a dedicated WSL development distribution can run them. Docker volumes hold runtime data. The custom image extends the official ERPNext base with the local app. It uses the upstream multi-process Compose layout and avoids the disposable quick demo.

```sh
docker version
docker compose version
export AINTRIX_DB_SECRET_FILE="$(cygpath -m "$LOCALAPPDATA")/AINTRIX/dev/db-root"
python infra/scripts/init_secrets.py
docker compose -f infra/docker/compose.yaml config --quiet
docker compose -f infra/docker/compose.yaml config --format json | python infra/scripts/check_config.py
docker compose -f infra/docker/compose.yaml build configurator
docker compose -f infra/docker/compose.yaml up -d
docker compose -f infra/docker/compose.yaml ps -a
```

The secret path example uses Git Bash with Windows Docker. In a native Linux shell use an absolute path such as `$HOME/.local/share/aintrix/dev/db-root` and keep that setting for subsequent Compose sessions. The frontend may report unhealthy until the site exists. Use `infra/docker/.env.example` as the template for an optional local port override passed with `--env-file`. Staging requires its own project, storage, identity and secrets.

Create the development site once. Read the generated database credential privately when prompted and use a new administrator password from a password manager. Keep both out of terminal history, scripts and logs. The script preserves an existing DB secret. On Windows keep the workspace/secrets accessible only to your user and exclude the secret directory from sync or use an equivalent private working copy.

```sh
docker compose -f infra/docker/compose.yaml exec backend bench new-site aintrix.localhost --db-host db --mariadb-user-host-login-scope '%' --install-app erpnext --install-app aintrix_os
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix.localhost enable-scheduler
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix.localhost migrate
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix.localhost list-apps
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix.localhost execute aintrix_os.smoke.seed
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix.localhost execute aintrix_os.smoke.queue_probe
```

The site DB account uses the MariaDB host scope `%` so workers and recreated containers on the Compose network can connect. Its grants are limited to the site schema, and the DB has no published port.

Open `http://127.0.0.1:18080/login`, sign in as the local Administrator and inspect browser console/network. A fresh site lands on the Desk setup wizard. Use only synthetic fixtures. Verify app installation via `list-apps`. The app contains the Frappe module and Bench-only checks. The scaffold follows upstream app conventions directly.

The isolated [aligned Phase 1 candidate](../engineering/phase-1-aligned-candidate.md) documents the separate Compose project, pinned build and start/stop commands. Keep the existing working and trial configurations available.
