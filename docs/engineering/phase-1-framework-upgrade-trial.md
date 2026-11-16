# Phase 1 isolated framework upgrade trial

## Scope and baseline

The trial started on 15 November 2026. The working stack at `127.0.0.1:18080` remained on image `sha256:e93055ec78e3ac362748f06c4f826690ad544141e5ff3562dec240948ea67306`. Docker Engine was available, the working site returned `pong`, and the host reported about 19.8 GiB free on C:. The synthetic four-file backup set at `%LOCALAPPDATA%/AINTRIX/dev/backups/final-triage-20261115164907` passed SQL gzip and file archive readability checks.

[Trial Compose overlay](../../infra/docker/compose.framework-trial.yaml) selects project `aintrix-framework-trial`, hostname `aintrix-trial.localhost` and loopback port 18081. Resolved volumes and the live DB/Redis services have the trial prefix. The trial DB root and Administrator secret are independent files under `%LOCALAPPDATA%/AINTRIX/trial`. DB and Redis keep the existing official image digests with separate runtime storage. Browser and restore probes use synthetic records only.

## Candidate build

[Candidate Dockerfile](../../infra/docker/Dockerfile.framework-trial) uses the verified baseline under local tag `aintrix-local/erpnext:phase1-trial-base`, replaces Frappe with official tag v16.56.0 at commit `49789a1711d4dde2be9c6888efe35651465f4b64`, resolves Python dependencies normally, installs the Frappe Yarn lock with `--frozen-lockfile`, and compiles the Frappe and ERPNext assets. No upstream core source was modified. The full resolved Python inventory is saved as `framework-trial-pip-freeze.txt` in the external trial directory. Exact reproduction of the Python resolver result should reuse the captured inventory.

| Package | Verified trial version |
| --- | --- |
| Frappe | 16.56.0 |
| ERPNext | 16.19.1 |
| AINTRIX app | 0.1.0 |
| Bench | 5.31.1 |
| uv | 0.13.5 |
| Python | 3.14.2 from verified base |
| Pillow | 13.0.0 |
| PyJWT | 2.15.1 |
| Candidate image | `sha256:2518fd6700b94052d24666147b71f42e3ff03d83da8f34414dffa4f24ff50107` |

Tagged ERPNext declares Frappe `>=16.0.0,<17.0.0` in Bench metadata. Tagged Frappe declares Python 3.14, Pillow 13.0.x and PyJWT 2.15.x. Frappe's release notes also identify renderer configuration changes, making both PDF engines explicit test targets. These are compatibility inputs. Live `pip check`, imports and the asset build passed. Yarn reported peer-dependency and outdated Browserslist warnings; bundle and translation generation completed. [ERPNext metadata](https://github.com/frappe/erpnext/blob/v16.19.1/pyproject.toml) · [Frappe metadata](https://github.com/frappe/frappe/blob/v16.56.0/pyproject.toml) · [Frappe release notes](https://github.com/frappe/frappe/releases/tag/v16.56.0)

### Build and isolation commands

```powershell
docker image tag sha256:e93055ec78e3ac362748f06c4f826690ad544141e5ff3562dec240948ea67306 aintrix-local/erpnext:phase1-trial-base
$env:AINTRIX_TRIAL_DB_SECRET_FILE = "$env:LOCALAPPDATA/AINTRIX/trial/db-root"
$env:AINTRIX_DB_SECRET_FILE = $env:AINTRIX_TRIAL_DB_SECRET_FILE
python infra/scripts/init_secrets.py
$cf = @('-f','infra/docker/compose.yaml','-f','infra/docker/compose.framework-trial.yaml')
docker compose @cf config --format json | python infra/scripts/check_config.py
docker compose @cf build configurator
docker compose @cf up -d --no-build
```

Use a separate shell for the working project and keep trial secrets private. The trial uses the restore procedure with the trial Compose files and hostname. Copy only the database and file archives into the trial backend; let Bench create trial-specific connection settings. Rotate the trial Administrator credential after restoring the snapshot and keep the source untouched. [Backup and restore](../operations/backup-restore.md)

## Exact-image security comparison

Trivy 0.76.2 scanned the exact candidate digest unfiltered, using the same cached vulnerability databases as the comparison baseline. The raw JSON, CycloneDX SBOM and comparison JSON are in `%LOCALAPPDATA%/AINTRIX/dev/security-audit/framework-trial-*`.

