# Phase 1 final security approval decisions

16 November 2026. **Engineering PASS. Scoped Chromium containment PASS. Security BLOCKED. Promotion NO-GO. Phase 1 BLOCKED.**

Application scope A is `sha256:02227f6ee77fa782d0634d29722e79ce1759bf434a26dd0a079dfb823a995356` on loopback port 18085. Database scope D is `sha256:d36f18d65a0459510b8b0f643b226a6d299e3206486e2b64ff20754a6d291707`. Both live container image IDs were verified. Browser, worker and containment evidence already identifies A in the final handoff. The application was neither rebuilt nor subjected to another regression run. [Containment and regression evidence](phase-1-final-security-handoff.md)

The following rows are decisions to sign individually. The reviewer should record remediation, scoped nonapplicability, or applicable residual risk for each exact row. For confirmed applicable unresolved risk, the authorized security risk owner must be distinct from the technical recommender. The scope is the named digest and current loopback synthetic evaluation only. Existing controls include non-root app processes, no-new-privileges, unpublished DB and Redis, prior private-file denial evidence and scoped Chromium denial. The latter leaves wkhtmltopdf and application-network exposure in scope.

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
| CVE-2025-26240 | PDFKit 1.0.0, A | Helper executes for wkhtmltopdf. Advisory applicability via options/HTML remains open. JS and local-file controls are present, with no verified renderer egress boundary. No supported fix established. | PDF/Application Security |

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


## Risk authorization

No applicable issue has enough evidence for a positive exception recommendation. The rows above request individual technical dispositions. An applicable finding that lacks a supported fix needs a separate, signed digest-specific exception or remediation before promotion. Record the observed caller, enforceable controls and tests, residual risk, owner and expiration. Use 15 December 2026 as a proposed reassessment checkpoint, with no active approval or expiry. Reopen if digest, binary, renderer, runtime configuration, user or network scope, or input trust changes.

**Individual conditional decision for CVE-2025-26240 on A.** The PDF/Application Security reviewer must determine whether the enabled PDFKit 1.0.0 call path accepts affected options or input. If applicable, ask the authorized application security risk owner to reject deferral until tested renderer input and egress controls exist. Current evidence supports synthetic wkhtmltopdf operation and private-file denial only. The proposed reassessment is 15 December 2026, or sooner on any renderer, route, input, network or digest change.

After Security signs all relevant dispositions and any authorized owners sign individual residual exceptions, the release authority must separately approve controlled promotion against A and the preserved recovery checkpoint. Phase 2 remains gated.

## Exact-digest evidence manifest

Trivy 0.76.2 used the established cached vulnerability and Java databases, Docker image source, vulnerability scanner, and unfiltered JSON output. The CycloneDX SBOM was exported separately. Both files identify application scope A. The severity, advisory, package and installed-version multiset is identical to the prior security release scan. This confirms 9 Critical and 557 High raw matches, 9 distinct Critical IDs, 260 distinct High IDs, and 2,630 SBOM components. Earlier artifacts remain preserved.

| Artifact under %LOCALAPPDATA%/AINTRIX/dev/security-audit | SHA-256 |
| --- | --- |
| phase1-containment-app.json | b7be5297b357bda89a1261fc018cb8f4413b7d8b643cab3c960c83f1bbbe77c6 |
| phase1-containment-app.cdx.json | 41a3a2bbee7d4147430789fdc23f47ceae57dca5d2bae4d8b7f05fdba7acc57a |

The live frontend and backend resolve to A with no-new-privileges, only the frontend publishes 127.0.0.1:18085, and DB and Redis have no host port. Live zlib, libminizip and gosu hashes match their previously reviewed binaries. The database scan and Critical decision retain their original digest and startup-path scope. The live NGINX directive inventory also supports independent review of the two proposed scoped nonapplicability rows.

## Technical review update, 16 November 2026

**Unsigned technical recommendation. Security BLOCKED.** The existing individual rows remain the independent review and signature register. No reviewer signature or risk authorization was supplied.

**CVE-2025-26240, PDFKit 1.0.0 on A.** Read-only inspection of the installed code shows the authenticated report endpoint accepts caller HTML and forwards it to Frappe's PDF helper. The helper ultimately calls PDFKit from_string, whose constructor recognizes HTML metadata options before merging explicit options. The existing JavaScript and local-file disables override corresponding keys but do not form a positive option allowlist. The advisory-relevant input-to-option path is supported by source evidence. No exploit execution or impact test was performed. Treat as a remediation blocker. The PDF owner must block caller-controlled renderer options at the PDFKit boundary or disable the report PDF surface, then independently verify all enabled string-rendering entry points and normal synthetic PDF output. No compatible fixed dependency or adequate exception control is established. PDF/Application Security should verify the fix on its exact successor digest.

**NGINX on A.** Read-only inspection of the live effective configuration again showed rewrites without alias or request-filename directives and no SSI or AIO directives. Recommend independent confirmation of configuration-scoped nonapplicability for CVE-2026-15176 and CVE-2026-97205. CVE-2026-93479 stays open pending review of the forwarded-protocol map and alternative conditions. Reopen on effective config or digest changes.

**Other decisions.** The eight open application Critical rows, remaining priority High rows and all 25 gosu High rows retain their specific reviewers and technical requirements above. The accepted D gosu Critical disposition remains scoped to that startup path. No individual exception is recommended for signature today. Record independent signatures against exact digest and advisory before requesting any promotion decision.

## PDFKit successor evidence

The exact installed Frappe subclass on A already ignored PDFKit HTML metadata. This supersedes the earlier metadata reachability conclusion. The successor adds a validated options boundary for remaining caller-influenced values, with exact-digest tests and 9 Critical and 557 High scanner matches, including PDFKit. PDF/Application Security should review the scoped mitigation. [Source correction and evidence](../engineering/phase-1-pdfkit-remediation.md)
