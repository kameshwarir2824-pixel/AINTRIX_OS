# Phase 1 residual risk register

Status on 15 November 2026. All entries are open for authorized review. The [advisory matrix](phase-1-critical-advisory-matrix.md) tracks individual Critical findings. The prior and final scan JSON retain every High match. Fix versions indicate scanner-feed candidates and require compatibility evaluation.

| Priority and scope | Exposure and impact | Existing controls | Closure evidence and proposed reviewer |
| --- | --- | --- | --- |
| P1, document and image processing | Pillow, Chromium, libxml2, SQLite and other native parsing dependencies may process content from local users, previews or background jobs. A flaw can affect files or data available to the app account. | Loopback frontend, synthetic data, non-root app processes and no-new-privileges. Chromium's existing launch configuration disables its own sandbox. | Trace enabled format and renderer paths. Test a compatible upstream upgrade with synthetic formats and verify PDF regressions. Security and ERPNext owners. |
| P1, auth and network-facing dependencies | PyJWT key validation and remaining request-processing High advisories warrant review wherever the installed services use the affected feature. | Local access, existing authentication, unpublished DB and Redis. | Verify active auth flows and feature use, test compatible updates and evaluate significant exposure. Security and identity owner. |
| Outbound trust, prior findings | The certifi and uv advisories cleared in the scanned image after targeted updates. Outbound TLS remains subject to trust configuration review on image changes. | Patched package pins and same-feed scan verification. | Recheck active trust bundles at image refresh. DevOps and security owners. |
| P2, utility and build dependencies | Bundled Node loaders, esbuild Go code and Git operations could be involved in building, maintenance or runtime tooling. Production execution paths are unresolved. | No public service publication. Tooling runs inside scoped containers. | Inspect callers and linked symbols, reconcile upstream patches and retest builds and websocket operation. DevOps owner. |
| P2, MariaDB gosu | The identified Critical TLS entry points were absent in the examined startup binary. Other Go advisories still require an applicability review. | No published DB port. Entrypoint drops to the mysql user. | Independently verify the exact gosu disposition and prioritize the 25 High matches by affected symbol and actual startup path. Database and security owners. |
| P3, Redis remaining Medium | No Critical or High matches in the preserved scan. | No host port, local Compose network. | Re-evaluate on image update. DevOps owner. |

No risk exception or expiry is recorded. Any authorized local-only exception must name the exact advisory, image digest, technical rationale, reviewer and expiration or re-review date.

The pre-uv CSVs contain 534 distinct application High IDs across 1,022 matches. The rebuilt image retains 534 distinct High IDs across 1,015 matches. Chromium accounts for 346 across two packages and stays first for document-facing review. Pillow contributes 34. PostgreSQL client libraries and tools account for 156 across three packages and Go stdlib for 47. Establish actual tool and transport use before judging those exposures. The 25 MariaDB High matches list Go-level fixed versions. A supported carrier and applicability still require investigation. Redis has zero High matches.

### Serious High review

| Representative advisory | Exposure priority | Closure action |
| --- | --- | --- |
| CVE-2026-121032, CVE-2026-121034, CVE-2026-121035 | Chromium backs live PDF rendering. Skia, Views and prerender matches require separate feature/entry-point review. The cached scan lists no fix for these rows. | Compare current Bookworm security guidance, trace the applicable PDF paths and verify the next compatible renderer update. Keep synthetic templates and inputs for local evaluation. |
| CVE-2026-112390, CVE-2026-112392, CVE-2026-112397 | Stored image optimization calls Pillow. Specific format/input prerequisites need review. Scanner lists Pillow 13.0.0, outside installed Frappe's range. | Evaluate with the Pillow Critical upgrade or backport, using safe image regression fixtures. |
| CVE-2025-8714 and PostgreSQL-family backlog | `psql` is installed. The current Frappe site uses MariaDB. PostgreSQL restore/tool or server conditions must be assessed separately from the app's SQL queries. | Verify actual tooling and approved recovery workflows before assigning applicability or pruning dependencies. |
| MariaDB gosu High backlog | Review all 25 distinct Go advisories against their paths and symbols. The Critical TLS disposition does not clear these rows. | DB and security owners to compare the exact binary against advisory prerequisites and select a supported image when available. |

