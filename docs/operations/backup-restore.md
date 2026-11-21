# Backup and isolated restore

## Retained development snapshots

### Verified non-destructive procedure — 21 November 2026

The installed hourly maintenance job `frappe.desk.page.backups.backups.delete_downloadable_backups` is a second temporary-directory cleanup path: it groups native backup sets and retains the configured count by latest ctime. Source `System Settings.backup_limit` is 3. Its path is also `private/backups`, not `.aintrix-retained-backups`. The existing scheduler/configuration was not changed. Required recovery points must live outside that temporary directory even if the on-demand wrapper is safe. Actual age-based and count-based installed functions were both tested against disposable fixtures, preserving separately copied recovery points.

Installed Frappe 16.56.0 `utils/backups.py:new_backup` calls `delete_temp_backups()` before generating a backup, even when an explicit output directory is supplied. Cleanup uses `cint(keep_backups_for_hours) or 23`, `backup_path` (default `private/backups`), and filesystem **ctime**, not a timestamp parsed from archive names. Zero does not disable rotation. Source and protected baseline have no overrides. Neither site's persistent retention configuration was changed.

`create_retained_lab_backup.py` now invokes the same native `BackupGenerator.get_backup` directly, avoiding the rotating convenience wrapper entirely. It verifies site/database identity and muted mail, copies any preexisting temporary artifacts into a unique directory, validates those copies before continuing, produces SQL/config/public/private archives, checks completeness, validates gzip CRC/TAR contents/JSON, and seals a SHA-256/size manifest. No deletion or overwrite operation is provided. Until an owner approves expiration rules, the explicit development policy is **retain all recovery points**. Native scheduled or manually invoked convenience backups can still rotate their temporary directory; it is never the recovery-point store.

Four surviving retained directories were verified in both the volume and external private storage: `pre-capacity-20261120`, historical recovery `20261120_133938_983673`, source `20261120_171223_622112` and source `20261120_173219_218944` (20 archive copies, including duplicated preserved temporary sets). Gzip/config/TAR validation passed and all file hashes/sizes matched. Private checksum manifests and `retention-verification-20261121.json` are outside Git. The removed older originals remain unavailable.

A fresh complete, sealed backup `aintrix-phase2-workflow.localhost-20261121_033825_044190` was generated with the no-cleanup path, copied to `%LOCALAPPDATA%/AINTRIX/phase2/retained-backups/` and verified there. Existing directories were not overwritten. Archive structural integrity does not replace a restore drill.

Use the private path, never a repository/OneDrive path:

```powershell
python infra/scripts/retained_backup_tool.py verify <private-snapshot-directory>
python infra/scripts/retained_backup_tool.py preserve <private-snapshot-directory> <new-private-copy-directory>
python infra/scripts/test_backup_retention.py
```

`seal` is available only for a previously unmanifested directory; it refuses an existing manifest. A damaged or changed source/copy fails verification and remains for investigation. No pruning command is implemented. Production retention periods, encryption/offsite policy and recovery objectives still require owner/security approval.

Five disposable fixture cases passed preservation across simulated rotation, corruption/missing-file detection, invalid gzip rejection, collision refusal and nested-path protection. `check_native_retention.py`, run under Bench, also called the actual installed cleanup function with its path restricted to a temporary fixture; the separate retained recovery point remained valid. No existing backup was deleted by those tests.

Use `infra/scripts/create_retained_lab_backup.py` from the Bench sites directory for ongoing lab snapshots. It verifies the disposable database, preserves preexisting temporary archives, and writes a unique snapshot directory under `.aintrix-retained-backups`, outside Frappe's temporary rotation path. Copy that directory to the private local lab directory outside Git/Docker as well. Do not commit configuration backups or SQL/file archives. `restore_capacity_calendar_lab.py` accepts only this retained root, refuses an existing destination, and restores/migrates a distinct unpublished database with muted mail and disabled scheduling.

**20 November preservation incident:** invoking native `bench backup --with-files` applied Frappe's default temporary-backup cleanup and removed older source archives before they were copied. Those original archive bytes are unavailable. The earlier restored `aintrix-person-capacity-recovery.localhost` database/files remained intact and were backed up anew into retained storage; this is a fresh archive of the restored checkpoint, not a byte-identical recovery of the original archives. The pre-capacity and post-capacity snapshots are now retained in both the persistent volume and the private Windows lab directory. The wrapper now copies temporary files before invoking the native backup function.

