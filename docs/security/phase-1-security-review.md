# Phase 1 security review

Static Compose review found one declared host port bound to 127.0.0.1 and no declared DB, Redis, websocket, worker or scheduler publication. The application services use the official non-root base image. MariaDB reads its root password from a local file secret. The backend does not need a mounted root secret after setup and uses prompts for administrative commands. Keep Docker access restricted: host Docker operators can access volumes, memory and mounted secrets. HTTP is limited to this development loopback environment.

Git has no tracked files. `.gitignore` protects local environment files, project backup directories and generated secrets. The Docker build context excludes them as well. The secret generator sets restrictive POSIX modes; Windows inherits ACLs from the parent. Review ACLs and use unsynced storage for backups. Local service membership is the trust boundary for Redis. Database and queue exposure still require post-start validation.

Runtime inspection confirmed the frontend alone publishes a host port at `127.0.0.1:18080`. All active containers had privileged mode disabled; application containers run as `frappe`. An unauthenticated request received HTTP 200 and the expected bytes for the public fixture and HTTP 403 for the private fixture. The site DB account has per-schema grants and permits connections from the separate containers on the local Compose network. MariaDB and Redis publish no host ports. No customer, employee, bank or legal records were used.

## Original image findings

Docker Scout required sign-in. Local Trivy 0.76.2 scanned the pinned images for High and Critical findings. Counts are scanner matches and can include the same advisory for multiple packages. Application reachability and license compliance still require review.

| Image | Critical matches | High matches | Concentration |
| --- | ---: | ---: | --- |
| Redis | 0 | 0 | Alpine package scan |
| MariaDB | 1 | 25 | Bundled `gosu` Go binary |
| AINTRIX ERPNext image | 282 | 3927 | Primarily bundled Chromium packages, with additional Node, Python and Go matches |

Full MariaDB and application reports are in `%LOCALAPPDATA%/AINTRIX/dev/phase1-mariadb-vulnerabilities.json` and `phase1-erpnext-vulnerabilities.json` in the same directory. Keep this stack local and synthetic. Review affected packages and fixed versions before clearing the security gate. The scan does not establish whether individual findings are reachable in this deployment.

## Audit update

The targeted Chromium patch and application container hardening were applied locally. The application rescan reported 50 Critical and 1,095 High matches. MariaDB and Redis counts remained unchanged. See the [remediation report](phase-1-remediation-report.md) for regression evidence and [triage](phase-1-vulnerability-triage.md) for unresolved findings. The security gate remains blocked.

The subsequent targeted update reduced the app to 18 Critical and 1,022 High matches. MariaDB and Redis counts remain unchanged. Scoped MiniZip, Ghostscript and gosu assessments await reviewer confirmation. No findings were suppressed. [Critical matrix](phase-1-critical-advisory-matrix.md) · [Security decision](phase-1-security-decision.md)

The Bench/uv update cleared GHSA-hq85-5cpj-mr62. The current application scan reports 17 Critical and 1,015 High matches. The live network and privilege controls remain in effect. The decision to accept local development remains blocked by unresolved advisories and independent review. [Targeted retest](phase-1-remediation-report.md) · [Proposed decision deadline and owners](phase-1-security-decision.md)
