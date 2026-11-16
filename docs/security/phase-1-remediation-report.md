# Phase 1 security remediation report

**BLOCKED for Phase 1 security acceptance.** The patched local stack runs on loopback. Phase 2 has not started.

## Changes and recovery point

- Upgraded only `chromium-common` and `chromium-headless-shell` from 148.0.7778.178-1~deb12u1 to Debian Bookworm Security 156.0.8078.79-1~deb12u1. APT added `liblcms2-2` and `libopenjp2-7`, which the new Chromium packages require. No packages were removed and no system-wide upgrade was run. wkhtmltopdf remains available.
- Configured Frappe to use the installed headless shell. Added `no-new-privileges` to app services and a static check for it. The application still runs as `frappe`. MariaDB and Redis retain their pinned image digests.
- Before the change, copied the database, site configuration, public files and private files into `%LOCALAPPDATA%/AINTRIX/dev/backups/security-audit-20261115144525`. Retained the pre-audit image under `aintrix-local/erpnext:v16.19.1-pre-security-audit`. No schema migration was applied to the source site during this audit.
- If rollback is required, restore the prior Dockerfile and Compose settings, retag the retained pre-audit image to the service tag, and recreate application containers with the same project and volumes. Preserve the external DB secret setting. Use the separate recovery procedure for validating any backup before attempting data recovery on the source site. [Backup and restore](../operations/backup-restore.md)

## Comparable Trivy scans

Counts are matches unless labeled unique. Before and after use unfiltered results from the same feed. No findings were suppressed.

| Image | Critical before → after | High before → after | Unique CVEs before → after |
| --- | ---: | ---: | ---: |
| Application | 282 → 50 | 3,927 → 1,095 | 4,532 → 1,348 |
| MariaDB | 1 → 1 | 25 → 25 | 85 → 85 |
| Redis | 0 → 0 | 0 → 0 | 1 → 1 |

The application removed 6,400 distinct package/advisory pairs, all associated with the two updated Chromium packages, and added 16 pairs across the two new dependency packages. The added findings were 3 Medium, 12 Low and 1 Unknown. No new Critical or High pairs were observed. The 232 removed Chromium Critical matches represented 116 unique Critical CVEs. See [triage](phase-1-vulnerability-triage.md) for evidence, per-package CSVs, SBOMs, and the exact gosu assessment.

## Regression results

| Check | Result |
| --- | --- |
| Compose, image build and dependencies | PASS. Compose resolved correctly, image built, and its `pip check` passed. |
| Frappe, ERPNext and custom app | PASS. Startup health checks passed and `list-apps` retained all three expected versions. |
| Database, workers and scheduler | PASS. Synthetic records and bytes verified; queued verification returned the fixture marker and Bench reported two online workers. Only disposable sites reported the scheduler disabled. |
| Browser and private records | PASS. Playwright and Chrome DevTools loaded login with no errors or warnings, and the local browser authenticated to the Desk setup wizard with no request or page errors. Guest public file returned 200 with expected bytes and guest private file returned 403. |
| PDF | PASS. Both Frappe rendering paths returned valid one-page PDFs containing the expected synthetic text. The first CLI probe failed before rendering due to its working directory; rerunning from the Bench sites directory initialized logging correctly. |
| Container privileges and ports | PASS. Each active application service had UID 1000, an empty effective capability mask and `NoNewPrivs: 1`. Only the frontend published a host port on 127.0.0.1. |
| Backup and recovery | PASS. Created a fresh backup and restored the DB and both file archives into `aintrix-audit-restore.localhost`. Migrated the disposable site, kept its scheduler disabled and verified all three apps and both synthetic file records and bytes in 141.2 seconds. |
| Restart persistence | PASS. Restarted the application, database and Redis services. Both source and restored fixtures verified afterward, the queue probe passed and HTTP ping returned `pong`. |
| Repository checks | PASS. Ruff lint and formatting, Compose validation, Git diff and Markdown checks. |

The remaining application findings and unresolved MariaDB High matches require applicability review and supported patches or documented disposition. The gosu TLS finding is assessed startup-path nonapplicable subject to reviewer confirmation; it remains in the evidence. No risk decision was authorized or recorded. The baseline is still for local evaluation.

Context7 documented Frappe's Chromium configuration. GitHub MCP supplied pinned Frappe and gosu sources and the MariaDB Dockerfile. Playwright, Chrome DevTools and Trivy supplied the local browser and scan checks. [Hardening details](phase-1-container-hardening.md)

## Final targeted update

