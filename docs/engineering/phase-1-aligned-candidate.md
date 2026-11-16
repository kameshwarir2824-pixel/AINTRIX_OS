# Phase 1 aligned candidate evidence

This trial evaluates Frappe 16.56.0 and ERPNext 16.55.0 on synthetic data only. The ERPNext release's manifest explicitly requires Frappe 16.55.0 or later within v16. The verified revisions are Frappe `49789a1711d4dde2be9c6888efe35651465f4b64` and ERPNext `8e10a348daaa93853de8c36dc55ec789a440c219`. The previous clean image provides Python 3.14.2, Node 24.12.0, Bench 5.31.1, uv 0.13.5, Pillow 13.0.0 and PyJWT 2.15.1. MariaDB and Redis remain on the digest-pinned services in the parent Compose file. [ERPNext tagged metadata](https://github.com/frappe/erpnext/blob/v16.55.0/pyproject.toml) · [Frappe navigation migration](https://docs.frappe.io/framework/user/en/desk/navigation/migrating-to-the-new-navigation)

## Build and operation

Verify the local clean base ID is `sha256:fe7e52f80b4f94917e484ddb7ca965fbe0809804edc8958763c0983d1f2b12f2` before building. The aligned Dockerfile pins introduced Python inputs, keeps Yarn and npm caches in BuildKit, and uses frozen locks for ERPNext and its banking UI. The banking lock patch stays within the existing semver ranges. The npm tarball is independently integrity-checked before the update and the image build verifies both npm and npm's bundled tar versions. Python, Node, PDF and maintenance tooling remain available.

```powershell
docker image inspect aintrix-local/erpnext:frappe-16.56.0-clean --format '{{.Id}}'
docker build -t aintrix-local/erpnext:phase1-patched -f infra/docker/Dockerfile.phase1-aligned .
docker build -t aintrix-local/erpnext:phase1-evaluation -f infra/docker/Dockerfile.phase1-policy .
$env:AINTRIX_ALIGNED_DB_SECRET_FILE = "$env:LOCALAPPDATA/AINTRIX/aligned/db-root"
$env:AINTRIX_DB_SECRET_FILE = $env:AINTRIX_ALIGNED_DB_SECRET_FILE
python infra/scripts/init_secrets.py
$cf = @('-f','infra/docker/compose.yaml','-f','infra/docker/compose.phase1-aligned.yaml')
docker compose @cf config --format json | python infra/scripts/check_config.py
docker compose @cf up -d --no-build
# Provision the isolated site before waiting for frontend health.
docker compose @cf stop
```

Use only the aligned project and `aintrix-aligned.localhost` with loopback port 18083. Determine the candidate's own Docker IPv4 subnet with `docker network inspect aintrix-phase1-aligned_default`. Translate it into MariaDB's network/netmask form, then pass it to Bench new-site using `--mariadb-user-host-login-scope`. This keeps the site account's host constraint stable through service replacement. Use private password input and keep DB and Redis unpublished. Restore a verified synthetic snapshot using the runbook. Verify the database account is scoped to the candidate network after restoration. [Backup and restore](../operations/backup-restore.md)

## MCP policy

