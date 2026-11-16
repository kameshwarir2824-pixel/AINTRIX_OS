# Phase 1 final security remediation candidate

The separately named `aintrix-phase1-security` Compose project publishes only `127.0.0.1:18084`. It uses independent data volumes and a separate DB secret. The application image is `sha256:4e222ab2fb255a536974c7b412ca46aee658c1100c35deab512868d406516d57`, built from the previously evaluated Frappe 16.56.0, ERPNext 16.55.0, Bench 5.31.1 and uv 0.13.5 image `sha256:9abf6a3f8618840d01dcc13ab6d0cee694b520f398cb768f315b3180b5e0c2d7`.

## Changes and limits

- Patched `libexpat1` to `2.5.0-1+deb12u5` and `nginx` and `nginx-common` to `1.22.1-9+deb12u10`. The build retrieved those exact versions from authenticated Debian Bookworm security indexes. No unrelated packages were upgraded.
- Removed `chromium-headless-shell` and `chromium-common` from the candidate's runnable filesystem. A root-owned executable at the configured Chromium path exits with status 126. The pinned Frappe selector finds this executable and avoids its download fallback. The vulnerable distribution release remains in the inherited image lineage. The candidate image must stay scoped to this isolated runtime, and lower-layer artifact contents remain relevant to a redistribution assessment.
- Debian lists its current Bookworm Chromium release as vulnerable to CVE-2026-121035. Google's upstream Linux release contains the fix, but the pinned Frappe launcher includes `--no-sandbox`, and the current container profile denied an unprivileged namespace test. Chromium PDF output is disabled on this candidate. Re-enablement requires a supported patched package, a sandbox-preserving integration, and an independently verified renderer boundary.
- wkhtmltopdf remains the tested renderer for synthetic fixtures. Frappe's wkhtmltopdf helper disables JavaScript and local-file access. A general renderer egress restriction, a comprehensive HTML trust boundary and approval for arbitrary document input are still outstanding.