The post-Chromium image is retained as `aintrix-local/erpnext:v16.19.1-pre-final-triage`. The pre-change database, config and both file archives were copied to `%LOCALAPPDATA%/AINTRIX/dev/backups/final-triage-20261115164907`. Updated Debian Brotli, Mesa, GnuTLS, Perl and MariaDB client packages, plus compatible Python pins. The server and Redis image digests stayed fixed. Both Python environments passed dependency checks. No source database schema migration was performed.

| Image | Critical matches / distinct before → after | High matches / distinct before → after |
| --- | --- | --- |
| Application | 50 / 29 → 18 / 18 | 1,095 / 563 → 1,022 / 534 |
| MariaDB | 1 / 1 → 1 / 1 | 25 / 25 → 25 / 25 |
| Redis | 0 / 0 → 0 / 0 | 0 / 0 → 0 / 0 |

Same-feed unfiltered scans of live image IDs introduced no High or Critical package/advisory pairs. Original evidence remains preserved. Final JSON, application SBOM, grouped CSVs, upstream probe results and comparison are under `%LOCALAPPDATA%/AINTRIX/dev/security-audit`. [Critical dispositions](phase-1-critical-advisory-matrix.md)

Compose build and startup, installed apps, synthetic DB record and file verification, queue execution, two online workers and both PDF engines passed. Playwright authenticated to the Desk setup wizard and read the private fixture. Guest private access returned 403, and Chrome DevTools found no login warnings or errors. Runtime inspection verified loopback frontend, unpublished DB and Redis, and backend no-new-privileges. Trivy found zero secret matches in the workspace scope excluding Git metadata and the skill directory. Context7 and GitHub MCP supplied Bench backup and Frappe dependency evidence. Codex Security was discoverable. Trivy performed the local scans.

Restored the pre-change backup into the separate `aintrix-final-restore.localhost` site, migrated the restore target and verified the app list and both fixture files in 173.2 seconds. The restore target scheduler remained disabled. After restarting all long-running services, the source and restored fixture checks, source queue, app list, health endpoint, dependency check and both PDF renderers passed again. Ruff, Compose, matrix reconciliation, Markdown links and whitespace checks passed.

## Decision-gate comparison

This pass made documentation changes only. Trivy 0.76.2 rescanned the same live image digests with the same unfiltered settings and cached vulnerability databases. The three `*-decision-gate.json` files are preserved beside the earlier JSON and SBOMs. Compared as multisets of target, package, installed version, advisory ID and severity, every result matched the previous pass.

| Image | Critical matches / distinct before → after | High matches / distinct before → after |
| --- | --- | --- |
| Application | 18 / 18 → 18 / 18 | 1,022 / 534 → 1,022 / 534 |
| MariaDB | 1 / 1 → 1 / 1 | 25 / 25 → 25 / 25 |
| Redis | 0 / 0 → 0 / 0 | 0 / 0 → 0 / 0 |

The gate pass used GitHub MCP for pinned dependency metadata and checked official Debian, Go and publisher advisories. Live Docker and Frappe probes verified digests, network binding, no-new-privileges, DB engine, OAuth configuration and renderer entry points. Browser, PDF, restart and restore attestations come from the preceding remediation against the same digest. This documentation-only gate did not rerun those workflows or invoke browser MCPs, Context7 or Codex Security.

## Targeted uv remediation

Retained the working image as `aintrix-local/erpnext:v16.19.1-pre-uv` at digest `sha256:529ae5b6aac6087554bcca55e26a13170aecced4ed1708d6b55b7df1a695be3e`. Verified the four artifacts in the already restored pre-change backup under `%LOCALAPPDATA%/AINTRIX/dev/backups/final-triage-20261115164907`. The database archive and both file archives could be read and both archives contained the expected fixture. Installed Bench 5.31.1 with uv 0.13.5 and the corresponding system dependency pins. The Frappe and ERPNext versions, app code, app dependencies, volumes, secrets, MariaDB and Redis images were preserved.

| Image | Critical matches before → after | High matches before → after | Distinct High IDs before → after |
| --- | --- | --- | --- |
| Application | 18 → 17 | 1,022 → 1,015 | 534 → 534 |
| MariaDB, unchanged digest | 1 → 1 | 25 → 25 | 25 → 25 |
| Redis, unchanged digest | 0 → 0 | 0 → 0 | 0 → 0 |

The unfiltered cached-feed Trivy scan of rebuilt digest `sha256:e93055ec78e3ac362748f06c4f826690ad544141e5ff3562dec240948ea67306` cleared GHSA-hq85-5cpj-mr62 and added no new Critical or High package/advisory pairs. Application scan `app-uv-remediation.json`, CycloneDX SBOM, comparison JSON, and secret-scan results are in the external security-audit directory. MariaDB and Redis counts are carried forward for their unchanged, verified digests. No findings were suppressed.

