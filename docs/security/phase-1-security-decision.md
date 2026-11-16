# Phase 1 security decision

**Recommendation: BLOCKED for local-development acceptance.** ADR-0001 still permits local evaluation within its existing scope. There is no authorized exception, and Phase 2 has not started.

## Outstanding decisions

Each CVE listed below has an individual package/version row in the [Critical advisory matrix](phase-1-critical-advisory-matrix.md). Review ownership is proposed. The engineering evidence and any authorized acceptance are separate records.

| Exact advisory | Component | Why the gate is open | Required action | Proposed owner / reviewer |
| --- | --- | --- | --- | --- |
| CVE-2026-112393, CVE-2026-112398, CVE-2026-112403, CVE-2026-96639 | Pillow TIFF, FlashPix, JPEG and multi-frame processing | Frappe has a whitelisted image optimization path into Pillow. Exact vulnerable format/operation reachability varies by advisory. The fixed major version is outside the pinned constraint. | Validate a supported Frappe release or backport with synthetic image and PDF tests. If no compatible fix is available, document permitted inputs and seek an explicit local-only decision for each applicable finding. | ERPNext owner + independent security reviewer |
| CVE-2026-102268 | PyJWT | The examined verifier and current settings lack the advisory's mixed-algorithm prerequisite. Other installed app verification callers and future OAuth configuration need review. | Independently verify all signing-verification callers and record current-scope applicability. Use a compatible upstream fix before enabling an affected verification mode. | Identity owner + security reviewer |
| CVE-2026-58016, CVE-2026-6653, CVE-2025-7458 | GLib, libxml2, SQLite | Debian Bookworm findings remain open. Reachability requires an affected D-Bus/XML parser or execution of untrusted SQLite SQL, respectively. No compatible Bookworm fix has been established. | Trace actual renderer/parser and SQLite callers. Validate a supported base refresh for applicable findings or route residual exposure to an authorized risk owner. | DevOps + ERPNext + security |
| CVE-2022-37601, CVE-2026-9277, CVE-2026-59873 | Node loader-utils, shell-quote, tar | Build assets share the image with realtime code. No request-to-affected-call path verified. | Trace installed package consumers from realtime, build and worker entry points. Validate the upstream lockfile/toolchain change or obtain technical nonapplicability review. | Frontend build/DevOps + security |
| CVE-2023-24538, CVE-2023-24540, CVE-2024-24790, CVE-2025-68121 (app) | esbuild Go runtime | HTML template markers were absent, but netip and some TLS markers are present. Symbol evidence alone does not settle the conditions for use. | Review the binary and build execution paths. Verify a supported esbuild refresh or substantiate a per-advisory disposition. | DevOps + security |
| CVE-2023-45853, CVE-2026-112900, CVE-2025-68121 (MariaDB) | Bookworm zlib MiniZip, Pillow/Ghostscript, MariaDB gosu | Scoped nonapplicability evidence exists and the matches remain visible. No independent reviewer has signed off. | Confirm exact image/binary scope, evidence and triggers for reassessment. The MariaDB TLS review must distinguish gosu from app esbuild. | Independent security reviewer + DB owner for gosu |

The [High backlog](phase-1-residual-risk-register.md) identifies remaining runtime-facing review and tool-only candidates. Technical fixes, compatibility tests and applicability confirmation remain with engineering/security. If an applicable risk remains, an authorized risk owner must record the advisory and digest, exposure, controls, scope, reviewer and expiration before acceptance. No blanket exception is requested.

A change to internet exposure, actual business data, additional users, OAuth settings, trust or network policy, renderer capabilities or the pinned images requires reassessment. Local-only evaluation does not establish production approval.

## Proposed review deadline and scope

The current application digest is `sha256:e93055ec78e3ac362748f06c4f826690ad544141e5ff3562dec240948ea67306`. MariaDB retains `sha256:d36f18d65a0459510b8b0f643b226a6d299e3206486e2b64ff20754a6d291707`. Reassess each open advisory by **15 December 2026**, or earlier if its component, image or exposure changes. This date is a proposal for the named reviewers.

The table's unresolved and pending nonapplicability rows block acceptance. The local controls verified on the application digest are loopback publication, unpublished database and cache ports, non-root application execution and no-new-privileges. The controls leave local uploads, parser execution and application-account access in scope. There is no enforced Pillow feature isolation. Any deferral needs a per-advisory local-only decision on the exact digest, approved by the assigned authorized risk owner with input restrictions, expiry and re-review triggers. Production requires a separate assessment.

The uv advisory is fixed on the new digest. Independent review is still required for MiniZip, Ghostscript and the MariaDB gosu startup assessment. Remaining serious High exposures, including Chromium and Pillow document/image processing, use the same scope and deadline. [Critical advisory matrix](phase-1-critical-advisory-matrix.md) · [High backlog](phase-1-residual-risk-register.md)

## Framework trial promotion gate

