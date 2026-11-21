# Continuity revisions and prospective CRM audit

Sources: SRS §20–21 (continuity and controlled versions), §13 (CRM), existing traceability modules 20/21/13 and the 21 November checkpoint's explicit gaps. Synthetic development only; these are completed feature slices, not whole-phase acceptance.

## Continuity

Existing `Aintrix Continuity Record` gained four source-only fields through supported Bench migrate: unique `supersedes`, `revision_reason`, server `version_number` and `recorded_at`. No duplicate plan master was introduced. New records are immutable and deletion is denied. Revise the latest record with a reason, retaining Company, critical-process title and native Project. Reference locking plus a unique link prevents branching successors. Recovery owner, dependencies, review and exercise evidence may change in the new record; the predecessor remains unchanged. Legacy rows retain unknown version/timestamp rather than receiving invented history. A revision of an unnumbered legacy row begins at recorded version 1.

Native form actions Record Plan Revision, View Replacement and Plan History expose the chain and authorized CSV/XLSX. History reports current exercise evidence and due-review state but explicitly does not evaluate business readiness. Company-scoped Command Centre due-review counts exclude superseded plans; the count's drill-down filters match its effective rows. Native Home totals still count records/history, not independently evaluated readiness.

Bench 1/1 and Desk browser PASS for revision/exercise entry, original persistence, silent-edit/deletion denial, duplicate successor/Company/reason validation, history, downloads and Guest/restricted denial. The history dialog passed a scoped Axe scan and actual Tab/Escape checks. Exhaustive concurrency and assistive-technology coverage are not claimed.

## CRM

Source-only `after_migrate` creates the supported native Lead `track_changes=1` Property Setter after checking actual disposable database identity, installed apps and muted mail. It is idempotent and does not execute on baseline/recovery sites. The protected baseline remains unmodified with Lead tracking disabled. The restored source configuration includes the Property Setter and was verified there.

CRM Qualification History reads actual native Version status/owner changes using an event-date interval, Company and optional **current** Lead owner. Recorded actors are separate from current ownership. Monthly values count observed status transitions, not conversions or rates. CSV/XLSX use normal report authorization; native Lead detail links retain permissions. Prior history remains explicitly incomplete. The configuration creation timestamp is recorded evidence, not a warranty of exhaustive audit capture or reconstruction. Native permissions and source read restrictions remain unchanged.

Vendor Review suite now passes 4/4 including native tracked Lead updates. Commercial browser PASS for qualification edit, Version retrieval, dialog/source link, exports and role denial. The dialog passed scoped Axe and Tab/Escape checks. Conversion trends/revenue linkage beyond this recorded-event report remain incomplete.

## Recovery and rollback

Pre-migration retained backup: `aintrix-phase2-workflow.localhost-20261121_033825_044190`. Post-schema/config snapshot: `aintrix-phase2-workflow.localhost-20261121_035447_126973`; both have verified external private copies and manifests. The latter restored into new `aintrix-closure-recovery.localhost` with distinct DB credentials, muted mail and disabled scheduler/MCP. **34 table snapshots and 37 file hashes matched**, including native Property Setter state. Restored worker, Lead metadata, calendar calculations, continuity chain relationships, Desk login, nine module reads, private revision hash/download authorization and logout passed. Later browser fixtures are newer than this point.

Do not overwrite existing sites or delete backups/volumes. Preserve the new image and schema. For pre-change inspection, restore the earlier snapshot with its matching image into a distinct rollback site. Running pre-revision count logic against revised data can double-count historical plans. Reverting Lead tracking must not delete retained Version evidence. Production retention, continuity ownership/escalation, business access and independent security approval remain pending.
