# Command Centre query attribution — 20 November 2026

## Capacity/calendar milestone rerun

After schema migration and service recreation, a fresh process with partially populated shared metadata cache made 255 calls: 211 metadata, 43 report/compilation, 1 permission. Explicit cache clearing produced 410 calls: 364 metadata, 45 report/compilation, 1 permission. Warm repeat remained 42. Instrumented times were 467.7, 545.7 and 48.5 ms respectively. These are profile observations, not HTTP latency measurements.

The separate 100-sample-per-scenario tracemalloc benchmark started with 25 issue rows and 43 person allocation **history** rows, including corrections. First-process request: 210.7 ms and 44 SQL. Warm Company p50/p95/p99: **50.7/71.7/90.9 ms**, 42 SQL, 4,822 bytes, 86.15 MiB RSS high-water. Group: **69.7/111.0/127.0 ms**, 42–43 SQL, 8,620 bytes. Expanded plus 120 rollback-only risks: **57.3/104.2/127.2 ms**, 42 SQL, 4,824 bytes, 115.42 MiB RSS. Warm Python traced peaks: 6.59, 6.61 and 20.47 MiB. Fixtures rolled back. Different fixture/cache conditions prevent treating differences from the earlier run as an optimization result. Current counter labels explicitly describe allocation history events.

Frappe 16.56.0, ERPNext 16.55.0, local Docker Desktop/MariaDB, disposable source site. Existing Command Centre has 20 panels. No production SLA or optimization claim is made. Profile timings include Python frame inspection; they are not latency benchmarks. No SQL parameters, credentials or record bodies were logged.

`profile_command_queries.py`, run in a new connected Bench Python process:

| Cache/process condition | SQL calls | Attribution | Instrumented ms |
| --- | --- | --- | --- |
| First process call after connect/set_user, shared metadata cached | 44 | 43 report/query-compilation paths; 1 permission path | 584.3 |
| Site cache explicitly cleared | 409 | 363 metadata-loading; 45 report/query-compilation; 1 permission | 584.8 |
| Warm repeat | 42 | Report/query-compilation paths | 44.3 |

Cold metadata tables included DocType Action/Link/State (52 each), DocType (30), DocField/information_schema/DocPerm (28 each), and Custom Field (24). Categories reflect observed Python call stacks, not an assumption that all cold work is caching. Initialization before the wrapped call is excluded. Process initialization and an HTTP browser boot were not profiled by this harness. The earlier 341-call observation is historical; the new measurement does not reproduce that exact cache state.

`measure_integrated_command.py`, separate non-stack-profiled run with Python tracemalloc and MariaDB Questions counts. Each warm scenario had 100 stable samples. Starting fixtures: 13 Operations Issue rows and 18 person allocation windows. The expanded scenario inserted 120 risks in a rollback-only transaction; none persisted. Co-located local development services were running.

| Scenario | p50 / p95 / p99 ms | SQL | Response bytes | RSS high-water MiB |
| --- | --- | --- | --- | --- |
| Warm Company | 58.0 / 104.6 / 115.3 | 42 | 4,815 | 86.26 |
| Warm Group, recorded-date window | 72.2 / 136.2 / 165.4 | 42–43 | 8,613 | 86.26 |
| Warm Company plus 120 rollback-only risks | 86.7 / 179.1 / 194.6 | 42 | 4,817 | 112.07 |

First-process measured request: 192.7 ms, 44 SQL, 6.78 MiB Python traced peak. Warm traced peaks: 6.60, 6.62 and 18.46 MiB. Timings from the stack profiler and tracemalloc harness are not directly comparable. No cache of private results was introduced. The measured extra SQL after cache clearing originates predominantly in supported Frappe metadata loading; changing framework caching without further evidence is unwarranted.

Reproduce from the Bench sites directory by piping each repository script into the Bench virtualenv Python, as documented in the execution ledger. Keep credentials outside Git. The performance harness now calls the database/site identity preflight before rollback-only fixture writes.