**Do not promote the tested digest.** The requested Frappe/ERPNext pair built and migrated an isolated synthetic snapshot, and the candidate scan cleared the tracked Pillow/PyJWT advisories. The image retains Yarn cache copies, and 22 ERPNext sidebar fixtures require compatibility review. Frappe's migration also enabled its MCP setting on the trial site, where it was explicitly disabled. Verify intended MCP configuration and navigation behavior before any approved promotion.

DevOps should rebuild without shipping build caches, rescan the exact result and rerun isolated migration and recovery against a current synthetic snapshot. ERPNext owners should verify curated sidebar conversion or an officially paired ERPNext update. Security review remains open for GLib, libxml2, SQLite, Node/esbuild, Chromium and the other serious High findings. Independent confirmation is still required for MiniZip, working-image Ghostscript and MariaDB gosu. Request explicit promotion authorization only after the candidate evidence and recovery checkpoint are reviewed. [Framework trial](../engineering/phase-1-framework-upgrade-trial.md)

## Clean runtime candidate decision

**NO-GO.** The clean image removes scanner duplication without changing the installed Critical and High advisory pairs relative to the first framework trial. Acceptance still requires independently reviewed dispositions and authorized digest-specific, time-bounded risk approvals where applicable. Consult the [clean candidate evidence](../engineering/phase-1-clean-image-trial.md) for the technical status and promotion prerequisites.

## 16 November 2026 aligned evaluation

**Security review BLOCKED. Promotion NO-GO.** The nine remaining application Critical advisories and separate MariaDB gosu Critical match have explicit dispositions and assigned decision roles in the matrix. Independent reviewers have yet to approve any assessment. Chromium and serious document/authentication High dispositions and the MariaDB High review remain open. If a deferral is necessary, request advisory-specific, time-bounded approval for the exact tested image and synthetic local scope. No blanket exception or promotion authorization exists. [Aligned evidence](../engineering/phase-1-aligned-candidate.md)

## 16 November 2026 technical acceptance review

**Security BLOCKED. Promotion NO-GO.** Review applies to application image `sha256:9abf6a3f8618840d01dcc13ab6d0cee694b520f398cb768f315b3180b5e0c2d7` and MariaDB image `sha256:d36f18d65a0459510b8b0f643b226a6d299e3206486e2b64ff20754a6d291707`. This records technical conclusions. Authorized risk acceptance remains pending.

| Assessment | Technical decision | Scope and reopening trigger |
| --- | --- | --- |
| CVE-2023-45853, zlib MiniZip | Confirm nonapplicability for the flagged Bookworm zlib binary. Debian documents that this package does not build contrib MiniZip. The separately installed libminizip1 is 1.1-8+deb12u1, the Debian-fixed Bookworm version. | Recheck on digest/package change or addition of another bundled MiniZip implementation. |
| CVE-2025-68121, MariaDB gosu | Confirm scoped startup-path nonapplicability. The live image matches the scan digest. The live and preserved gosu binaries share SHA-256 `52c8749d0142edd234e9d6bd5237dff2d81e71f43537e2f4f66f75dd4b243dd0`. gosu 1.19 was built with Go 1.24.6. The entrypoint uses it to switch to mysql, and the preserved binary lacks the inspected Go TLS connection, configuration, and client handshake markers. The advisory requires TLS session resumption. | Recheck on binary, image or invocation change. Keep the scan row. This conclusion covers neither app esbuild nor the 25 MariaDB High IDs. |
| CVE-2026-112900 and CVE-2026-102268 | No exception needed for the evaluation digest. The tracked Ghostscript-dependent Pillow and PyJWT findings cleared on the upgraded libraries. | Historical working-image assessments retain their separate scope and status. |
| Other scanner matches | Nonapplicability remains unproven. | Follow the dispositions in the Critical matrix and actions below. |

