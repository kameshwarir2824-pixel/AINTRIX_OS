# Local diagnostics

```sh
docker compose -f infra/docker/compose.yaml ps -a
docker compose -f infra/docker/compose.yaml logs --tail 80 configurator backend frontend scheduler queue-short queue-long
docker compose -f infra/docker/compose.yaml exec db healthcheck.sh --connect --innodb_initialized
docker compose -f infra/docker/compose.yaml exec redis-queue redis-cli ping
docker compose -f infra/docker/compose.yaml exec backend bench doctor
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix.localhost show-pending-jobs
curl -fsS http://127.0.0.1:18080/api/method/ping
docker system df
```

If Docker reports a missing named pipe, start Docker Desktop and confirm the Linux engine with `docker version`. If the configurator exits nonzero, inspect its log and DB/Redis health. A 404 or unhealthy frontend before site creation can mean the fixed `aintrix.localhost` site does not exist. A queue probe failure includes the job ID for correlation with worker logs or Desk's failed jobs. Keep logs private and redact credentials or site paths before sharing. Check available space and backup contents after backup failures. Changing the root secret file alone does not rotate a running database credential.

If the CLI runs by absolute path but builds cannot find `docker-credential-desktop`, add Docker Desktop's `resources/bin` directory to the current shell's PATH. If the backend can access MariaDB but a worker reports access denied, inspect whether the site DB account is bound to the IP of the provisioning container. The local setup command supplies the host scope for separate worker containers. Keep MariaDB unpublished and preserve the per-site database grants when correcting an existing local grant.

## Local checks

```sh
ruff check apps infra/scripts
ruff format --check apps infra/scripts
docker compose -f infra/docker/compose.yaml config --quiet
docker compose -f infra/docker/compose.yaml config --format json | python infra/scripts/check_config.py
git diff --check
```

On a host with the Docker engine, follow the build, install, migration and worker checks in [local setup](local-setup.md) and the [isolated restore drill](backup-restore.md). Hosted CI awaits a repository remote.

## Phase 2 document PDF routing

The Phase 2 site binds to 127.0.0.1:18087 on the host. Inside the Compose network, the frontend listens on frontend:8080. Native print rendering expands relative asset links against the origin. For a browser request from the host, that origin was unreachable from the backend renderer and wkhtmltopdf returned ConnectionRefusedError. The print stylesheet returned HTTP 200 at http://frontend:8080/assets/frappe/dist/css/print.bundle.GDFJVZVP.css from the backend.

The AINTRIX before_request hook uses a request-local copy of the settings with the internal origin for the exact native document PDF API on aintrix-phase2.localhost. It preserves the normal site configuration and native print authorization. The existing PDFKit option policy, JavaScript and file restrictions, and Chromium denial remain in place. The hook applies to the HTTP route. A worker-container render was verified with an explicit internal origin, and no registry background job was added.

To recheck, recreate the Phase 2 application services from the current image, run bench --site aintrix-phase2.localhost clear-cache, then run the Playwright and containment scripts from the Phase 2 acceptance report. To roll back the routing change, remove the before_request entry and lab_pdf.py, rebuild the existing Phase 2 Compose project, and clear that site's cache. Neither path requires a database migration.