The AINTRIX app's `after_install` and `after_migrate` lifecycle hooks call `disable_builtin_mcp`. The hook uses Frappe's supported singleton field update only when MCP is enabled, and skips framework versions without the field. A whole-record save was rejected by a restored pre-onboarding snapshot because unrelated mandatory language and time-zone fields were unset. The field-scoped update cleared MCP without adding setup data. AINTRIX sites install this app as part of provisioning. Withhold web access while provisioning or migrating the trial and verify the persisted checkbox and endpoint before reopening it. The Frappe site's MCP endpoint is separate from Codex's tools. [Frappe lifecycle hooks](https://docs.frappe.io/framework/user/en/python-api/hooks)

## Rollback and approval

The original working stack and earlier trials keep their own published ports and volumes. For rollback, use the relevant pre-upgrade image and verified database/file checkpoint in a fresh isolated project. Validate the restored records, attachment bytes and HTTP endpoint before any authorized switch. The Phase 1 gate still requires independent Critical dispositions and authorized digest-specific, time-limited decisions on residual applicable risks. A candidate trial does not authorize promotion.

## Exact evaluation image and regression evidence

The evaluation image is `sha256:9abf6a3f8618840d01dcc13ab6d0cee694b520f398cb768f315b3180b5e0c2d7`. A final policy-only layer applies the migration fix without changing the dependency layer. The build provenance attestation and local build logs record the resolved base and resulting image. Full Trivy JSON, CycloneDX SBOM and advisory comparisons are under `%LOCALAPPDATA%/AINTRIX/dev/security-audit`. Runtime, migration, browser, recovery and build logs are under `%LOCALAPPDATA%/AINTRIX/aligned`.

| Image | Raw Critical | Distinct Critical | Raw High | Distinct High |
| --- | ---: | ---: | ---: | ---: |
| Working | 17 | 17 | 1,015 | 534 |
| Previous clean | 11 | 11 | 941 | 460 |
| First aligned | 11 | 11 | 963 | 472 |
| Evaluation | 9 | 9 | 921 | 446 |

Same-feed exact-digest Trivy 0.76.2 comparison found zero new High or Critical advisory/package pairs versus the previous clean image. CVE-2026-59873 and CVE-2026-9277 cleared in addition to the earlier Pillow and PyJWT fixes. CVE-2026-102422 appeared in the intermediate shell-quote 1.8.4 build and cleared in the evaluation build. The 12 new banking UI High findings from the first aligned scan cleared. The unchanged MariaDB and Redis images retain previously recorded counts of 1 Critical and 25 High, and 0 Critical and High, respectively. [Critical dispositions](../security/phase-1-critical-advisory-matrix.md) · [Residual risks](../security/phase-1-residual-risk-register.md)

The evaluation digest passed Compose validation and startup, database and background-worker access after app-container recreation, migration, and the AINTRIX app dependency and file-fixture checks. After the deliberate migration test seeded an enabled setting with the isolated frontend stopped, the field-scoped hook cleared MCP. Playwright verified ordinary login, rejected invalid login, invalidated logout, denied the aged session cookie, recorded an authenticated realtime WebSocket, checked 404 on guest and authenticated MCP requests, and verified guest denial and exact JPEG/PNG dimensions. Both Chromium and wkhtmltopdf rendered a page with text and a synthetic PNG. Playwright MCP and Chrome DevTools checked the isolated login during the implementation. Local Playwright ran the exact-image authenticated tests.

ERPNext 16.55.0 supplied 12 curated current-format Sidebar fixtures and its Dock. The final database included 25 current Sidebars, two Docks and 32 archived Workspace Sidebars. Checked 414 link IDs across current Sidebar records. Two obsolete IDs were detected and hidden using the site-wide customization API without deleting archive entries or changing individual user preferences. Use `Get-Content infra/scripts/repair_aligned_navigation.py -Raw | docker compose @cf exec -T backend env/bin/python -` to reapply idempotently on the isolated aligned site. The administrator browser visited all 23 modules with visible links, and a sampled Sales Order sidebar link resolved. A synthetic workspace owner saw the private workspace. A separate restricted user could neither list it nor read its document or the Administrator's private PNG through server permissions. AINTRIX's backend module and hooks were verified. The foundation app supplies no separate Desk tile or business UI.

### Independent rebuild, restore and status

A second clean build ran with `--no-cache` from a separately staged context and produced evaluation rebuild `sha256:24d06f1a4721ef5c7b170638a8fd9d78ac12c2b2c438505c11af5cc415a5c0e0`. The main and rebuild end-to-end image IDs differ. The image creation times differ and 12 CSS output paths carry build-specific source-map references. The Python inventories, policy module and three lock hashes matched. All 56 logical asset hashes matched after removing the generated CSS source-map annotation, and the ERPNext banking index also matched. Both image imports and pip dependency checks passed. Both SBOMs contained the same 2,632 component records by type, package, version and package URL. This establishes dependency and functional build reproducibility at the checked scope, with bit-identical OCI output unverified.

The evaluation digest's backup was restored into a separate unpublished site and schema using the database and both TAR archives. Bench migrated it and the backend returned pong for its site host. After aligned application services restarted, Compose reported healthy services. Both schemas retained the fixture records, exact uploaded JPEG and PNG hashes, installed apps and disabled MCP. The worker returned its fixture marker again and the endpoint returned 404. The initial administrator report-link test tried to click a link in a collapsed group. Retesting the actual Balance Sheet target from the sidebar succeeded, and the AINTRIX Module Def route rendered. The restricted authenticated user received HTTP 403 on direct Workspace and private file requests. A separate unexposed synthetic restore verified that forced reinstallation of the existing AINTRIX app ran the install hook and cleared a seeded MCP setting. Scheduler logs recorded completed jobs. The unfiltered scan is based on the actual evaluation digest.

GitHub MCP checked release metadata, Context7 checked the hook API, and the Playwright and Chrome DevTools MCPs inspected the local login. Codex Security's Daybreak access check returned not granted and no Codex Security scan ran. The runtime scan used Trivy. Ruff, Compose validation and Git whitespace checks passed. The repository includes untracked files, so Ruff and direct checks supplement Git diff for this work.

**Engineering PASS for isolated synthetic-data evaluation. Security review BLOCKED pending independent dispositions and any authorized, time-bounded deferrals. Promotion NO-GO. Phase 1 BLOCKED.** The original working stack and both earlier trials answered live pings on their original image IDs after the evaluation restart. Phase 2 was not started.