[Debian Chromium tracker](https://security-tracker.debian.org/tracker/CVE-2026-121035) · [Google Chrome release](https://chromereleases.googleblog.com/2026/11/stable-channel-update-for-desktop.html) · [Debian Expat tracker](https://security-tracker.debian.org/tracker/CVE-2025-59375)

## Build, start, stop and rollback

Verify the inherited image ID before rebuilding. Use the existing synthetic recovery runbook to provision the candidate site before waiting on web health. Derive the MariaDB host mask from the candidate network via Bench's `--mariadb-user-host-login-scope`. Keep secrets and backup files outside Git.

```powershell
docker image inspect aintrix-local/erpnext:phase1-evaluation --format '{{.Id}}'
docker build -t aintrix-local/erpnext:phase1-security-release -f infra/docker/Dockerfile.phase1-security .
$env:AINTRIX_SECURITY_DB_SECRET_FILE = "$env:LOCALAPPDATA/AINTRIX/security-final/db-root"
$env:AINTRIX_DB_SECRET_FILE = $env:AINTRIX_SECURITY_DB_SECRET_FILE
python infra/scripts/init_secrets.py
$cf = @('-f','infra/docker/compose.yaml','-f','infra/docker/compose.phase1-security.yaml')
docker compose @cf config --format json | python infra/scripts/check_config.py
docker compose @cf up -d --no-build
docker compose @cf stop
```

Keep the original projects and volumes in place. Rollback of the security candidate means stopping only its project. For data recovery, use the preserved pre-change checkpoint with the matching prior candidate image in a separately named recovery project. Verify the recovered records and exact files before switching any evaluation URL. Do not republish the prior Chromium renderer as part of rollback. [Backup and restore](../operations/backup-restore.md)

## Security decision scope

The package remains pending independent release review. The zlib and libminizip binary hashes match the previously assessed candidate, and the MariaDB digest and gosu binary hash are unchanged. Retain the accepted nonapplicability of CVE-2023-45853 for the flagged zlib package and CVE-2025-68121 for MariaDB's gosu startup path. The latter conclusion does not cover the separate application esbuild match or the 25 gosu High matches. No risk exception approved. Proposed reassessment is 15 December 2026, or sooner on any change to binaries, input trust, enabled features, or network exposure.

## Exact image scan and review

Unfiltered Trivy 0.76.2 JSON, CycloneDX inventory, and package/advisory comparison are preserved under `%LOCALAPPDATA%/AINTRIX/dev/security-audit` as `phase1-security-release-app.json`, `phase1-security-release-app.cdx.json` and `phase1-security-comparison.json`. The retained vulnerability database settings match the previous baseline.

| Application image | Raw Critical | Raw High | Distinct Critical | Distinct High |
| --- | ---: | ---: | ---: | ---: |
| Working | 17 | 1,015 | 17 | 534 |
| Engineering evaluation | 9 | 921 | 9 | 446 |
| Security remediation candidate | 9 | 557 | 9 | 260 |

From the engineering evaluation, removal of the two Chromium packages cleared 346 High matches from the merged runtime scan, the Expat update cleared eight, and the NGINX update cleared ten. No new Critical or High severity-package-advisory pairs appeared. CVE-2026-121035 is addressed for this candidate by removal and launch denial, with no claim of an upstream fix in the inherited Debian package. The unchanged MariaDB digest retains 1 Critical and 25 High scanner matches. Redis retains zero Critical and High matches.

The final digest passed startup, service recreation, migration, Compose validation, MariaDB fixture and worker checks, portable Python dependency checks, and all 23 visible module route probes. Playwright tested valid/invalid login, logout, session expiry, realtime, JPEG and PNG upload, guest file denial and guest/authenticated MCP denial. The restricted authenticated account received 403 for direct private Workspace and image requests. The image rendered a synthetic page containing text and an embedded PNG through wkhtmltopdf. The Frappe Chromium executable selector resolved the root-owned denial shim, which returned 126 without a download. That test established the absence of Chromium rendering through the configured path. The tests did not establish a containment boundary for arbitrary wkhtmltopdf document inputs.

The final native Expat package version is independently inventoried by dpkg. A benign XML parse through Python also passed, but Python reports its own Expat 2.7.3, so that is application regression evidence only. NGINX validated the effective configuration and served normal login, Desk and realtime traffic. [Remaining advisory actions](../security/phase-1-security-decision.md)

## Recovery and verification result

Bench backed up the final digest's database, public files and private files and restored them into the unpublished `aintrix-security-restore.localhost` schema. The restore site migrated, returned pong internally, and retained exact JPEG/PNG hashes and the original fixtures after all security-project services restarted. The live worker probe and MCP 404 passed after restart. Earlier ports 18080 through 18083 and the new port 18084 returned pong. The checkpoint is under `%LOCALAPPDATA%/AINTRIX/security-final/recovery-backup`.

Final-digest scheduler jobs completed. The app process reported no effective Linux capabilities and NoNewPrivs=1. MariaDB site grants were schema scoped with no grant option. Bench restore retained subnet grants and additional address-specific grants inside the isolated network. Docker inspected the backend and frontend as non-root with no-new-privileges and only the frontend loopback port published. The MariaDB and Redis services publish no host ports.

GitHub MCP confirmed the pinned Frappe fallback behavior. Context7 checked Docker security options. Local Playwright exercised authenticated workflows, and Playwright MCP and Chrome DevTools opened the candidate's login. Codex Security's Daybreak access check returned not granted. No Codex Security scan ran. The preserved scanner evidence is Trivy output. Compose validation, Ruff and Git whitespace checks passed.

**Engineering PASS for the tested synthetic scope with Chromium disabled. Security BLOCKED. Promotion NO-GO. Phase 1 BLOCKED.** No additional approval or exception was recorded. Phase 2 was not started.
