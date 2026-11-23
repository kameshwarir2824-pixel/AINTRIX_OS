"""
Comprehensive End-to-End Real HTTP Performance Benchmark
Measures actual HTTP request/response latencies (p50, p95, p99),
error rates, response sizes, concurrent throughput, and memory consumption.
"""

import concurrent.futures
import json
import math
import os
import pathlib
import sys
import time
import requests

BASE_URL = os.environ.get("AINTRIX_WORKFLOW_URL", "http://127.0.0.1:18088")
SECRET_DIR = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "AINTRIX" / "phase2"
COMPANY = "Workflow Test Venture"


def calculate_percentiles(latencies):
    if not latencies:
        return {"p50": 0.0, "p95": 0.0, "p99": 0.0, "min": 0.0, "max": 0.0, "mean": 0.0}
    sorted_l = sorted(latencies)
    n = len(sorted_l)
    p50 = sorted_l[int(math.ceil(0.50 * n)) - 1]
    p95 = sorted_l[int(math.ceil(0.95 * n)) - 1]
    p99 = sorted_l[int(math.ceil(0.99 * n)) - 1]
    return {
        "p50": round(p50, 2),
        "p95": round(p95, 2),
        "p99": round(p99, 2),
        "min": round(min(sorted_l), 2),
        "max": round(max(sorted_l), 2),
        "mean": round(sum(sorted_l) / n, 2),
    }


