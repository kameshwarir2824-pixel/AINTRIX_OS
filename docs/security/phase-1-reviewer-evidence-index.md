# Phase 1 confidential reviewer evidence index

**Trusted reviewer only.** The [redacted summary](phase-1-reviewer-summary.md) is the initial share copy. This index provides the technical handoff and pointers. It contains no secret values, document contents or backups.

| Scope | Verified image ID |
| --- | --- |
| A, PDFKit successor | `sha256:8f5d306746fa9e6e6c7f24a45cd99531400d2769c4e1269763889d4865d81430` |
| D, MariaDB | `sha256:d36f18d65a0459510b8b0f643b226a6d299e3206486e2b64ff20754a6d291707` |

Live backend and DB identities were checked on 16 November 2026. The application scan and SBOM identify A. The database artifacts identify D. A reports 9 Critical and 557 High matches, with 9 and 260 distinct IDs. Prior candidate IDs in historical reports identify their own evidence only.

## Evidence to provide under controlled access

| Reference | Evidence |
| --- | --- |
| Engineering result and rollback | [PDFKit remediation and exact-image regression](../engineering/phase-1-pdfkit-remediation.md) and [Phase 1 acceptance](../engineering/phase-1-acceptance.md). |
| Source | [AINTRIX renderer allowlist](../../apps/aintrix_os/aintrix_os/pdf_policy.py), [Frappe integration](../../infra/docker/frappe-16.56.0-pdf-options.patch), [Chromium denial](../../infra/docker/frappe-16.56.0-chromium-denial.patch), [PDF policy check](../../infra/scripts/check_pdf_options.py), [Chromium check](../../infra/scripts/check_chromium_containment.py). |
| Regression logs | Select browser.log, runtime.log, restricted.log and relevant redacted excerpts of provision.log from %LOCALAPPDATA%/AINTRIX/pdfkit. Use the PDFKit remediation report for queued worker, post-restart and file hash evidence. |
| Backup | [Recovery procedure](../operations/backup-restore.md) and source checkpoint verification in the remediation report. Share the result or a witnessed read-only manifest, with no archive contents. |
| Prior review | [Final approval register](phase-1-final-approval-decisions.md), [Critical matrix](phase-1-critical-advisory-matrix.md) and [residual-risk register](phase-1-residual-risk-register.md). |

Select and inspect each attachment for session material, credentials, internal URLs, private content and host details before release. Keep the original artifacts locally. If a sanitized copy differs, record its own hash and redaction summary. Prefer supervised viewing for the originals. Exclude administration passwords, DB secrets, environment dumps, raw private files and recovery archives.

### Archived scans and inventories

Under %LOCALAPPDATA%/AINTRIX/dev/security-audit.

| File | Scope | SHA-256 |
| --- | --- | --- |
| phase1-pdfkit-app.json | A | 95a61d06989a231837af1df34c061f3640fbea60923c6ce68b79970d24db33cc |
| phase1-pdfkit-app.cdx.json | A | 889fa746260089014ce1b8fc9483809a53b3f6317de5fd671679b9187800132f |
| mariadb-final-triage.json | D | 4b545b2ce842a562f6606efb509864ad4b23a6fedfff6220776c6d7c989ab323 |
| mariadb.cdx.json | D | 31db8500d6e830be529888d065c08b76dfff1b9dabec1806201b92bd616e9be1 |

## Review routing

Known control evidence awaiting independent review includes PDFKit and Chromium. Technical verification is still needed for native parser, SQLite and build-tool reachability and the NGINX map case. Remediate each confirmed reachable issue where a supported fix exists. Where applicability remains open, request a technical disposition before sending a risk decision to the authorized owner. The matrix below is carried forward as proposed work on the named scopes, with no automatic approval on A. Previously accepted MiniZip applies to the identical inspected package files. The previously accepted gosu Critical applies to D's original startup binary and invocation only.

## Application Critical dispositions