| Application image metric | Working image | Trial image |
| --- | ---: | ---: |
| Critical matches / distinct IDs | 17 / 17 | 93 / 11 |
| High matches / distinct IDs | 1,015 / 534 | 1,921 / 460 |
| Distinct CVEs across all severities | 1,291 | 1,148 |

The candidate cleared the four outstanding Pillow IDs, the separate Pillow Ghostscript ID and CVE-2026-102268 (PyJWT) from its scan. No new Critical or High package/advisory pairs appeared when deduplicated by severity, package and advisory. Raw matches increased because the build retained Yarn cache copies of esbuild for 20 platform targets (80 Critical and 940 High repeated matches) and additional Node package copies. The installed Linux esbuild remains affected in both images. Preserve unsuppressed counts. Before promotion, build the same candidate without carrying build/download caches into its final filesystem, then rescan and retest that resulting digest.

Remaining candidate Critical matches group into GLib, libxml2, SQLite, MiniZip, Node loader-utils/shell-quote/tar and esbuild Go stdlib. Chromium and serious document-facing High findings still require review. The trial MariaDB image is unchanged with the gosu TLS assessment still pending independent confirmation. On the working image, Pillow/PyJWT and the separate Ghostscript and MiniZip dispositions remain governed by the existing matrix. [Critical matrix](../security/phase-1-critical-advisory-matrix.md) · [Security decision](../security/phase-1-security-decision.md)

## Source snapshot migration and application

Bench created the separate trial site, restored the baseline synthetic database and both file archives, replaced the trial Administrator credential, migrated the restored schema, enabled its scheduler and verified the three installed apps and fixture integrity. The sequence completed in **169.8 seconds**. The working site was untouched. The detailed redacted output is `%LOCALAPPDATA%/AINTRIX/trial/trial-migration.log`.

Migration converted workspace structures and reported 22 legacy ERPNext sidebar fixture files that are no longer imported and fall back to generated navigation. It also reported orphaned Role Replication and Changelog Feed DocTypes and removed the legacy My Workspaces desktop icon. The migration enabled Frappe's built-in MCP setting. That setting was disabled and verified on the trial site only. No OAuth clients or enabled social login providers were present. Navigation compatibility and an explicit post-migration MCP setting check are promotion prerequisites.

Bench reported two workers online and a synthetic job succeeded. The trial queried MariaDB 11.8.9 and verified the trial container served only loopback port 18081. Playwright and Chrome DevTools reached the trial login page; DevTools found no warning or error messages. The first browser script used the old login-button selector and timed out. After switching to the candidate's visible Continue button, Administrator authentication, 46 Desk assets, invalid credential rejection and logout passed. The browser API uploaded valid synthetic JPEG and PNG files as private attachments. Metadata and image dimensions matched, the authenticated client could read both, and guests received HTTP 403.

## Recovery and restart verification

Trial authentication expired a synthetic session through Frappe's session cleanup and rejected its old cookie. PyJWT accepted a valid synthetic token and rejected a wrong signing key and an expired token. Pillow accepted the synthetic JPEG and PNG, generated thumbnails and rejected invalid image bytes. Both wkhtmltopdf and Chromium generated one-page PDFs containing the uploaded PNG and expected text.

Bench backed up the migrated trial site after the uploads and restored the database and file archives into a second site, `aintrix-trial-restore.localhost`, with a separate schema. After restarting only the trial services, Compose reported healthy services. Both trial sites retained the fixture records and exact JPEG and PNG bytes. The AINTRIX ERPNext dependency and disabled trial MCP setting were verified, the trial worker probe succeeded, and both loopback endpoints returned pong. The working backend still used its original image digest. Recovery evidence is in `%LOCALAPPDATA%/AINTRIX/trial/trial-recovery.log`.

## Decision

**PASS for the tested synthetic compatibility and recovery scope. NO-GO for promotion. Phase 1 remains BLOCKED.** Verify a cache-clean candidate digest with the same unfiltered scans and regressions, review the sidebar migration, enforce and verify the MCP setting, and obtain the outstanding independent security dispositions and authorized promotion decision. The trial remains on loopback port 18081.

Before an authorized promotion, retain the working digest and take a fresh database and public/private files backup. If rollback is required, restore that pre-upgrade backup with the working digest in a separate recovery environment and verify it before switching traffic. Keep the migrated database separate from the old image.

The subsequent [clean runtime trial](phase-1-clean-image-trial.md) replaces the previous candidate for promotion evaluation. The first trial remains available as the comparison environment.

The follow-up [aligned candidate](phase-1-aligned-candidate.md) evaluates current ERPNext module sidebars on a separate project.