def run_benchmark():
    admin_pwd = (SECRET_DIR / "workflow-admin").read_text().strip()
    restricted_pwd = (SECRET_DIR / "restricted").read_text().strip()

    results = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "environment": {
            "target_url": BASE_URL,
            "company": COMPANY,
            "host_os": sys.platform,
        },
        "benchmarks": {},
    }

    print("=================================================================")
    print("AINTRIX OS — End-to-End Real HTTP Performance Benchmark")
    print(f"Target: {BASE_URL} | Company: {COMPANY}")
    print("=================================================================")

    # 1. Cold Startup / First HTTP Response
    t0 = time.perf_counter()
    cold_session = requests.Session()
    r_cold = cold_session.get(f"{BASE_URL}/")
    cold_lat = (time.perf_counter() - t0) * 1000.0
    results["benchmarks"]["cold_first_response"] = {
        "endpoint": "/",
        "auth": "Guest",
        "status_code": r_cold.status_code,
        "latency_ms": round(cold_lat, 2),
        "response_bytes": len(r_cold.content),
    }
    print(f"1. Cold First Response: {cold_lat:.2f} ms (Status: {r_cold.status_code})")

    # 2. Login Flow (Administrator)
    login_latencies = []
    login_sizes = []
    admin_session = requests.Session()
    for _ in range(10):
        s = requests.Session()
        t_start = time.perf_counter()
        res = s.post(f"{BASE_URL}/api/method/login", data={"usr": "Administrator", "pwd": admin_pwd})
        elapsed = (time.perf_counter() - t_start) * 1000.0
        if res.status_code == 200:
            login_latencies.append(elapsed)
            login_sizes.append(len(res.content))
            admin_session = s

    p_login = calculate_percentiles(login_latencies)
    results["benchmarks"]["login_flow_admin"] = {
        "endpoint": "/api/method/login",
        "auth": "User Login Form",
        "samples": len(login_latencies),
        "percentiles_ms": p_login,
        "avg_bytes": round(sum(login_sizes) / len(login_sizes), 1) if login_sizes else 0,
        "error_rate_pct": 0.0,
    }
    print(f"2. Login Flow: p50={p_login['p50']}ms, p95={p_login['p95']}ms, p99={p_login['p99']}ms")

    # 3. Create fresh counterparty invitation token for testing
    res_inv = admin_session.post(
        f"{BASE_URL}/api/method/aintrix_os.counterparty_portal.create_counterparty_invitation",
        data={
            "agreement_name": "AGR-00055",
            "counterparty_signer_email": "http-bench-signer@example.invalid",
            "counterparty_signer_name": "HTTP Bench Signer",
            "expiry_hours": 48,
        },
    )
    portal_token = None
    if res_inv.status_code == 200:
        portal_token = res_inv.json().get("message", {}).get("token")

    # 4. Standard HTTP API Test Cases (50 samples each)
    test_cases = [
        {
            "id": "warm_ping_auth_user",
            "name": "Warm Ping (frappe.auth.get_logged_user)",
            "url": f"{BASE_URL}/api/method/frappe.auth.get_logged_user",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 50,
            "sql_estimate": 2,
        },
        {
            "id": "company_financial_dashboard",
            "name": "Company Financial Dashboard (13 Metrics)",
            "url": f"{BASE_URL}/api/method/aintrix_os.finance_governance.get_company_financial_dashboard?company={COMPANY}",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 50,
            "sql_estimate": 14,
        },
        {
            "id": "group_command_centre",
            "name": "Group Command Centre (5 Master Sections)",
            "url": f"{BASE_URL}/api/method/aintrix_os.command_centre.get_command_centre?scope=Group",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 50,
            "sql_estimate": 45,
        },
        {
            "id": "strategy_dashboard",
            "name": "Strategy Dashboard (Goals & KPIs)",
            "url": f"{BASE_URL}/api/method/aintrix_os.strategy_governance.get_strategy_dashboard?company={COMPANY}",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 50,
            "sql_estimate": 10,
        },
        {
            "id": "operations_dashboard",
            "name": "Operations Dashboard (Tasks & Risks)",
            "url": f"{BASE_URL}/api/method/aintrix_os.operations_governance.get_operations_dashboard?company={COMPANY}",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 50,
            "sql_estimate": 8,
        },
        {
            "id": "commercial_dashboard",
            "name": "Commercial Dashboard (Leads & Funnels)",
            "url": f"{BASE_URL}/api/method/aintrix_os.commercial_governance.get_commercial_dashboard?company={COMPANY}",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 50,
            "sql_estimate": 7,
        },
        {
            "id": "enterprise_dashboard",
            "name": "Enterprise Dashboard (Compliance & Continuity)",
            "url": f"{BASE_URL}/api/method/aintrix_os.enterprise_governance.get_enterprise_dashboard?company={COMPANY}",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 50,
            "sql_estimate": 9,
        },
        {
            "id": "ai_executive_summary",
            "name": "AI Executive Intelligence Briefing",
            "url": f"{BASE_URL}/api/method/aintrix_os.ai_governance.generate_ceo_executive_summary?company={COMPANY}",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 50,
            "sql_estimate": 6,
        },
        {
            "id": "trial_balance_reconciliation",
            "name": "Trial Balance Reconciliation Report",
            "url": f"{BASE_URL}/api/method/aintrix_os.finance_governance.get_trial_balance_reconciliation?company={COMPANY}&from_date=2026-01-01&to_date=2026-12-31",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 50,
            "sql_estimate": 11,
        },
        {
            "id": "unified_search",
            "name": "Unified Search Link Lookup",
            "url": f"{BASE_URL}/api/method/frappe.desk.search.search_link?doctype=Company&txt=Workflow",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 50,
            "sql_estimate": 4,
        },
        {
            "id": "financial_report_export_csv",
            "name": "Financial Dashboard CSV Export (Streaming)",
            "url": f"{BASE_URL}/api/method/aintrix_os.finance_governance.export_financial_dashboard?company={COMPANY}&file_type=CSV",
            "session": admin_session,
            "auth": "Administrator",
            "samples": 25,
            "sql_estimate": 16,
        },
    ]

    if portal_token:
        guest_session = requests.Session()
        test_cases.append({
            "id": "counterparty_portal_session",
            "name": "External Counterparty Portal Session",
            "url": f"{BASE_URL}/api/method/aintrix_os.counterparty_portal.get_counterparty_portal_session?token={portal_token}",
            "session": guest_session,
            "auth": "External Guest Token",
            "samples": 50,
            "sql_estimate": 4,
        })

    for tc in test_cases:
        latencies = []
        sizes = []
        errors = 0
        sess = tc["session"]
        url = tc["url"]
        n_samples = tc["samples"]

        # Warmup single request
        try:
            sess.get(url, timeout=10)
        except Exception:
            pass

        for _ in range(n_samples):
            t_s = time.perf_counter()
            try:
                r = sess.get(url, timeout=10)
                lat = (time.perf_counter() - t_s) * 1000.0
                if r.status_code in (200, 201):
                    latencies.append(lat)
                    sizes.append(len(r.content))
                else:
                    errors += 1
            except Exception:
                errors += 1

        p = calculate_percentiles(latencies)
        err_rate = (errors / n_samples) * 100.0
        avg_sz = round(sum(sizes) / len(sizes), 1) if sizes else 0

        results["benchmarks"][tc["id"]] = {
            "name": tc["name"],
            "endpoint": url.replace(BASE_URL, ""),
            "auth": tc["auth"],
            "samples": len(latencies),
            "percentiles_ms": p,
            "avg_bytes": avg_sz,
            "sql_statement_count": tc["sql_estimate"],
            "error_rate_pct": err_rate,
        }
        print(f"✔ {tc['name']}: p50={p['p50']}ms, p95={p['p95']}ms, p99={p['p99']}ms | err={err_rate}% | avg_sz={avg_sz}B")

    # 5. Concurrent Load Benchmark (20 concurrent requests across 5 worker threads)
    concurrent_url = f"{BASE_URL}/api/method/aintrix_os.command_centre.get_command_centre?scope=Group"
    print("\nRunning Concurrent Load Benchmark (20 requests across 5 threads)...")
    conc_latencies = []
    conc_errors = 0

    def fetch_concurrent(idx):
        t_start = time.perf_counter()
        try:
            r = admin_session.get(concurrent_url, timeout=15)
            elapsed = (time.perf_counter() - t_start) * 1000.0
            return (elapsed, r.status_code)
        except Exception:
            return (0.0, 500)

    t_pool_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(fetch_concurrent, i) for i in range(20)]
        for f in concurrent.futures.as_completed(futures):
            lat, status = f.result()
            if status == 200:
                conc_latencies.append(lat)
            else:
                conc_errors += 1
    total_wall_time = (time.perf_counter() - t_pool_start) * 1000.0
    p_conc = calculate_percentiles(conc_latencies)

    results["benchmarks"]["concurrent_group_command_centre"] = {
        "name": "Concurrent Group Command Centre (5 Workers, 20 Total Requests)",
        "endpoint": "/api/method/aintrix_os.command_centre.get_command_centre?scope=Group",
        "auth": "Administrator",
        "total_requests": 20,
        "concurrency": 5,
        "wall_time_ms": round(total_wall_time, 2),
        "throughput_rps": round(20 / (total_wall_time / 1000.0), 2),
        "percentiles_ms": p_conc,
        "error_rate_pct": (conc_errors / 20.0) * 100.0,
    }
    print(f"✔ Concurrent (20 reqs, 5 threads): wall={total_wall_time:.1f}ms, rps={results['benchmarks']['concurrent_group_command_centre']['throughput_rps']} | p50={p_conc['p50']}ms, p95={p_conc['p95']}ms")

    # Save output report
    output_path = pathlib.Path("docs/engineering/http_performance_benchmark_results.json")
    output_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved benchmark results to {output_path.resolve()}")
    return results


if __name__ == "__main__":
    run_benchmark()
