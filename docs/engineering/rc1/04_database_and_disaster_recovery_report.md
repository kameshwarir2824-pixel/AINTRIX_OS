# Report 4: Database & Disaster Recovery Report

**Document Reference:** `docs/engineering/rc1/04_database_and_disaster_recovery_report.md`  
**Backup Script:** `create_retained_lab_backup.py`  
**Restore Script:** [`infra/scripts/restore_capacity_calendar_lab.py`](file:///c:/Users/ashok/OneDrive/Desktop/AINTRIX_OS/infra/scripts/restore_capacity_calendar_lab.py)  
**Database Snapshot Script:** [`infra/scripts/check_expanded_recovery.py`](file:///c:/Users/ashok/OneDrive/Desktop/AINTRIX_OS/infra/scripts/check_expanded_recovery.py)  
**Restored Browser Verification Script:** [`infra/scripts/check_expanded_recovery_desk.cjs`](file:///c:/Users/ashok/OneDrive/Desktop/AINTRIX_OS/infra/scripts/check_expanded_recovery_desk.cjs)  
**Verification Date:** 23 November 2026  

---

## 1. Executive Summary & Disaster Recovery Mandate

In enterprise software engineering, backup validation is incomplete without an end-to-end recovery test into an isolated, running environment.

This audit executed:
1. **Fresh Backup Generation:** Generated a sealed, immutable retained backup of the active disposable development site (`aintrix-phase2-workflow.localhost`).
2. **Cryptographic Manifest Verification:** Verified all 8 backup files against their SHA-256 integrity digests in `backup-manifest.json`.
3. **Isolated Restoration:** Restored the backup into a new, distinct database instance and site name (`aintrix-rc1-recovery.localhost`), verifying complete database name isolation, distinct credentials, muted emails, and disabled scheduler.
4. **Data & File Parity:** Verified that 100% of the 42 tables and 81 public/private files matched bit-for-bit between source and restored site.
5. **Live Application Verification:** Spun up an isolated Nginx routing proxy (`http://127.0.0.1:18089`) and ran full Playwright browser tests against the restored site.
6. **Protected Baseline Invariant:** Verified that the Phase 2 Protected Baseline (`http://127.0.0.1:18087`, site `aintrix-phase2.localhost`, database `_5954e2c28d37575a`) remained 100% untouched.

---

## 2. Sealed Backup Inventory & Manifest

- **Retained Backup Directory:** `.aintrix-retained-backups/aintrix-phase2-workflow.localhost-20261123_163702_438625`
- **Format:** 1 (Retained Lab Backup, permanent retention)
- **Manifest Timestamp:** `2026-11-23T16:37:06.762740+00:00`
- **Backup Files & Hashes:**
  1. `20261123_220702-aintrix-phase2-workflow_localhost-database.sql.gz` (1,295,043 bytes)  
     SHA-256: `d8f740f79869ea8e1234243ca8fe553a3db734fd3d2e4d40cddb929fb95b531f`
  2. `20261123_220702-aintrix-phase2-workflow_localhost-files.tar` (10,240 bytes)  
     SHA-256: `40e309f3a0e91f7e9b8195c0b061bb300c4333495b90581b0e444ec7a27d49bb`
  3. `20261123_220702-aintrix-phase2-workflow_localhost-private-files.tar` (2,201,600 bytes)  
     SHA-256: `0acaa6d31798b14986d8d366baccbc56233236d565c8e34b03079b5c24b20869`
  4. `20261123_220702-aintrix-phase2-workflow_localhost-site_config_backup.json` (346 bytes)  
     SHA-256: `d2334d4c5cec0cdc2824b156dd8e49b182444a51a813425090b5c60f033a546d`
  5. `preexisting-temporary-backups/...` (4 additional preserved historical archives)

---

## 3. Isolated Site Restoration & Validation

- **Target Recovery Site:** `aintrix-rc1-recovery.localhost`
- **Database Isolation Verification:**
  - `aintrix-phase2-workflow.localhost`: DB `_2ff437ba6a1d1e32`
  - `aintrix-rc1-recovery.localhost`: DB `_7293a52c08b688c3`
  - `aintrix-phase2.localhost` (Baseline): DB `_5954e2c28d37575a`
  - All 3 databases have completely distinct names and separate randomly generated passwords.
- **Safety Flags:**
  - `mute_emails`: `1` (Verified: zero outbound email transmission)
  - `pause_scheduler`: `1` (Verified: zero background jobs triggered)
  - `enable_mcp`: `0` (Verified: Frappe MCP tool server disabled)

---

## 4. Empirical Data & File Parity Results

Executing `check_expanded_recovery.py`:
- **Table Snapshot Parity:** **42 / 42 tables matched exactly** (Record count and SHA-256 row data hash identical).
- **File Asset Parity:** **81 / 81 files matched exactly** (Public and private files matched SHA-256 digests).
- **Output:** `PASS 42 table snapshots, 81 file hashes, separate configuration and restored worker read`.

Executing `check_expanded_recovery_desk.cjs` via Playwright on `http://127.0.0.1:18089`:
- Logged in as Administrator on restored site.
- Verified site boot name: `aintrix-rc1-recovery.localhost`.
- Evaluated 10 distinct module records:
  - `Aintrix Agreement Revision` (Private file SHA-256 matches, form renders, hash visible)
  - `Aintrix Goal Measurement`
  - `Opportunity`
  - `Aintrix Funding Request`
  - `Aintrix Meeting Record`
  - `Aintrix Summary Audit`
  - `Aintrix Working Calendar` (7 non-zero working days populated)
  - `Aintrix Capacity Allocation`
  - `Aintrix Continuity Record`
  - `Aintrix Financial Import` (Unposted staging state preserved, private source file SHA-256 matches)
- Tested negative authorization: Restricted user and Guest denied access (403) to private files and APIs.
- Tested CSRF logout.
- **Output:** `PASS restored Desk, 10 module records, private revision integrity, authorization and logout`.

**Disaster Recovery Verdict:** **100% PASS — Empirical Recovery Verified.**