## Clean candidate review

Independent reviewers must confirm proposed nonapplicability for the exact image and runtime scope. Authorized owners must sign any applicable deferral with a digest, expiry, and control evidence. Proposed review date is 15 December 2026. The Chromium and document/authentication High review, remaining installed Critical findings, and MariaDB gosu review remain open. [Clean candidate evidence](../engineering/phase-1-clean-image-trial.md)

## Aligned evaluation scope

The new release's initial 12 banking dependency High IDs were addressed within the declared dependency ranges. Follow-up priorities are the exact-digest Chromium rendering advisories, document and authentication paths, and MariaDB's 25 Go High matches. Keep the evaluation synthetic-only with loopback web publication and unpublished dependencies. These controls do not remove local parser exposure. A change in data class, users, networking or installed features requires reassessment. Proposed review date remains 15 December 2026. [Aligned evidence](../engineering/phase-1-aligned-candidate.md)

## Final candidate priority High review

All rows below apply to candidate `sha256:4e222ab2fb255a536974c7b412ca46aee658c1100c35deab512868d406516d57`. These are review dispositions, with no risk acceptance or expiration in effect. Proposed review is 15 December 2026.

| Advisory | Version and exposure | Evidence and next decision |
| --- | --- | --- |
| CVE-2026-15176 | NGINX 1.22.1-9+deb12u10. Local HTTP ingress. | Effective configuration contains rewrites but no alias and no request filename references. Propose configuration-scoped nonapplicability for independent ingress/security review. Reopen if effective directives change. |
| CVE-2026-93479 | Same NGINX version. Local HTTP ingress. | One forwarded-protocol map is present. Have ingress/security review its literal match rules and all relevant noncacheable expressions against the advisory before disposition. |
| CVE-2026-97205 | Same NGINX version. Local HTTP ingress. | Effective candidate configuration has no SSI or AIO directive. Propose configuration-scoped nonapplicability for independent review. Reopen if either feature is enabled. |
| CVE-2026-113351 | System Expat 2.5.0-1+deb12u5, parser reset path. | No compatible fix in the retained feed. Trace native XML callers and confirm the reset operation is reachable before proposing a narrowly scoped deferral. Parser/security owner. |
| CVE-2026-115506 | Same Expat, entity amplification handling. | Verify entity policy for each native XML entry point. No compatible fix listed. Parser/security owner. |
| CVE-2026-117610 | Same Expat, external entity processing. | Verify external entity settings per native entry point. No compatible fix listed. Parser/security owner. |
| CVE-2026-118370 | Same Expat, attribute parsing. | Verify native input boundaries and parser/resource limits. No compatible fix listed. Parser/security owner. |
| CVE-2025-26240 | PDFKit 1.0.0, called by the enabled wkhtmltopdf helper. | Retain because no supported fix is listed and the enabled call site needs separate option and HTML trust review. JavaScript and local-file flags, limited synthetic use and verified private-file denial do not provide an egress sandbox. PDF/security owner. |

The database owner must separately review the 25 MariaDB High matches against the exact gosu binary and startup path. The Critical TLS finding's scoped nonapplicability does not close those rows. Likewise, PostgreSQL client-library scanner matches need tool-use analysis even though the site uses MariaDB. No caller was declared safe from severity or smoke-test coverage alone.

[Debian NGINX alias tracker](https://security-tracker.debian.org/tracker/CVE-2026-15176) · [Debian NGINX map tracker](https://security-tracker.debian.org/tracker/CVE-2026-93479) · [Debian NGINX SSI tracker](https://security-tracker.debian.org/tracker/CVE-2026-97205)

## Approved review timing

The [approved governance decision](../engineering/phase-acceptance-policy.md) defers final independent review to Phase 15. Formal Phase 1 security acceptance remains OPEN. Preserve each Critical and High finding, exact-digest evidence, owner and follow-up. Update the register for each development phase. Existing technical dispositions and scoped nonapplicability decisions retain their reviewed scope.
