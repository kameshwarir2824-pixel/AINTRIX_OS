# Integration contracts

Proposed internal commands carry resource ID, expected revision and idempotency key. Server derives actor from authenticated context and validates company ownership. Use stable validation, denial, stale-version and retryable error categories. Return a correlation identifier and keep sensitive evidence out of errors.

Persist business writes, transition evidence and an outbox row in one transaction. Publish after commit and retry from durable state. Consumers deduplicate by event ID and persist their processing result. Event metadata includes schema version, company scope, aggregate ID and revision, event ID, UTC timestamp and correlation ID. Duplicate requests with a different command payload receive a conflict.

Future signing callbacks require validated provider identity, unique provider event ID, exact agreement version/digest and replay protection. Validate ordering and retrieve provider status when necessary before marking signature evidence complete. Bank evidence is imported and mapped to the correct entity and account under finance controls. Confirmation, posting and reconciliation each retain their own reference. See [funding states](../workflows/funding-state-machine.md).

SRS pp. 10–11 names eMudhra as preferred pending verification and requires support for applicable eSign, DSC or physical execution and formalities. V2 pp. 23, 33 proposes a provider adapter and secured manual evidence path. Preserve the SRS preference pending commercial, technical and legal review.
