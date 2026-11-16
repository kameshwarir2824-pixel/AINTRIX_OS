# Phase 1 clean runtime image trial

**Scope** Isolated synthetic validation on 127.0.0.1:18082 in Compose project `aintrix-framework-clean`. The working project (18080) and first framework trial (18081) remain available for comparison. Phase 1 remains blocked and promotion remains NO-GO.

## Build and evidence

The clean build uses the verified working image as its base and the same Frappe source commit as the first trial. BuildKit mounts the Yarn download cache outside committed layers. The pip install uses `--no-cache-dir`. Production assets, installed Node dependencies, the Linux esbuild binary, Python metadata, and the Bench maintenance workflow remain available. This is a fresh lineage from the working base, with no previous trial layers. The working base itself still contains older package bytes in its layers. The merged filesystem retains a small inherited pip cache, runtime dependencies, and the shallow Frappe checkout. This build does not flatten the working base.

| Image | Docker image ID | Docker size |
| --- | --- | ---: |
| Working | `sha256:e93055ec78e3ac362748f06c4f826690ad544141e5ff3562dec240948ea67306` | 4.02 GB |
| First trial | `sha256:2518fd6700b94052d24666147b71f42e3ff03d83da8f34414dffa4f24ff50107` | 6,782,520,423 bytes |
| Clean | `sha256:fe7e52f80b4f94917e484ddb7ca965fbe0809804edc8958763c0983d1f2b12f2` | 5,486,238,653 bytes |

The clean image ran Frappe 16.56.0, ERPNext 16.19.1, Bench 5.31.1, uv 0.13.5, Python 3.14.2, Node 24.12.0, Pillow 13.0.0 and PyJWT 2.15.1. Runtime pip integrity passed. The saved Python runtime inventories match between trial and clean image. The retained shallow Frappe checkout is 23 MiB and installed Frappe Node dependencies are 389 MiB. The previous image contained a 683 MiB Yarn cache and 159 MiB pip cache. The clean running backend had no Yarn cache and reported approximately 4.6 MiB pip cache.

```powershell
docker image inspect aintrix-local/erpnext:phase1-trial-base --format '{{.Id}}'
docker build --progress plain -t aintrix-local/erpnext:frappe-16.56.0-clean -f infra/docker/Dockerfile.framework-clean .
$env:AINTRIX_CLEAN_DB_SECRET_FILE = "$env:LOCALAPPDATA/AINTRIX/clean/db-root"
$env:AINTRIX_DB_SECRET_FILE = $env:AINTRIX_CLEAN_DB_SECRET_FILE
python infra/scripts/init_secrets.py
$cf = @('-f','infra/docker/compose.yaml','-f','infra/docker/compose.framework-clean.yaml')
docker compose @cf config --format json | python infra/scripts/check_config.py
docker compose @cf up -d --no-build
```

The base alias must resolve to the working image ID above. Create and restore the isolated site before waiting for frontend health because the frontend healthcheck requires the site. Use the backup/restore runbook and the clean hostname. The Python resolver currently uses upstream constraints. An independently reproducible digest requires locking the resolved package artifacts and verifying a second build. [Backup restore runbook](../operations/backup-restore.md)

## Unfiltered security comparison

Trivy 0.76.2 used the retained vulnerability and Java databases and scanned the exact local clean image ID. Full JSON, CycloneDX inventory and path comparison remain under `%LOCALAPPDATA%/AINTRIX/dev/security-audit/framework-clean-*`. Python inventories and migration evidence remain under `%LOCALAPPDATA%/AINTRIX/clean`.

| Image | Raw Critical | Raw High | Unique Critical IDs | Unique High IDs |
| --- | ---: | ---: | ---: | ---: |
| Working | 17 | 1,015 | 17 | 534 |
| First trial | 93 | 1,921 | 11 | 460 |
| Clean | 11 | 941 | 11 | 460 |

Comparing the first trial to the clean image, the path audit attributes all 82 Critical and 980 High match reductions to 50 paths under the Yarn cache. The esbuild platform copies account for 80 Critical and 940 High matches within that set. Installed esbuild still contributes Go standard library advisories. There were zero added Critical/High severity-package-advisory pairs against either baseline. The clean image retains GLib, libxml2, SQLite, MiniZip, Node loader-utils, shell-quote, tar and esbuild Critical findings. Chromium and serious document and authentication High exposures need review. Pillow, its separate Ghostscript advisory, and PyJWT remain absent from the clean scan. MariaDB gosu is unchanged and requires independent review. Cache removal reduces duplication and does not resolve advisories in installed dependencies.

## Navigation evidence and release alignment

