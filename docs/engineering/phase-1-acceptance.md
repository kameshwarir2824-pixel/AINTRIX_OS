# Phase 1 acceptance

**Overall: BLOCKED on security review as of 15 November 2026.** The local stack is running at `http://127.0.0.1:18080` after final targeted package updates. The final application scan has 18 Critical and 1,022 High matches. MariaDB's Critical startup assessment awaits reviewer confirmation. No risk exception is recorded. Phase 2 has not started. [Final matrix](../security/phase-1-critical-advisory-matrix.md) · [Security decision](../security/phase-1-security-decision.md) · [Remediation report](../security/phase-1-remediation-report.md)

| Acceptance check | Status | Observed evidence |
| --- | --- | --- |
| Host and Docker Engine | PASS | Docker Desktop 4.99.0, Linux Engine 29.9.3, Compose 5.7.0. Current-session PATH fixed credential-helper discovery. [Preflight](phase-1-preflight.md). |
| Compose validation and clean startup | PASS | `config --quiet`, resolved config validation and successful `build configurator` and `up -d --no-build --wait`. Configurator exited 0, and the frontend, DB and Redis health checks passed. |
| Runtime dependency inventory and compatibility | PASS for tested workflows | ERPNext 16.19.1, Frappe 16.18.3, Bench 5.29.1, Python 3.14.2, Node 24.12.0, MariaDB 11.8.9 and Redis 8.6.8. Requests 2.33.1 satisfies the bundled Frappe metadata and `pip check` passed after rebuild. Full licensing review remains open before wider use. [Dependency lock](phase-1-dependency-lock.md). |
| Site bootstrap, custom app and migration | PASS | Bench created `aintrix.localhost`; `list-apps` showed Frappe, ERPNext and `aintrix_os` 0.1.0. `migrate` completed. |
| Database access and worker execution | PASS | `smoke.seed`, `smoke.verify` and `smoke.queue_probe` returned the synthetic marker. `bench doctor` reported two workers online and scheduler was enabled for the source site. |
| Restart and persistence | PASS | Restarted DB, both Redis instances, backend, frontend, websocket, both workers and scheduler. The app list, exact fixture bytes and successful queued read survived. |
| Browser access and authentication | PASS | Playwright and Chrome DevTools opened the login page without console errors or warnings. Local Playwright authenticated as Administrator and reached the Desk setup wizard with no page errors or HTTP errors. Business onboarding was left at the wizard. |
| Runtime isolation and secret handling | PASS | Docker inspect showed only frontend port 18080 bound to 127.0.0.1 and no privileged containers. Anonymous public fixture HTTP 200, private fixture HTTP 403, authenticated private fixture HTTP 200 and exact bytes. Secret files and the pip snapshot are outside the repository. Git ignore checks passed. |
| Backup and separate restore | PASS | The final audit restored the pre-change database and both file archives into `aintrix-final-restore.localhost`, disabled its scheduler, migrated the target and verified its apps, records and both file contents in 173.2 seconds. Source and restored fixtures passed verification after restart. |
| Image vulnerability assessment | SCAN PASS, REVIEW BLOCKED | The Chromium pass reduced app Critical matches from 282 to 50, and the final targeted pass reduced them from 50 to 18. Final High matches are 1,022. MariaDB remains at 1 Critical and 25 High; Redis at zero Critical and High. Individual applicability and disposition remain open. [Triage](../security/phase-1-vulnerability-triage.md). |
| Repository checks | PASS | Ruff lint and format, Compose config, Markdown links and whitespace, Git ignore and diff checks. No Git remote or hosted CI execution. |

## Fixes verified during the resume

- Secret initialization now creates nested directories for the external development secret path.
- The short worker receives `short,default` as one CLI argument; the static Compose validator checks that exact argument.
- The local site database grant initially followed the backend container's IP. The revised site commands allow the per-schema account to connect from the private Compose network. The existing development site's grant was corrected in place.
- The image build pins a Requests release within the bundled Frappe constraint and checks dependency metadata before exporting the image.

Context7 and GitHub MCP provided upstream Bench and Compose guidance. Playwright and Chrome DevTools tested the local login. Docker Scout required sign-in, and Trivy performed the image scans. The six AINTRIX skills guided the runtime, security, browser and restore checks. Phase 0 documentation and AURORA tokens were preserved.

## Final decision-gate review

**BLOCKED for local-development acceptance.** The decision-gate scan confirmed identical unfiltered advisory records on the same live image digests. Health and loopback binding passed live rechecks. Prior browser, PDF, worker, restart and recovery tests apply to these digests. No packages, runtime settings, volumes or source data were changed in this gate review. The [security decision](../security/phase-1-security-decision.md) gives exact blocking advisory groups, technical next actions and proposed reviewers. Phase 2 remains gated.

## Targeted closure update

