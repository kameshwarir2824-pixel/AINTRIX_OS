# Current synthetic-lab performance

Frappe 16.56.0 / ERPNext 16.55.0, local Docker Desktop, 20 Command Centre indicators. Source fixtures at the quiet run: 27 issues and 59 person-allocation history rows. The new effective-continuity filter adds one authorized query. No private-result cache or unverified optimization was introduced.

| Scenario | Samples | p50 / p95 / p99 ms | SQL | Payload bytes |
| --- | --- | --- | --- | --- |
| Warm Company | 100 | 53.5 / 85.2 / 100.3 | 43 | 4,949 |
| Warm Group prototype | 100 | 69.9 / 99.1 / 126.8 | 43–44 | 8,747 |
| Company +120 rollback-only risks | 100 | 51.6 / 76.4 / 90.4 | 43 | 4,951 |
| Authorized search | 30 | 9.7 / 14.0 / 19.7 | 17 | 4,317 |
| Qualification CSV | 30 | 4.8 / 8.3 / 8.4 | 4 | 259 |
| Short worker enqueue to observed completion | 20 | 255.6 / 307.2 / 359.7 | Not measured across processes | Count result checked |

Command timings use in-process Python tracemalloc and per-connection MariaDB Questions; search/export are also in-process, not HTTP. Worker polling is every 50 ms, includes queue/polling overhead, and the small-sample p99 is effectively the maximum. Guest and restricted native worker reads failed with PermissionError. Expanded risks rolled back. Company/Group process RSS high-water: 87.92 MiB; expanded: 114.19 MiB. Python traced peaks: 7.62/7.64/19.84 MiB. No production SLA follows from these measurements.

Fresh-process first request with partially populated shared cache: 307.7 ms, 108 SQL, 7.79 MiB traced peak. Separate stack profiler observed 45 calls first-process, 411 after explicit site-cache clearing (364 metadata, 46 report/compilation, one permission), and 43 warm. Instrumented cleared-cache call was 339.4 ms; warm was 36.9 ms. These profile times include stack inspection and are not directly comparable to the quiet benchmark. Full HTTP cold startup was not instrumented.

The first benchmark was mistakenly run concurrently with Bench regressions and is retained as a contended observation: Company 75.4/1029.6/1541.0 ms, Group 125.9/720.6/1260.6 ms, SQL ranges up to 326/328. It does not establish a quiet-runtime regression or improvement. Tests finished before the separate quiet run shown above. Different fixture/cache conditions prevent direct optimization claims against the earlier checkpoint.

Reproduce sequentially from Bench sites using `profile_command_queries.py`, `measure_integrated_command.py` and `measure_auxiliary_reports.py`. Do not run migrations/tests/cache-clearing concurrently with the quiet benchmark. Private JSONL evidence is outside Git.