ERPNext 16.19.1 declares Frappe >=16.0.0,<17.0.0. The declared range allows startup but does not establish support for ERPNext-curated module docks in the newer Desk. The first trial saw 22 legacy ERPNext sidebar fixtures skipped and used generated fallback. ERPNext 16.50 introduced app-level navigation changes alongside Frappe 16.50. Evaluate a supported ERPNext release shipping module sidebars as a separately scoped compatibility trial if the curated navigation is required. [Frappe navigation migration](https://docs.frappe.io/framework/user/en/desk/navigation/migrating-to-the-new-navigation) · [ERPNext 16.50 release](https://github.com/frappe/erpnext/releases/tag/v16.50.0) · [ERPNext 16.19.1 manifest](https://github.com/frappe/erpnext/blob/v16.19.1/pyproject.toml)

## Promotion and rollback

Keep the candidate isolated. Before any authorized promotion, capture a fresh working backup and working image digest, verify an independently reproducible candidate and satisfy the navigation, regression, and security gates. For rollback, restore the pre-upgrade database and both file archives with the old image into a separate recovery environment, verify it, and only then switch traffic. Keep the migrated schema separate from the old image. Review residual security decisions by 15 December 2026 as proposed. The security owner must independently confirm proposed nonapplicability and an authorized owner must explicitly accept any deferred applicable risk for the tested digest and a defined period.

## Exact-image regression results

| Check | Observed result |
| --- | --- |
| Compose, build, startup | Compose inventory and loopback checks passed. BuildKit built and tagged the recorded image. After site provisioning all nine runtime services became healthy. The DB and Redis published no host port. |
| Framework, custom app, migration | Restored the working synthetic snapshot into the clean project's separate database and migrated it. Bench listed Frappe 16.56.0, ERPNext 16.19.1 and aintrix_os 0.1.0. The AINTRIX module record, ERPNext dependency, smoke records, runtime pip integrity and MariaDB 11.8.9 query passed. No duplicate active Python distribution names were found. |
| Browser and session | Playwright verified valid and invalid sign-in, logout invalidation and a separate session expired by Frappe cleanup. The script loaded 182 asset responses across visits. Chrome DevTools and Playwright MCP reached the clean login page. |
| Private attachments, image, PDF | JPEG and PNG uploads preserved format and pixel dimensions, thumbnail generation passed, and guests received 403 for both attachments. Chromium and wkhtmltopdf each produced a one-page PDF with the expected text and embedded PNG. |
| Realtime, workers and scheduler | Socket.IO polling returned an upgrade offer and the browser opened a WebSocket. The queued AINTRIX read returned its synthetic marker. Bench showed two workers, and worker logs confirmed actual scheduled jobs completed. |
| Backup, separate restore and restart | A fresh clean-image backup included the database and both file archives. Restored and migrated a separate clean schema, verified its fixture, then restarted only the clean services. Both clean sites retained exact JPEG and PNG bytes, their file fixtures and installed apps. Queue, endpoint controls and old-stack pings passed after restart. |
| Navigation | Clean migration again skipped 22 legacy ERPNext sidebar fixture files and removed the old My Workspaces desktop icon. After the synthetic Desk boot setup, the Apps screen showed ERPNext and Framework, and Selling, Stock, Invoicing and Build rendered. Clicking Sales Order opened the expected generated route. The test owner could see a synthetic private workspace, while a separate restricted user and the Administrator did not see it in their workspace listings. AINTRIX's module exists and its smoke call ran. The foundation app has no standalone Desk tile. Broader route and customized-navigation coverage remains open. |
| Built-in MCP | The post-migration value was 1. Set the authoritative System Settings checkbox value to 0 on the clean site and verified 404 for guest and Administrator. The database value remained 0 on both clean schemas after restart, and the guest endpoint still returned 404. No OAuth clients or MCP credentials were created. |
| Static checks | Compose configuration checker, Ruff and Git whitespace checks passed. Git status also shows the repository files are untracked, so Git diff alone did not cover these additions. |

The primary synthetic snapshot predates ERPNext onboarding. To exercise Desk without installing company defaults or changing user navigation preferences, the trial marked setup complete using Frappe's setup helpers on the clean synthetic site after taking the recovery backup. This exercised generated navigation without certifying end-to-end onboarding or preservation of arbitrary customized navigation.

The initial Compose wait preceded site creation and therefore waited on the frontend healthcheck. The trial then provisioned the site before the health wait. Initial worker attempts failed on a DB grant bound to the backend IP. The isolated MariaDB site account was then scoped to the clean Docker network subnet without changing its schema privileges. When provisioning an equivalent project, use Bench's `--mariadb-user-host-login-scope` with the clean project's subnet-derived MariaDB host mask for new sites. Keep MariaDB unpublished. The fresh backup used plain `.tar` file archives. The first restore helper expected `.tgz` and was corrected. The restore command later logged an extraneous carriage return after its successful verification marker. Independent schema and byte verification after restart confirmed the restore.

The legacy `disable_mcp_server` site config key does not override `enable_mcp` at this Frappe tag. Check the persisted System Settings value after each restore or migration and fail the gate if the endpoint is available. Any later activation requires an authorized integration, narrow user and application permissions, and a separate security review. [Tagged Frappe setting tests](https://github.com/frappe/frappe/blob/v16.56.0/frappe/mcp/test_settings.py)

GitHub MCP verified the ERPNext version range. Context7 confirmed BuildKit cache mount behavior. Playwright MCP and Chrome DevTools inspected the isolated login, and local Playwright ran authenticated regressions. Trivy produced the image advisory evidence. No Codex Security scan was run for this image review.

**Technical regression status** The checks above passed on the tested synthetic paths after correction. Full promotion readiness remains open for independently reproducible build inputs, navigation alignment and wider route coverage. **Promotion NO-GO. Phase 1 BLOCKED.** The clean trial remains on loopback port 18082 and Phase 2 has not started.

A later [aligned candidate](phase-1-aligned-candidate.md) builds from this clean image and records version alignment, lifecycle hardening and additional advisory remediation.