The capacity/calendar restore matched 33 table snapshots and 30 file hashes, with restored worker, auth, private download, browser and restart checks. Its temporary 18089 frontend was stopped. See [capacity migration/recovery contract](../engineering/capacity-corrections-calendars.md). Do not run old calculation code against correction-bearing data; use a separate pre-migration rollback site.

Use a Linux-container engine at the pinned baseline. Run a synthetic restore drill against the development site only. The separate name uses a different DB and is outside the fixed frontend route. Record elapsed time between starting the recovery and successful verification, alongside artifact sizes and any errors.

```sh
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix.localhost execute aintrix_os.smoke.seed
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix.localhost backup --with-files --compress
docker compose -f infra/docker/compose.yaml exec backend ls -l sites/aintrix.localhost/private/backups
```

Select the matching database, public files, private files and site configuration artifacts from the backup output. Copy the complete backup set with `docker compose -f infra/docker/compose.yaml cp backend:/home/frappe/frappe-bench/sites/aintrix.localhost/private/backups/. <private-backup-directory>`. Use a restricted directory outside OneDrive. Site configuration contains secrets and must be protected alongside the backups.

Create a fresh disposable site, then restore the source snapshot into that site. Bench prompts for the local database root password when needed. Substitute the actual filenames reported by the backup command and use absolute container paths.

```sh
docker compose -f infra/docker/compose.yaml exec backend bench new-site aintrix-restore.localhost --db-host db --mariadb-user-host-login-scope '%'
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix-restore.localhost restore /home/frappe/frappe-bench/sites/aintrix.localhost/private/backups/<timestamp>-database.sql.gz --with-public-files /home/frappe/frappe-bench/sites/aintrix.localhost/private/backups/<timestamp>-files.tgz --with-private-files /home/frappe/frappe-bench/sites/aintrix.localhost/private/backups/<timestamp>-private-files.tgz
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix-restore.localhost disable-scheduler
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix-restore.localhost migrate
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix-restore.localhost list-apps
docker compose -f infra/docker/compose.yaml exec backend bench --site aintrix-restore.localhost execute aintrix_os.smoke.verify
```

Verify the app list, both File records and the exact bytes of the public and private fixtures. For recovery involving encrypted Frappe fields, securely recover the source encryption key into the target while retaining the target DB connection and site identity. The synthetic drill does not exercise encrypted fields. If restore fails, preserve the source and inspect backup completeness, compatible versions and disposable-site logs. After capturing evidence, check the name and use `bench drop-site aintrix-restore.localhost` from the backend with confirmation.

The 15 November 2026 local drill restored the synthetic database and both file archives, migrated the target, and verified both fixture records and file contents in 111.1 seconds. The disposable site was retained with its scheduler disabled.

For the [aligned candidate](../engineering/phase-1-aligned-candidate.md), create the recovery site on a dedicated schema using the isolated Compose network scope. Use actual filenames from Bench backup output because file archives may be plain TAR. Compare records and exact file bytes after restoring under the tested image.

The [Phase 1 security candidate](../engineering/phase-1-security-candidate.md) uses an independent rollback checkpoint and an unpublished recovery site. Rollback stops only the security project. Use the matching pre-change image and backup in separate recovery and keep the previous renderer off any promoted endpoint.

## Expanded synthetic lab recovery drill

The `20261117_114921` backup of `aintrix-phase2-workflow.localhost` was restored into `aintrix-expanded-recovery.localhost` using Bench with both file archives. The destination kept its own database identity and credential. Mail was muted, automatic scheduling disabled, and MCP remained disabled. Encrypted fields were outside this drill.

`infra/scripts/check_expanded_recovery.py` compares the source and target immediately after restoration, before new source writes or unrelated migrations. It verifies 29 custom and native table snapshots, 19 file hashes, configuration invariants, and a read over the short worker queue. Two native rows differed only in their unused top-level `idx` after migration. The comparison preserves child table ordering. `infra/scripts/check_expanded_recovery_desk.cjs` verifies restored authentication, record routes, private revision download and hash, authorization and logout through a temporary frontend pinned to the target at loopback port 18089. Run it with the same private credential directory and Playwright setup as the active lab. Retain the destination DB and volumes as recovery evidence.
