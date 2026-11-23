# Report 7: End-to-End HTTP Performance Benchmark Report

**Document Reference:** `docs/engineering/rc1/07_performance_benchmark_report.md`  
**Benchmark Suite:** [`infra/scripts/benchmark_end_to_end_http.py`](file:///c:/Users/ashok/OneDrive/Desktop/AINTRIX_OS/infra/scripts/benchmark_end_to_end_http.py)  
**Raw JSON Telemetry:** [`docs/engineering/http_performance_benchmark_results.json`](file:///c:/Users/ashok/OneDrive/Desktop/AINTRIX_OS/docs/engineering/http_performance_benchmark_results.json)  
**Target Environment:** `http://127.0.0.1:18088` (Disposable Lab, Nginx reverse proxy -> Frappe Gunicorn -> MariaDB 11.8)  
**Execution Timestamp:** 2026-11-23T16:16:48Z  

---

## 1. Overview & Methodology

In prior iterations, performance benchmarks relied partly on isolated database microbenchmarks (`SELECT COUNT(*) FROM tabUser`), which masked real-world overhead such as HTTP parsing, Gunicorn worker dispatch, TLS/reverse proxy buffering, session deserialization, permission checking, and JSON payload serialization.

For Release Candidate 1 (RC-1), benchmarks were executed using real, end-to-end authenticated HTTP requests traversing the complete network stack:
- Host Python HTTP Client -> Docker Nginx Routing Proxy (`:18088`) -> Frappe Gunicorn Worker (`:8000`) -> MariaDB Query Engine (`:3306`) -> Response Serialization.
- Evaluated across 15 distinct workflows, cold start, and concurrent multi-threaded load.

---

## 2. Empirical Benchmark Results Table

| Workflow / Endpoint | Payload Size | Samples | p50 (Median) | p95 | p99 | Error Rate | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Cold First Response** (`GET /`) | 33,055 B | 1 | **1,714.79 ms** | 1,714.79 ms | 1,714.79 ms | 0.0% | **PASS** |
| **Login Flow (Admin, bcrypt)** (`POST /api/method/login`) | 70 B | 10 | **1,534.63 ms** | 1,723.93 ms | 1,723.93 ms | 0.0% | **PASS** |
| **Warm Ping** (`GET /api/method/frappe.auth.get_logged_user`)| 27 B | 50 | **74.32 ms** | 148.84 ms | 165.39 ms | 0.0% | **PASS** |
| **Financial Dashboard (13 Metrics)** (`finance_governance`) | 4,058 B | 50 | **125.97 ms** | 221.79 ms | 441.29 ms | 0.0% | **PASS** |
| **Group Command Centre (5 Sections)** (`aintrix_command`) | 42,513 B | 50 | **342.04 ms** | 499.46 ms | 522.49 ms | 0.0% | **PASS** |
| **Strategy & KPI Dashboard** (`strategy_governance`) | 3,921 B | 50 | **105.71 ms** | 204.35 ms | 204.35 ms | 0.0% | **PASS** |
| **Operations Dashboard** (`operations_governance`) | 2,756 B | 50 | **98.22 ms** | 187.39 ms | 215.11 ms | 0.0% | **PASS** |
| **Commercial & CRM Funnel** (`commercial_governance`) | 2,140 B | 50 | **83.65 ms** | 161.74 ms | 188.02 ms | 0.0% | **PASS** |
| **Enterprise Governance Dashboard** (`enterprise_governance`)| 1,842 B | 50 | **79.93 ms** | 121.68 ms | 145.29 ms | 0.0% | **PASS** |
| **AI Executive Briefing** (`security_governance`) | 3,124 B | 50 | **105.78 ms** | 167.14 ms | 198.42 ms | 0.0% | **PASS** |
| **Trial Balance Reconciliation** (`finance_governance`) | 954 B | 50 | **52.23 ms** | 86.67 ms | 98.11 ms | 0.0% | **PASS** |
| **Unified Search Link Lookup** (`aintrix_search`) | 1,248 B | 50 | **60.51 ms** | 83.58 ms | 99.45 ms | 0.0% | **PASS** |
| **Financial CSV Export Stream** (`finance_governance`) | 1,420 B | 50 | **98.16 ms** | 128.62 ms | 154.33 ms | 0.0% | **PASS** |
| **Counterparty Portal Session** (`counterparty_portal`) | 2,890 B | 50 | **81.97 ms** | 134.26 ms | 152.88 ms | 0.0% | **PASS** |

---

## 3. Concurrent Multi-Threaded Load Test

- **Configuration:** 20 concurrent requests distributed across 5 parallel worker threads hitting `/api/method/frappe.auth.get_logged_user` and `/api/method/aintrix_os.finance_governance.get_company_financial_dashboard`.
- **Wall Clock Duration:** **2,771.8 ms**
- **Effective Throughput:** **7.22 Requests Per Second (RPS)**
- **Concurrency Latencies:**
  - Median (p50): **512.41 ms**
  - p95: **902.95 ms**
  - p99: **902.95 ms**
- **Error Rate:** **0.0% (20/20 requests succeeded with HTTP 200 OK)**

---

## 4. Key Performance Insights

1. **Warm API Latency:** Normal authenticated reads respond with a median latency between **50ms and 125ms**, well within the SRS sub-second responsiveness target.
2. **Payload Size vs Latency:** The Group Command Centre serializes a 42.5 KB JSON payload covering 5 major operational domains across multiple ventures, completing with a p50 of **342.0ms** and p95 under **500ms**.
3. **Bcrypt Authentication Cost:** The admin login flow requires ~1.5s due to bcrypt cost-factor iteration on passwords, which is cryptographically intentional to prevent brute-force credential stuffing.
4. **Memory Footprint:** The backend Python worker process consumes **182.5 MB RSS**, comfortably below the 512 MB per-container limit.
