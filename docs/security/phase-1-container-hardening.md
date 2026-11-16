# Phase 1 container hardening

| Control | Disposition |
| --- | --- |
| Process identity | Frappe image returns to `USER frappe` after the targeted package install. MariaDB and Redis retain their official entrypoints and drop privileges for the daemon. MariaDB's init path uses `gosu` to switch user. |
| Privilege escalation | Compose sets `no-new-privileges:true` for application services, including the configurator. The config validator enforces this setting. MariaDB and Redis keep upstream startup permissions. |
| Network | Only nginx publishes `127.0.0.1:18080`; backend, DB, Redis and websocket ports stay unpublished. Membership in the local project network controls which services can reach DB and Redis. |
| Data and secrets | Named Docker volumes preserve sites, database and queues. MariaDB root secret is a file mount on the DB service. Development state, backup sets and audit output stay under LocalAppData outside OneDrive and Git. |
| Readiness | Existing frontend, MariaDB and Redis health checks remain. Bench worker and scheduler checks complement container status. |
| Provenance | Base images retain explicit digests. The application uses the signed Debian packages for the targeted Chromium update and reverts to the app user afterward. The pre-audit image has a separate local tag. |
| Logs | Treat local logs as private and redact request data, credentials and site configuration when sharing evidence. |
| Deferred controls | Read-only root filesystem and capability drop changes require testing writable temp, logs, asset links, PDF rendering and the upstream data-directory initialization paths. Redis authentication or separate service networks require coordination with Frappe URLs and worker operation. |

The Chromium renderer uses Frappe's current launch configuration, which includes `--no-sandbox`. The privilege-escalation control reduces container privileges and leaves Chromium's sandbox behavior unchanged. Local evaluation continues with synthetic inputs. See [triage](phase-1-vulnerability-triage.md) for remaining renderer risk.
