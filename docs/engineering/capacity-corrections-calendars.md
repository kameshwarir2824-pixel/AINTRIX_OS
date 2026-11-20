# Capacity corrections and explicit calendars

Synthetic source site only; Administrator-only engineering. Native Company, Employee, Department and Project remain authoritative masters. Hours continue to mean hours per calendar day across inclusive endpoints.

## Allocation corrections

Four fields extend Capacity Allocation: `supersedes` (unique Link), `correction_reason`, server `recorded_at`, and immutable `calculation_snapshot`. Person allocation rows remain immutable. A new correction references the current replacement and retains Company, Employee, Project, recorded Department and exact date interval. Daily hours may change within the existing overlap/capacity constraints; a zero allocation correction cancels allocated hours without erasing recorded capacity/history. No backward rewriting or destructive cancellation occurs.

Employee row locking serializes overlap checks. Reference locking and a unique database constraint prohibit branching replacements. Historical Department is retained even after a native Employee transfer. Existing legacy rows are not given invented historical snapshots or timestamps.

Organization and calendar calculations select effective records by excluding referenced predecessors. Organization API exposes both effective project windows and full `allocation_history` with replacement/effective labels. The Desk form provides Record Correction and View Replacement actions. Raw register exports contain historical events: never sum them as effective capacity. Command Centre counts are explicitly labeled history events.

## Working calendars

`Aintrix Working Calendar` and its child `Aintrix Calendar Day` are new source-only DocTypes. Native Holiday List does not represent explicit available person-hours or immutable capacity versions; native Employee/Department masters are reused. Calendar scope is one Employee, a Department aggregate, or a Company aggregate. Scope is fixed across versions. A selected calendar is a synthetic recorded scenario, not an approved organizational scheduling policy.

Every recorded date carries explicit nonnegative hours, with a 24-hour limit only for person scope. Aggregate scopes represent total person-hours and may exceed 24. Exceptions require notes. Duplicate dates and out-of-interval rows are rejected. Unlisted dates are unknown; recorded zero is known zero. No eight-hour default, recurring workweek, holiday inheritance, scope precedence or automatic application to allocation limits is assumed.

Versions retain identifier/scope/effective interval, reference the previous version uniquely, and receive server version numbers/timestamps. Saved parents and direct child writes/deletions are prohibited through normal Document lifecycle APIs. Native Desk tables allow entry of new versions. Inspect Availability provides a labeled, scrollable date table, known/unknown/conflict indicators and authorized CSV/XLSX. Company/Department comparison is for the explicitly selected aggregate calendar; calendars are not automatically summed or inherited.

Availability compares effective person allocations on each inclusive date with selected recorded capacity. Unknown capacity produces unknown remaining hours/conflict status, not false availability. Reporting is bounded to 366 dates. Selection of historical versions is explicit and displays the replacement reference. Public attachment creation is rejected before File bytes are written. No external notifications are sent.

## Migration, testing and recovery

Source-only Bench migrate added four allocation fields, one parent and one child table. Protected baseline was not migrated and retains DMA/DMB/DMG. Bench covers fractional/inclusive overlaps, transfers, effective corrections, zero correction, preserved originals, immutable calendar versions/day rows, duplicates and unknown/zero states. Playwright covers correction entry/save, calendar versions, availability dialog, exports, Company rejection, public-file rejection and denied users. The Home has 24 authorized module links; the negative authorization suite now includes 16 record types.

Retained snapshot directory `aintrix-phase2-workflow.localhost-20261120_171223_622112` was restored to new `aintrix-capacity-calendar-recovery.localhost`, migrated and compared: **33 table snapshots and 30 file hashes matched**. Independent DB credential/schema, muted mail, disabled restored scheduler/MCP, worker read, restored authentication, private revision hash/download authorization, native Calendar form, eight module record reads and logout passed. Backend/worker restart and repeated restored browser checks passed. Temporary loopback 18089 frontend was stopped; the development scheduler was re-enabled. The backup is also copied outside Docker under the private local lab directory.

Rollback: preserve all rows, fields, files and volumes. **Do not run pre-correction calculation code against corrected data**, as it would double-count predecessors. To inspect the previous milestone, restore the retained pre-capacity snapshot into a separate rollback site with the matching previous app image. Never overwrite the active source or protected baseline. Current recovery remains engineering evidence, not independent DR certification.

Remaining: recurring-calendar rules, approved inheritance/scheduling policy, expanded availability rollups, calendar/Command Centre drill-down integration and additional concurrency/edge coverage. Whole Phase 14 remains partial.