| Advisory | Affected package in A | Evidence, compatibility and next decision | Independent reviewer |
| --- | --- | --- | --- |
| CVE-2023-45853 | zlib1g 1:1.2.13.dfsg-1 | Preserve accepted package-scoped nonapplicability. Bookworm excludes contrib MiniZip from flagged zlib, separate libminizip is fixed, and both file hashes matched previous scope. On 16 November the live zlib and libminizip hashes again matched the preserved evidence. | Existing Security disposition |
| CVE-2026-58016 | libglib2.0-0 2.74.6-2+deb12u9 | No Bookworm fix shown. No system D-Bus socket was observed. Native introspection XML callers must be ruled out independently. | Platform Security |
| CVE-2026-6653 | libxml2 2.9.14+dfsg-1.3~deb12u5 | No Bookworm fix shown. System internal-subset/entity processing is unresolved. The Python wheel's newer libxml2 does not cover the OS library. | Parser Security |
| CVE-2025-7458 | libsqlite3-0 3.40.1-2+deb12u2 | No Bookworm fix shown. Arbitrary SQLite SQL is required. An inspected ERPNext search uses parameter binding, but other callers remain unverified. | ERPNext Database Security |
| CVE-2022-37601 | loader-utils 0.2.17 | The feed's fixed lines 1.4.1 and 2.0.3 do not fit the inherited ^0.2.16 constraint. Verify the loader's affected build-query path is unreachable from runtime inputs or adopt a supported toolchain. | Build Security |
| CVE-2023-24538 | esbuild Go stdlib v1.19 | Affected HTML template path. Earlier symbol evidence is suggestive. Verify the exact binary and maintenance input paths before declaring nonapplicability. | Build Security |
| CVE-2023-24540 | esbuild Go stdlib v1.19 | Separate affected HTML template parsing path. Verify linkage and inputs independently. | Build Security |
| CVE-2024-24790 | esbuild Go stdlib v1.19 | Affected IP classification requires a relevant trust decision. Presence of netip markers alone does not establish that decision. | Build Security |
| CVE-2025-68121 | esbuild Go stdlib v1.19 | Separate from gosu. Verify TLS session resumption and trust configuration use in esbuild. | Build Security |

Go fixes are available in newer compiler lines. No compatible, supported replacement for the pinned Frappe esbuild artifact was established in this review. The relevant official Bookworm trackers and Go/package evidence are linked in the existing matrix. [Critical matrix](phase-1-critical-advisory-matrix.md)

## Serious High dispositions

| Advisory | Package and scope | Evidence and next decision | Independent reviewer |
| --- | --- | --- | --- |
| CVE-2026-15176 | NGINX 1.22.1-9+deb12u10, A | Candidate for configuration-scoped nonapplicability. Preserved effective config shows rewrites without alias or request filename references. No Bookworm fix established. | Ingress Security |
| CVE-2026-93479 | Same NGINX, A | Forwarded-protocol map present. Review literal map rules and alternative noncacheable-expression conditions before classifying. | Ingress Security |
| CVE-2026-97205 | Same NGINX, A | Candidate for configuration-scoped nonapplicability. Preserved effective config has neither SSI nor AIO directive. No Bookworm fix established. | Ingress Security |
| CVE-2026-113351 | libexpat1 2.5.0-1+deb12u5, A | Verify native parser reset caller. No compatible fix reported in retained feed. | Parser Security |
| CVE-2026-115506 | Same Expat, A | Verify native entity amplification path and resource bounds. No compatible fix reported in retained feed. | Parser Security |
| CVE-2026-117610 | Same Expat, A | Verify external entity handling on native callers. No compatible fix reported in retained feed. | Parser Security |
| CVE-2026-118370 | Same Expat, A | Verify native attribute parsing and input limits. No compatible fix reported in retained feed. | Parser Security |
| CVE-2025-26240 | PDFKit 1.0.0, A | Existing metadata suppression and the new shared option allowlist were tested. Review scoped mitigation and remaining wkhtmltopdf input and network exposure. Package match remains. | PDF/Application Security |

Retained evidence includes non-root services, no-new-privileges, unpublished DB and Redis, and successful private-access denial tests. Synthetic-only input is an operating constraint. No general parser or PDF egress control was established. The full High inventory, including auth/tool and native package backlog, remains open where no specific disposition exists. [Residual-risk register](phase-1-residual-risk-register.md) · [Candidate regression evidence](../engineering/phase-1-security-candidate.md)

## MariaDB gosu decisions

