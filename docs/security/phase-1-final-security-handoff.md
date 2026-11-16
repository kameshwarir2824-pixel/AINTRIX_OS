# Phase 1 final security handoff

16 November 2026. Review checkpoint 15 December 2026. Engineering regressions remain PASS for the previously tested synthetic scope. **Engineering closure BLOCKED on containment verification. Security BLOCKED. Promotion NO-GO. Phase 1 BLOCKED.**

Application scope A is sha256:4e222ab2fb255a536974c7b412ca46aee658c1100c35deab512868d406516d57, loopback 18084. Database scope D is sha256:d36f18d65a0459510b8b0f643b226a6d299e3206486e2b64ff20754a6d291707. The preserved unfiltered A scan reports 9 Critical and 557 High matches, 9 and 260 distinct IDs. Its CycloneDX BOM contains 2,630 component records. The D scan contains one Critical and 25 High matches on the gosu binary. The source JSON and BOM are under %LOCALAPPDATA%/AINTRIX/dev/security-audit. No rescans, changes to the environment, or fixes were made in this handoff.

## Chromium containment release gate

Prior exact-digest testing established that the configured root-owned shim returns 126, that Frappe's Chromium renderer uses the selector, and that the ordinary configured path avoids the downloader. GitHub MCP verified the pinned source. The selector falls back if the configured executable fails discovery, and its download helper can be called separately. The tested shim is therefore evidence for normal configured operation. Configuration drift, alternative callers and any execution of another binary require separate containment verification. Docker Engine's Linux pipe was unavailable during this review and the existing containers were left untouched. No universal launch or download denial was verified. The affected Debian Chromium bytes remain in inherited layers. Debian still lists Bookworm Chromium as vulnerable to CVE-2026-121035. Do not characterize the disabled renderer as a fix.

