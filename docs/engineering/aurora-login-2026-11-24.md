# AURORA login integration — 24 November 2026

Implemented through the supported update_website_context hook after native login context construction. Only the disposable site's /login path receives AINTRIX logo/title, scoped cream/dark styles, persistent appearance control and a lab mail-delivery notice. Existing native login, recovery, LDAP/social configuration, CSRF, redirect sanitation, rate limits and session handling remain authoritative. No credential, role, permission or authentication settings were changed. The protected baseline and counterparty pages are excluded explicitly.

Login password visibility now has a keyboard-focusable named toggle, with its pressed/name state synchronized to the native input type. Native mouse behavior remains in use. Dynamic brand labels/notices use textContent.

Verification: check_aurora_login.cjs passed eight scoped Axe/reflow combinations (1440, 768, 390, 320; light/dark), keyboard Enter/Space password visibility, native recovery navigation and real password sign-in. No reset email was requested. Three Bench test_login_branding cases passed: disposable login injection, protected baseline exclusion and non-login page exclusion. JavaScript syntax passed. Screenshots/results are retained privately under AINTRIX/phase2/login-evidence. The in-app browser login requires user password paste because its isolated clipboard rejected automated transfer; this is separate from the successful native sign-in test.

No database migration. Revert this scoped change and rebuild the candidate to roll back. Build/start use the existing Dockerfile.phase2 and start_aurora_candidate.ps1; no protected service is recreated. No password is stored in source, test fixtures or documentation. No production deployment or push.
