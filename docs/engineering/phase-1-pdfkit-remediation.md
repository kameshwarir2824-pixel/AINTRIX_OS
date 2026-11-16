# Phase 1 PDFKit option-boundary remediation

The isolated successor is image `sha256:8f5d306746fa9e6e6c7f24a45cd99531400d2769c4e1269763889d4865d81430`, built from the containment digest on a separate project and loopback port 18086. It adds no schema or package migrations.

## Source finding and control

Authenticated report requests submit HTML and orientation. Frappe forwards the HTML to its common PDF helper, which derives selected presentation values from the HTML, builds server-side options and calls PDFKit to produce wkhtmltopdf output. Document PDF routes retain the existing document-level print permission check. The report route consumes caller-supplied HTML without querying another user's report records. Worker calls share the PDF helper.

The prior technical note overlooked the pinned FrappePDFKit subclass and its immediate patching of the PDFKit API. Exact installed source shows this subclass already ignores PDFKit HTML metadata. The earlier claimed metadata reachability does not hold for the inspected Frappe route. The distinct gap was permissive values from explicit options and recognized print-format CSS, including orientation. No runtime exploitation was attempted.

The AINTRIX app now defines an explicit allowlist and validators for presentation values and the reviewed server-provided report options. A narrow patch to the shared Frappe helper calls that policy before processing HTML and validates the presentation values after Frappe merges its supported CSS options. Constructed header/footer paths and the cookie jar are produced by the installed helper and cannot be supplied in the initial option dictionary. The existing fixed JavaScript and local-file restrictions are set after validation, and existing authorization and metadata suppression are retained. Finite geometry values, known orientation/page sizes, the configured report proxy behavior and bounded host strings replace unchecked passthrough. No shell conversion or new process launcher was added. A request-only hook could not enforce the worker and direct helper boundary.

## Reproduction and rollback

```powershell
docker build -t aintrix-local/erpnext:phase1-pdfkit -f infra/docker/Dockerfile.phase1-pdfkit .
Get-Content infra/scripts/check_pdf_options.py -Raw | docker run --rm -i --network none --entrypoint env/bin/python aintrix-local/erpnext:phase1-pdfkit -
```

The build uses the verified containment base. Use the dedicated Compose overlay and an independent secret file via AINTRIX_PDFKIT_DB_SECRET_FILE. Provision with a synthetic backup and subnet-scoped DB account. Rollback stops only the isolated PDFKit project and preserves its volumes and the existing port 18085 environment. Use the pre-change image and matching checkpoint for an authorized recovery.

## Scan and decision

The unfiltered exact-image scan and CycloneDX SBOM are phase1-pdfkit-app.json and phase1-pdfkit-app.cdx.json under %LOCALAPPDATA%/AINTRIX/dev/security-audit. The severity, advisory, package and version counts match the parent scan, with 9 Critical and 557 High matches, 260 distinct High IDs and 2,630 SBOM components. PDFKit 1.0.0 and CVE-2025-26240 remain in the package scan. The application control requires independent review on this digest. It does not restrict arbitrary operator commands or establish a general wkhtmltopdf network sandbox.

Build and QA should carry forward the individually listed Critical, High and database requests for independent review on their applicable digest and binary scope. No exception or promotion is authorized. [Approval decisions](../security/phase-1-final-approval-decisions.md)

## Exact-image checks

- The disposable image test bound Frappe's local flags and verified that its subclass ignored benign PDFKit metadata. Unknown keys, invalid orientation, oversized geometry, an invalid geometry type and attempts to supply mandatory controls all raised validation errors before the renderer was called.
- The successor booted after restoring and migrating a synthetic checkpoint. Its original JPEG and PNG hashes matched the checkpoint. wkhtmltopdf produced a PDF containing synthetic text and an image. No new persistence or recovery mechanism was introduced.
- Local Playwright verified report PDF output, HTTP 417 for invalid orientation and oversized CSS geometry, guest report denial, and HTTP 403 for a restricted user's private Workspace PDF, Workspace document and private image. Login, invalid credentials, logout, expired session, private upload and guest access denial, realtime, and guest/authenticated MCP denial passed.
- After restart, Chromium containment still held in the live worker and a queued wkhtmltopdf request with invalid orientation failed with the shared policy error. The normal worker probe passed, scheduler jobs completed, MCP returned HTTP 404, and all prior and new loopback endpoints returned pong. Compose validation, Ruff, and Git whitespace checks passed.

Logs are under %LOCALAPPDATA%/AINTRIX/pdfkit. The scan SHA-256 is `95a61d06989a231837af1df34c061f3640fbea60923c6ce68b79970d24db33cc`. The SBOM SHA-256 is `889fa746260089014ce1b8fc9483809a53b3f6317de5fd671679b9187800132f`.

Files added are the AINTRIX PDF policy module, targeted option check, Frappe patch, Dockerfile, and Compose overlay. The evidence, approval register, security decision, and Phase 1 acceptance record were updated.

**PDFKit engineering PASS for the tested isolated scope. Chromium containment PASS. Security BLOCKED. Promotion NO-GO. Phase 1 BLOCKED.** The advisory remains a scanner match for the installed dependency. Application Security must review the source correction and verified scoped mitigation on the successor. Existing independent advisory dispositions and risk authority remain in effect. Phase 2 was not started.