**BLOCKED.** The rebuilt Bench/uv image cleared GHSA-hq85-5cpj-mr62. The application remains at 17 Critical and 1,015 High matches. MariaDB retains 1 Critical and 25 High; Redis retains zero Critical and High. Remaining blockers include the supported Pillow/ERPNext upgrade validation, other Critical and serious High dispositions, and independent MiniZip, Ghostscript and gosu review. No exception has been authorized. [Current decision and proposed owners](../security/phase-1-security-decision.md) · [Retest evidence](../security/phase-1-remediation-report.md)

The isolated Frappe trial demonstrated the requested pair against synthetic data. It is held from promotion for package-cache cleanup, sidebar compatibility review, and post-migration MCP configuration verification. Candidate-only fixes do not close the working image's security findings. Phase 1 remains **BLOCKED** and Phase 2 has not started. [Framework trial](phase-1-framework-upgrade-trial.md)

## Clean runtime candidate update

**Phase 1 remains BLOCKED.** The isolated clean image on loopback port 18082 has 11 Critical and 941 High raw matches, down from 93 and 1,921 for the first framework trial. The promotion gate is NO-GO. See the [clean runtime trial](phase-1-clean-image-trial.md) for test evidence and remaining gates.

## 16 November 2026 integrated aligned evaluation

| Gate | Decision |
| --- | --- |
| Engineering | PASS for the tested isolated synthetic scope. Both pinned builds reproduced package inventories and normalized generated assets. Image digests differ. |
| Security review | BLOCKED. Nine application Critical IDs, the MariaDB gosu Critical, and applicable High dispositions remain subject to independent review. |
| Promotion | NO-GO. No authorized risk deferral or promotion decision. |
| Phase 1 | BLOCKED. Phase 2 has not started. |

The evaluation image is `sha256:9abf6a3f8618840d01dcc13ab6d0cee694b520f398cb768f315b3180b5e0c2d7`. The aligned pair passed the navigation, authentication, private-file, PDF, database, worker, realtime, scheduler, MCP lifecycle, recreation, restart and separate recovery checks in the recorded scope. The unfiltered application scan reports 9 Critical and 921 High raw matches, across 9 Critical and 446 High IDs. The earlier environments remain available on their original image IDs. [Engineering and recovery evidence](phase-1-aligned-candidate.md) · [Advisory dispositions](../security/phase-1-critical-advisory-matrix.md) · [Security decision](../security/phase-1-security-decision.md)

## Final security remediation candidate

**Engineering PASS for the tested synthetic scope with Chromium disabled. Security BLOCKED. Promotion NO-GO. Phase 1 BLOCKED.**

The isolated candidate on port 18084 runs digest `sha256:4e222ab2fb255a536974c7b412ca46aee658c1100c35deab512868d406516d57`. It closes Chromium's configured launch path, applies supported Expat and NGINX security patches, and passes exact-digest application recreation, migration, browser, runtime, restart and separate recovery checks. The scan retains 9 Critical and 557 High raw matches. The existing two scoped nonapplicability decisions remain intact. Eight application Critical IDs, selected High findings and the MariaDB gosu High backlog still need individual independent dispositions and any authorized residual-risk decisions. Chromium is intentionally unavailable on this candidate and no public deployment or real data is in scope. Phase 2 was not started. [Evidence and rollback](phase-1-security-candidate.md) · [Security decision](../security/phase-1-security-decision.md)

## Chromium containment verification

Engineering and Chromium containment passed for the tested isolated synthetic scope on the separate port 18085 candidate. Security remains BLOCKED, promotion NO-GO, and Phase 1 BLOCKED. The [final handoff](../security/phase-1-final-security-handoff.md) records the exact digest, evidence, and independent decisions.

## Final exact-digest evidence

The verified port 18085 image was scanned directly. The unfiltered results are 9 Critical and 557 High matches across 9 and 260 distinct IDs. The SBOM has 2,630 components. Engineering and scoped containment remain PASS. Security remains BLOCKED, promotion NO-GO, and Phase 1 BLOCKED. [Evidence manifest and individual decisions](../security/phase-1-final-approval-decisions.md)

## PDFKit remediation successor

Port 18086 passed the targeted synthetic PDFKit engineering and containment regressions. Security BLOCKED, promotion NO-GO, Phase 1 BLOCKED. [Exact digest, options tests and rollback](phase-1-pdfkit-remediation.md)

## Current status under the approved development policy

**ENGINEERING COMPLETE — FINAL SECURITY ACCEPTANCE DEFERRED**, per the [project-owner approval of 16 November 2026](phase-acceptance-policy.md#project-owner-decision). Engineering PASS for isolated synthetic-data evaluation. Scoped Chromium containment PASS. PDFKit engineering mitigation PASS. Independent security review DEFERRED, NOT APPROVED. Formal Phase 1 security acceptance OPEN. Production promotion NO-GO. The earlier entries record historical gate decisions. Phase 2 was not started in this governance update.
