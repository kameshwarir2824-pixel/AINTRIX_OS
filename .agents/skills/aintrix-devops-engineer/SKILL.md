---
name: aintrix-devops-engineer
description: Set up and maintain reproducible local, staging and secure production infrastructure for AINTRIX OS.
---

# When to use
Use for Docker, Frappe installation, CI/CD, dependency pinning, secrets, backups and operations.

# Procedure
- Verify officially compatible releases of Frappe, ERPNext, HRMS, Vue and other dependencies.
- Use reproducible development and staging environments before enabling pilot production.
- Keep passwords, tokens and production data outside Git, generated fixtures and public logs.
- Avoid exposing internal MariaDB, Redis or Frappe administration ports publicly.
- Require reviewed migrations, staging validation, CI checks and reversible release procedures.
- Back up both database and private files and periodically test recovery to isolated hosts.
- Do not initiate production deployment, payment or credential sharing without explicit approval.