Database scope D uses gosu 1.19 compiled with Go 1.24.6. The preserved executable SHA-256 is 52c8749d0142edd234e9d6bd5237dff2d81e71f43537e2f4f66f75dd4b243dd0. Preserve accepted CVE-2025-68121 startup-path nonapplicability. The official 1.20 release is available, but no patched official MariaDB carrier or supported in-place replacement was verified for this decision package. The live hash was reverified on D. The tagged gosu source and prior MariaDB entrypoint inspection show a fixed mysql privilege switch and exec path. A fresh offline inspection of the preserved binary found no symbol strings for the network, parser and os.Root packages listed below. Treat that as corroboration alongside the source, with independent Database and Security confirmation required for every High row. Scanner fixed versions refer to Go releases, not MariaDB or gosu releases. [gosu source](https://github.com/tianon/gosu/blob/1.19/main.go) · [Latest gosu release](https://github.com/tianon/gosu/releases/tag/1.20) · [Go TLS advisory](https://pkg.go.dev/vuln/GO-2026-4337)

| Advisory | Affected feature to verify | Scanner-listed Go fixes | Proposed disposition on D |
| --- | --- | --- | --- |
| [CVE-2025-61726](https://www.cve.org/CVERecord?id=CVE-2025-61726) | URL query parsing | 1.24.12, 1.25.6 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2025-61729](https://www.cve.org/CVERecord?id=CVE-2025-61729) | X.509 certificate processing | 1.24.11, 1.25.5 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-111943](https://www.cve.org/CVERecord?id=CVE-2026-111943) | X.509 chain verification | 1.26.10, 1.27.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-25679](https://www.cve.org/CVERecord?id=CVE-2026-25679) | IPv6 URL host parsing | 1.25.8, 1.26.1 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-27145](https://www.cve.org/CVERecord?id=CVE-2026-27145) | X.509 certificate processing | 1.25.11, 1.26.4 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-32280](https://www.cve.org/CVERecord?id=CVE-2026-32280) | TLS certificate processing | 1.25.9, 1.26.2 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-32281](https://www.cve.org/CVERecord?id=CVE-2026-32281) | X.509 chain building | 1.25.9, 1.26.2 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-32283](https://www.cve.org/CVERecord?id=CVE-2026-32283) | TLS key updates | 1.25.9, 1.26.2 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-33811](https://www.cve.org/CVERecord?id=CVE-2026-33811) | DNS CNAME lookup | 1.25.10, 1.26.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-33814](https://www.cve.org/CVERecord?id=CVE-2026-33814) | HTTP/2 request handling | 1.25.10, 1.26.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-33818](https://www.cve.org/CVERecord?id=CVE-2026-33818) | ASN.1 decoding | 1.25.13, 1.26.6, 1.27.0-rc.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-39820](https://www.cve.org/CVERecord?id=CVE-2026-39820) | Mail address parsing | 1.25.10, 1.26.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-39821](https://www.cve.org/CVERecord?id=CVE-2026-39821) | HTTP and IDNA processing | 1.25.13, 1.26.6, 1.27.0-rc.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-39822](https://www.cve.org/CVERecord?id=CVE-2026-39822) | os.Root filesystem API | 1.25.12, 1.26.5, 1.27.0-rc.2 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-39836](https://www.cve.org/CVERecord?id=CVE-2026-39836) | Network Dial or LookPort | 1.25.10, 1.26.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-42499](https://www.cve.org/CVERecord?id=CVE-2026-42499) | Mail address parsing | 1.25.10, 1.26.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-42504](https://www.cve.org/CVERecord?id=CVE-2026-42504) | MIME header parsing | 1.25.11, 1.26.4 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-56853](https://www.cve.org/CVERecord?id=CVE-2026-56853) | Cleartext HTTP/2 | 1.25.13, 1.26.6, 1.27.0-rc.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-56858](https://www.cve.org/CVERecord?id=CVE-2026-56858) | HTML template processing | 1.25.13, 1.26.6, 1.27.0-rc.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-56859](https://www.cve.org/CVERecord?id=CVE-2026-56859) | XML decoding | 1.25.13, 1.26.6, 1.27.0-rc.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-56860](https://www.cve.org/CVERecord?id=CVE-2026-56860) | URL path handling | 1.25.13, 1.26.6, 1.27.0-rc.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-56862](https://www.cve.org/CVERecord?id=CVE-2026-56862) | TLS key updates | 1.25.13, 1.26.6, 1.27.0-rc.3 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-78667](https://www.cve.org/CVERecord?id=CVE-2026-78667) | HTTP Range handling | 1.26.9, 1.27.2 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-78669](https://www.cve.org/CVERecord?id=CVE-2026-78669) | HTTP/2 handling | 1.26.9, 1.27.2 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |
| [CVE-2026-97031](https://www.cve.org/CVERecord?id=CVE-2026-97031) | TLS ECH processing | 1.26.9, 1.27.2 | Candidate for independent startup-path nonapplicability. No such input path evidenced. |

Use the [individual forms](phase-1-reviewer-decision-forms.md) and [read-only checklist](phase-1-reviewer-checklist.md).

### Accepted scope markers

The live successor zlib and separate MiniZip binaries match the previously reviewed SHA-256 values 7e2a72b4c4b38c61e6962de6e3f4a5e9ae692e732c68deead10a7ce2135a7f68 and 921a58d8f63163e96a6e3e89919ac35556f4388a29df371dcc56444e5ab298f6 respectively. Carry forward CVE-2023-45853 only for that Debian zlib package scope. D's live gosu hash matches the value above. Carry forward CVE-2025-68121 only for D's reviewed startup use. The identically numbered application esbuild finding remains open.