**Decision for Platform Security and DevOps** Require durable denial of download and execution across supported renderer and maintenance entry points, including missing-path/configuration drift, before promotion. Verify the live configured path and supported fallback paths with a benign fixture and a controlled download-denial check. Preserve the tested wkhtmltopdf path and access controls. Require a patched, sandboxed integration before allowing Chromium again. [Debian tracker](https://security-tracker.debian.org/tracker/CVE-2026-121035) · [Pinned Frappe selector and downloader](https://github.com/frappe/frappe/blob/v16.56.0/frappe/utils/print_utils.py#L346)

## Application Critical dispositions

| Advisory | Affected package in A | Evidence, compatibility and next decision | Independent reviewer |
| --- | --- | --- | --- |
| CVE-2023-45853 | zlib1g 1:1.2.13.dfsg-1 | Preserve accepted package-scoped nonapplicability. Bookworm excludes contrib MiniZip from flagged zlib, separate libminizip is fixed, and both file hashes matched previous scope. | Existing Security disposition |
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

D uses gosu 1.19 compiled with Go 1.24.6. The preserved executable SHA-256 is 52c8749d0142edd234e9d6bd5237dff2d81e71f43537e2f4f66f75dd4b243dd0. Preserve accepted CVE-2025-68121 startup-path nonapplicability. The official 1.20 release is available, but no patched official MariaDB carrier or supported in-place replacement was verified for this decision package. The tagged gosu source and prior MariaDB entrypoint inspection show a fixed mysql privilege switch and exec path. A fresh offline inspection of the preserved binary found no symbol strings for the network, parser and os.Root packages listed below. Treat that as corroboration alongside the source, with independent Database and Security confirmation required for every High row. Scanner fixed versions refer to Go releases, not MariaDB or gosu releases. [gosu source](https://github.com/tianon/gosu/blob/1.19/main.go) · [Latest gosu release](https://github.com/tianon/gosu/releases/tag/1.20) · [Go TLS advisory](https://pkg.go.dev/vuln/GO-2026-4337)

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

## Independent decisions and controlled promotion

There are no individual exceptions ready for signature. The outstanding rows are disposition requests. Reachability or enforceable mitigation remains unverified. Do not approve a blanket exception. If a reviewer establishes applicability and a compatible fix remains unavailable, request a separate decision for that advisory with the digest and package above, verified controls, residual exposure and an explicit expiry. Authorized security risk owner approval applies only to loopback, synthetic data, current users and tested features. Use 15 December 2026 as the proposed reassessment date, with immediate reopening on digest, entrypoint, renderer, input trust, privileges, network or effective configuration changes.

Before promotion, obtain Chromium boundary verification, signed independent dispositions for remaining Critical and serious High issues, and authorized approval of any individual residual exceptions. Reverify the exact runtime digest and controls, retain the recovery checkpoint and rollback plan, and obtain explicit promotion authorization. No additional candidate assurance, exception, Phase 1 acceptance or Phase 2 work is recorded.

### Individual conditional request for CVE-2025-26240

PDFKit 1.0.0 in A is in an enabled wkhtmltopdf call path. Ask Application Security to determine whether the advisory's option handling is reachable with the current request and document permissions. If applicable, the authorized security risk owner should reject a deferral until the renderer input and egress boundaries are enforceable and verified. Existing JavaScript and local-file options, non-root execution, and loopback publication constrain some effects. The remaining risk is access or execution in the renderer context if an affected input reaches it. Any later request is limited to synthetic fixtures, the exact digest, and the current service topology, with 15 December 2026 as proposed reassessment. Reopen immediately on a renderer, digest, options, route permissions, data class or network change. This is an outstanding decision request with no approval or active expiry.

## Chromium containment candidate

Docker Desktop recovered normally in Linux mode on context desktop-linux, Engine 29.9.3. The existing candidate was verified at its original image ID and left in place on port 18084. The containment candidate is a separate Compose project on loopback port 18085 with its own volumes and database secret. Its image ID is `sha256:02227f6ee77fa782d0634d29722e79ce1759bf434a26dd0a079dfb823a995356`, derived from A with an auditable Frappe source-only patch. Application and service package versions are unchanged. The parent scan and SBOM remain preserved for their original digest.

Pinned Frappe 16.56.0 discovers the configured path with executable lookup, then falls back to the Bench Chromium directory and can fetch and unpack Chrome for Testing or Playwright Chromium. Download destinations and versions are configurable in common site settings. The renderer and the supported `bench setup-chrome` command share the resolver. The patch replaces that resolver and the direct downloader with unconditional denial before executable discovery or network use. This narrow framework patch is necessary because setting the configured path alone leaves the missing-path fallback and direct helper available. No PDF authentication, file permission or wkhtmltopdf source was changed. Vulnerable Chromium bytes remain in inherited layers. Global egress and arbitrary shell execution are outside the demonstrated control. [Pinned selector](https://github.com/frappe/frappe/blob/v16.56.0/frappe/utils/print_utils.py#L346) · [Pinned Bench command](https://github.com/frappe/frappe/blob/v16.56.0/frappe/commands/utils.py#L1095)

The exact image and the live backend passed the targeted Python audit-hook checks for absent, empty, missing, alternate executable and shim configurations, with persistent Chromium requested and an alternate configured download URL. The Chrome renderer, resolver and direct downloader all returned the expected policy error. No process or socket attempt was observed by the audit hook, and no bench cache was created. The disposable container's supported `bench setup-chrome` command exited with a policy error and left no cache. The isolated test used Docker network none independently of the application guard. The configured inherited shim was retained.

The original A and D advisory tables remain the basis for independent review. This containment change does not remediate Chromium's inherited package bytes or grant any exception. Before promoting any successor digest, confirm the carryforward dispositions and obtain explicit authorization. Keep the approved local-only scope, and reopen on image, Frappe, renderer, configuration, privilege or input trust changes.

### Live candidate results and release decision

On the containment digest, the synthetic snapshot restored and migrated. Both original JPEG/PNG hashes matched the source backup. An initial HTTP health check failed because the new frontend inherited its parent's site header. Correcting the overlay to aintrix-containment.localhost and recreating only that frontend resolved the failure. Compose validated and the isolated project reached healthy state.

The live authenticated report endpoint returned a PDF and a direct synthetic wkhtmltopdf check rendered text and an embedded image. Explicit Chromium selection returned a policy error and produced no PDF. A queued synthetic Chrome render failed with the exact denial message before and after restart. The backend's Bench cache and known Playwright/Puppeteer cache locations were empty and no Chrome process was visible after the test. Local Playwright verified login, invalid credentials, logout, session expiry, guest and restricted private file denial, realtime, and guest/authenticated MCP denial. MCP remained 404 after restart. The normal worker probe passed and the native scheduler scan enqueued due jobs. All six loopback pings succeeded after restart. Raw test logs are under %LOCALAPPDATA%/AINTRIX/containment.

**Engineering PASS for the tested synthetic scope. Containment PASS for supported Frappe PDF, lookup, downloader and Bench setup paths. Security BLOCKED. Promotion NO-GO. Phase 1 BLOCKED.** Independent advisory dispositions and applicable individual approvals remain outstanding. In particular review the eight other Critical application IDs, priority High findings and the 25 individual gosu High rows. Prior scoped MiniZip and gosu Critical decisions retain their scope. No risk exception is approved. PDFKit's individual conditional request remains pending with proposed reassessment on 15 December 2026. Phase 2 was not started.