### Compatibility and remaining work

**Pillow and PyJWT.** The installed Frappe 16.18.3 pins Pillow 12.2.x and PyJWT 2.12.x. Tagged Frappe v16.56.0 declares Pillow 13.0.x and PyJWT 2.15.x, a supported candidate to evaluate with an officially paired ERPNext image. Pairing, isolated migration, recovery and regression verification remain open. No dependency override was installed. Blocking only the optimization endpoint would leave upload EXIF stripping and other image decoding paths available. A real isolation proposal would need to restrict image uploads, optimization, previews and any other route reaching affected decoders, with account and storage controls and positive and negative tests. Such a restriction would remove currently working behavior and was not applied. [Candidate Frappe metadata](https://github.com/frappe/frappe/blob/v16.56.0/pyproject.toml)

**Node and esbuild.** The socketio service starts Node with Frappe's realtime entry point. Isolated `bench build --app frappe --production` used Yarn 1.22.22 and esbuild 0.14.54 to create JS/CSS assets and compile translations. Expected Redis-cache warnings occurred in the network-disabled container. The asset build demonstrates a maintenance dependency. Startup and the restore migration passed with the existing package set. A split image could build and retain bundles and translations in a builder, ship a resolved realtime dependency closure separately, and keep Bench plus build tooling in an explicit maintenance image. Asset links, migration hooks, workers, websocket operation and rollback would need validation together. No tools were removed. [Official websocket guidance](https://github.com/frappe/frappe_docker/blob/main/docs/06-migration/01-migrate-from-multi-image-setup.md)

**Other findings.** The current Debian tracker still lists the installed Chromium release as Bookworm Security's available version; GLib, libxml2 and SQLite remain in the caller and base-image review. The official MariaDB 11.8 tag still resolves to the installed digest. Existing MiniZip, Ghostscript and gosu assessments require independent review. [Remaining gate](phase-1-security-decision.md) · [Debian Chromium tracker](https://security-tracker.debian.org/tracker/source-package/chromium)

### Verification

Docker Compose validation, build and startup passed. Bench and uv version checks, system and app dependency checks, isolated uv venv and package install, and isolated Frappe asset compilation passed. App list, DB fixtures, queue worker and scheduler health, synthetic JPEG optimization, both PDF engines and guest access checks passed. The first combined image/PDF probe exited nonzero with subprocess detail uncaptured; the diagnostic rerun passed. Playwright authenticated to Desk and loaded 47 asset responses, verified the private fixture, and found no page errors. Chrome DevTools reported no login console warnings or errors. Docker inspection confirmed loopback-only frontend, unpublished DB and Redis, and non-root backend with no-new-privileges. Trivy found zero secret matches in the scanned workspace scope. Ruff and Git checks passed.

The four project skills guided compatibility, security, infrastructure, and QA. GitHub MCP and Context7 provided upstream metadata and service guidance. Browser MCPs and local Playwright checked the site. Trivy generated the local security evidence; no Codex Security scan was run.

Restored the pre-change backup into `aintrix-uv-restore.localhost`, disabled its scheduler, migrated the restore target and verified its apps, synthetic database records and both file contents in 144.9 seconds. The source site was not migrated. If rollback is required, restore the prior Dockerfile pins and retag the retained pre-uv image to the Compose service tag, then recreate only application services using the existing project, secrets and volumes. That rollback reintroduces the uv advisory.

After restarting all application services, Compose health, app list, source and restored fixtures, source queue, scheduler diagnostics, JPEG optimization, both PDF renderers and HTTP authorization checks passed again.

## Isolated Frappe upgrade trial

Frappe 16.56.0 with ERPNext 16.19.1, Pillow 13.0.0 and PyJWT 2.15.1 built and migrated on a separate Compose project. Scanner comparison found no new Critical or High package/advisory pairs and cleared the tracked Pillow/PyJWT advisories for the candidate alone. Its raw match counts increased because of retained package caches and additional copies. The existing working image was not replaced. [Trial and scan evidence](../engineering/phase-1-framework-upgrade-trial.md)

The [aligned evaluation](../engineering/phase-1-aligned-candidate.md) records the npm/tar, shell-quote and ERPNext banking dependency remediations against unfiltered Trivy evidence. No finding was suppressed.

The [final security candidate](../engineering/phase-1-security-candidate.md) removes runnable Chromium and pins authenticated Debian Expat and NGINX security updates. Its full unfiltered scan records 9 Critical and 557 High raw rows, with 364 fewer High rows and no new Critical or High package/advisory pairs versus the engineering evaluation.
