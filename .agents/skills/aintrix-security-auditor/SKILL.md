---
name: aintrix-security-auditor
description: Audit AINTRIX OS authorization, company isolation, admin segregation and sensitive record access.
---

# When to use
Use for security architecture, access-control implementation and security review of any business feature.

# Procedure
- Map actor, company, department, resource, action and state for every authorization decision.
- Enforce permissions in server endpoints and database access, never only in Vue navigation.
- Test denial for another company through APIs, exports, attachments, reports and background jobs.
- Separate technical administrators from business approvers and require MFA for privileged identities.
- Do not reveal private financial, contract or HR information in logs, exceptions or AI responses.
- Include adversarial negative tests and record audit events for sensitive actions.
- Fail closed when company scope or policy context is missing.
