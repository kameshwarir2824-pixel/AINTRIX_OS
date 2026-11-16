# Phase 1 independent verification checklist

**Confidential.** Work from a trusted evidence copy, or use supervised read-only access to the developer environment. The [evidence index](phase-1-reviewer-evidence-index.md) supplies exact identities, hashes and review rows. Read existing results before deciding whether missing evidence requires a narrowly scoped follow-up. The commands below inspect existing state and require no build, scan, login or service restart.

## Identity and scope

- [ ] Compare the running application and database image IDs with the index. Record image drift, missing artifacts or unavailable runtime access as evidence gaps.
- [ ] Hash the archived files and compare the JSON artifact identity, SBOM identity and application Critical/High totals. Keep the MariaDB scan separate.
- [ ] Verify the effective frontend binds only to loopback, DB and cache have no published ports, and the application uses non-root execution and no-new-privileges.
- [ ] Read the Chromium and PDFKit patches with the exact-image reports. Trace HTTP and worker entry points to the same policy. Check that Chrome lookup, direct download and setup-command denial precede execution. Note inherited vulnerable bytes and the absence of a general egress boundary.
- [ ] Verify PDFKit metadata suppression precedes option handling. Review the app allowlist, geometry and orientation bounds, server-generated options and mandatory renderer flags. Check recorded positive PDF output, invalid option rejection, private-document denial and post-restart worker behavior. Review whether each bound is appropriate for its units and whether remaining renderer network or resource exposure needs a stronger control.
- [ ] Review session and private file denial evidence. Assert only the tested endpoints, actors and data scope. Recheck recoverability from the preserved checkpoint record.

```powershell
docker inspect aintrix-phase1-pdfkit-backend-1 aintrix-phase1-pdfkit-frontend-1 aintrix-phase1-pdfkit-db-1 aintrix-phase1-pdfkit-redis-cache-1 --format '{{.Name}} {{.Image}} {{.Config.User}} {{json .HostConfig.SecurityOpt}} {{json .HostConfig.PortBindings}}'
$a = Join-Path $env:LOCALAPPDATA 'AINTRIX/dev/security-audit'
Get-FileHash (Join-Path $a 'phase1-pdfkit-app.json'), (Join-Path $a 'phase1-pdfkit-app.cdx.json'), (Join-Path $a 'mariadb-final-triage.json'), (Join-Path $a 'mariadb.cdx.json')
$scan = Get-Content (Join-Path $a 'phase1-pdfkit-app.json') -Raw | ConvertFrom-Json
$scan.ArtifactName
$scan.Results | ForEach-Object Vulnerabilities | Where-Object Severity -in 'CRITICAL','HIGH' | Group-Object Severity | Select-Object Name,Count
$sbom = Get-Content (Join-Path $a 'phase1-pdfkit-app.cdx.json') -Raw | ConvertFrom-Json
$sbom.metadata.component.name
$sbom.components.Count
docker exec aintrix-phase1-pdfkit-backend-1 sha256sum /lib/x86_64-linux-gnu/libz.so.1 /lib/x86_64-linux-gnu/libminizip.so.1
docker exec aintrix-phase1-pdfkit-db-1 sha256sum /usr/local/bin/gosu
```

## ASVS verification references

Use OWASP ASVS 5.0.0 as verification guidance. This package makes no ASVS certification or level claim.

| Evidence to inspect | ASVS reference |
| --- | --- |
| Server-side renderer option validation and CSS handling | V1 Encoding and Sanitization, V2 Validation and Business Logic |
| Allowed file handling and authenticated access to private downloads | V5 File Handling, V8 Authorization |
| Login, logout and expired session denial | V6 Authentication, V7 Session Management |
| Disabled optional services, exposed interfaces and independent configuration review | V13 Configuration |

[OWASP ASVS 5.0.0](https://asvs.owasp.org/downloads/) · [OWASP ASVS control index](https://cheatsheetseries.owasp.org/IndexASVS.html)

## Sign-off

- [ ] Record one decision per open row in the [forms](phase-1-reviewer-decision-forms.md). Verify preconditions and affected paths with upstream advisories and the actual component or effective configuration. A scanner count and a successful smoke test alone cannot close applicability.
- [ ] Distinguish technical remediation, nonapplicability, mitigation and acceptable residual risk. Return incomplete rows with an exact follow-up action.
- [ ] If an applicable risk remains, verify the controls and obtain separate risk-owner approval with expiry. Confirm the recovery checkpoint and require separate release authorization.