[Debian MiniZip tracker](https://security-tracker.debian.org/tracker/CVE-2023-45853) · [Go TLS advisory](https://pkg.go.dev/vuln/GO-2026-4337)

Before controlled promotion, validate a supported Chromium update that covers the applicable renderer advisories and rerun PDF and document regressions. If no compatible update exists, demonstrate an enforceable local rendering boundary before proposing any advisory-specific deferral. Prioritize CVE-2026-121035 because Debian still lists installed Chromium 156.0.8078.79-1~deb12u1 as vulnerable, and Chromium rates it Critical although the retained Trivy rows are High. Review CVE-2026-121032 and CVE-2026-121034 separately against headless feature and platform scope. The live PDF renderer establishes component exposure, while individual vulnerable code-path reachability still needs evidence. [Debian Chromium tracker for CVE-2026-121035](https://security-tracker.debian.org/tracker/CVE-2026-121035)

For GLib CVE-2026-58016, libxml2 CVE-2026-6653 and SQLite CVE-2025-7458, trace the affected features from the enabled services and renderers. Patch via a supported base if an applicable path exists, or document enforced isolation and obtain advisory-specific acceptance. For loader-utils CVE-2022-37601 and the four app esbuild IDs in the matrix, verify tooling is isolated from request and worker inputs or replace it through a supported build upgrade. Separately triage Chromium/document/authentication High findings and the 25 gosu High IDs against their actual callers and prerequisites. Loopback, unpublished DB and Redis, non-root app execution and no-new-privileges limit exposure. They leave local document processing in scope.

**Exception decisions.** Reject blanket deferral of Chromium Highs, native parser/SQLite findings, Node/esbuild findings and MariaDB gosu Highs as submitted. The package contains no approval-ready individual exception records for those groups. Zero exceptions approved and no active expiration. If a compatible fix is unavailable, resubmit each exact CVE with the image digest, defined local synthetic-only scope, verified enforceable controls, remaining exposure, owner and explicit expiry. The previously proposed 15 December 2026 review date is a review checkpoint. Production and real business data remain outside scope.

## Final security remediation candidate decision

**Security BLOCKED. Promotion NO-GO.** Exact application digest `sha256:4e222ab2fb255a536974c7b412ca46aee658c1100c35deab512868d406516d57` is subject to this review. The candidate removes runnable Chromium and denies Frappe's configured launch path. The signed Bookworm package upgrades reduce the application scan to nine Critical and 557 High raw matches. The qualified runtime uses synthetic records only, with loopback web publication, unpublished database/cache, non-root app processes, and no-new-privileges. These controls leave localhost parser and application-account exposure.

The authorized Security reviewer should close the eight other application Critical IDs individually after the following evidence is verified. No row below constitutes a risk exception.

| Exact ID | Scope and remaining requirement | Responsible role |
| --- | --- | --- |
| CVE-2026-58016 | GLib 2.74.6-2+deb12u9. No D-Bus system socket was observed in the app container, but native callers must be checked. Bookworm lacks a supported fix. | Platform Security and DevOps |
| CVE-2026-6653 | libxml2 2.9.14+dfsg-1.3~deb12u5. The Python lxml wheel uses libxml2 2.14.6; this does not close the separate system library finding. Map native XML entity resolution paths and validate a supported base refresh or isolation. | Parser owner and Security |
| CVE-2025-7458 | SQLite 3.40.1. ERPNext may use SQLite independently of MariaDB for search. The inspected search query uses parameter binding. Review all remaining SQL callers for arbitrary SQL access and validate a supported base refresh if applicable. | ERPNext and database Security |
| CVE-2022-37601 | loader-utils 0.2.17. The declared constraint does not permit the scanner-listed fixed major line. Validate build-only scope or a supported toolchain migration. | Build DevOps and Security |
| CVE-2023-24538 | esbuild, Go v1.19. Verify linked template functionality and build-input reachability or replace the toolchain. | Build DevOps and Security |
| CVE-2023-24540 | Same binary. Independently disposition the template parser path, or replace the toolchain. | Build DevOps and Security |
| CVE-2024-24790 | Same binary. Verify whether the affected IP classification is used in a trust decision, or replace the toolchain. | Build DevOps and Security |
| CVE-2025-68121 | Same binary. Verify its TLS resumption usage or replace the toolchain. The accepted MariaDB gosu finding has a different binary and scope. | Build DevOps and Security |

For serious High findings, sign separate scoped decisions only after the triggers in the residual register are verified. In particular, do not approve Chromium re-enablement on this candidate. wkhtmltopdf remains available for the tested synthetic fixtures and requires a separate PDFKit option and egress boundary review before broader use. No residual item was submitted as an approval-ready exception because the outstanding exposure or mitigation evidence is incomplete. No new evaluation authorization, risk acceptance, expiration or promotion is recorded. If a remaining item proves applicable and has no supported fix, resubmit its exact advisory, package version, digest, verified controls and proposed expiration to the authorized security risk owner. Release review checkpoint remains 15 December 2026. Production, real data, and internet exposure remain outside scope. [Final candidate](../engineering/phase-1-security-candidate.md) · [Priority High register](phase-1-residual-risk-register.md)

The [final security handoff](phase-1-final-security-handoff.md) records the scoped Chromium containment gap, exact-digest dispositions and all 25 MariaDB gosu High review requests. Promotion remains NO-GO.

The containment successor on port 18085 passed its supported-path launch and download denial tests. The [final handoff](phase-1-final-security-handoff.md) records the exact successor digest and controls. Security and promotion gates remain unchanged.

## Final approval handoff

**Security BLOCKED. Promotion NO-GO.** The [final approval decisions](phase-1-final-approval-decisions.md) bind the per-advisory review rows, containment records, unfiltered scan and SBOM to the live containment image and unchanged database digest. The existing scoped Critical nonapplicability decisions stand. No new exception or promotion has been authorized.

The [PDFKit remediation](../engineering/phase-1-pdfkit-remediation.md) records the source correction and validated shared renderer-option boundary. The package match remains, and independent review on the isolated successor is pending. Security BLOCKED and promotion NO-GO.
