# ADR-0004 — Approval workflow design

**Status: PENDING APPROVAL.** Use explicit server-side commands and versioned policies for joint approval. Native workflow may represent simple routing, while custom enforcement must validate distinct humans, company scope, evidence, policy version and revision under a transaction. UI workflow configuration alone cannot enforce concurrent decisions or evidence linkage.

Deploy only after authorized policy values and signatory rules are approved and concurrent approvals, replays, self-approval and permission revocation tests pass. See [approval contract](../workflows/approval-policy-contract.md).

SRS pp. 8–9 and 16–17 sets category and entity thresholds, rejection with reason, delay escalation and lawful delegation. V2 pp. 12–15 adds policy versioning and explicit orchestration. Resolve signatory rights, threshold bands, risk/department criteria, delegation and emergency treatment with owners before configuring live rules in Phases 3, 8 and 9. Both designated humans must vote above threshold under the current SRS.
