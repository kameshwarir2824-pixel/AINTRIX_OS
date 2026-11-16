# Audit and evidence policy

Append actor identity, delegated context, company IDs, resource and revision, action, result, policy version, UTC event time, correlation ID and evidence references. Record grants, denials for sensitive actions, transition attempts, exports, posting links, reversals and administrative recovery. Minimize structured log payloads and segregate sensitive attachments.

Persist successful audit rows with their transition. Keep failure records in a durable channel independent of business rollback. Version signed artifacts and hash stored bytes. Proposed tamper evidence uses independently protected checkpoints over append-only event history. Restrict deletion and changes through separate access controls and monitor integrity gaps. Legal and records owners decide retention, holds, archival and disposal. Test restoration of record/evidence association and checksum consistency.
