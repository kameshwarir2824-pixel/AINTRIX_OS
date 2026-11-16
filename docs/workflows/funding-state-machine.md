# Funding state machine

SRS pp. 8–9 §7.4–7.5 specifies the sequence and independent evidence. V2 p. 14 uses REVIEWED and PENDING as transition endpoints after declaring FINANCE_REVIEWED and AUTHORITY_PENDING. Adopt FINANCE_REVIEWED and AUTHORITY_PENDING throughout. POSTED is a proposed explicit checkpoint between PAYMENT_CONFIRMED and RECONCILED, reflecting SRS step 11 and V2 pp. 3, 12–14. Treat AWAITING AGREEMENT on V2 p. 31 as a UI label under APPROVED.

| From → To | Authorized action and evidence |
| --- | --- |
| DRAFT → SUBMITTED | Requester submits immutable revision with company pair, amount/currency, purpose, evidence and submission-time policy snapshot |
| SUBMITTED → FINANCE_REVIEWED | Finance reviewer records validation, classification proposal and findings |
| FINANCE_REVIEWED → AUTHORITY_PENDING | Scoped finance routing freezes applicable approved policy version and required votes |
| AUTHORITY_PENDING → APPROVED | Server records final eligible vote under lock and verifies policy quorum |
| AUTHORITY_PENDING → REJECTED | Eligible refusal under configured rule, with signed-in actor and reason |
| APPROVED → AGREEMENT_COMPLETE | Authorized legal verifier validates signatures and exact document revision, and verifies applicable legal formalities |
| AGREEMENT_COMPLETE → PAYMENT_CONFIRMED | Treasury reviewer verifies settlement evidence, bank match keys and amount |
| PAYMENT_CONFIRMED → POSTED | Accountant posts through native ERPNext and records posting references |
| POSTED → RECONCILED | Reconciler records statement match, difference resolution and evidence |
| DRAFT / SUBMITTED / FINANCE_REVIEWED / AUTHORITY_PENDING → CANCELLED | Scoped withdrawal or authorized cancellation under policy, reason retained |

Rejected and cancelled revisions are terminal. Resubmission uses a linked new revision with fresh evidence and votes. Post-approval cancellation or voiding needs an approved legal/finance policy. Freeze transitions if unresolved. Payment failure retains AGREEMENT_COMPLETE and logs the attempted settlement evidence; ambiguous settlement requires investigation before retry. Posting failure retains PAYMENT_CONFIRMED with a recoverable attempt record. Reconciliation mismatch retains POSTED and opens an exception until cleared. Correct confirmed or posted activity through an authorized linked correction or reversal. No bank transfer capability is specified.

Immutable successful transition events record previous/new state, actor, policy, resource revision and evidence. Use [approval concurrency rules](approval-policy-contract.md).

The SRS funding sequence expects a signed appropriate agreement. Any agreement exemption would require an explicit approved requirements and legal decision. Capture repayment or settlement obligations and track them as linked records. V2 p. 13 shows sequential voting for illustration. Approval order and rejection eligibility remain policy decisions. Only reconciled items appear as settled in the executive view; payment and posting states remain independently visible with evidence.
