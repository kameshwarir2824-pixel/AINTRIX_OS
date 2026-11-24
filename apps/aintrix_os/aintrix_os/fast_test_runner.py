import sys
import time
import unittest
import frappe

def run_all(fast=False):
    """
    Fast consolidated test runner for AINTRIX OS.
    Runs all 16 integration test suites in a single Frappe session without rebooting bench 16 times.
    """
    modules = [
        "aintrix_os.test_cross_module_regression_16_workflows",
        "aintrix_os.test_milestone23_architecture_security_qa"
    ]
    if not fast:
        modules.extend([
            "aintrix_os.test_counterparty_portal",
            "aintrix_os.test_signing_governance",
            "aintrix_os.test_agreement_lifecycle",
            "aintrix_os.test_authority_governance",
            "aintrix_os.test_command_centre",
            "aintrix_os.test_commercial_governance",
            "aintrix_os.test_enterprise_governance",
            "aintrix_os.test_finance_governance",
            "aintrix_os.test_financial_import",
            "aintrix_os.test_funding_governance",
            "aintrix_os.test_lab_governance",
            "aintrix_os.test_operations_governance",
            "aintrix_os.test_strategy_governance",
            "aintrix_os.test_two_verified_entities_architecture"
        ])

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for mod_name in modules:
        __import__(mod_name)
        mod = sys.modules[mod_name]
        suite.addTests(loader.loadTestsFromModule(mod))

    print("=" * 72)
    print(f"AINTRIX OS — Consolidated Test Runner ({len(modules)} modules, {suite.countTestCases()} test cases)")
    print(f"Site: {frappe.local.site}")
    print("=" * 72)
    t0 = time.time()
    runner = unittest.TextTestRunner(verbosity=1)
    result = runner.run(suite)
    elapsed = time.time() - t0
    print("-" * 72)
    print(f"Ran {result.testsRun} tests across {len(modules)} modules in {elapsed:.2f}s")
    if not result.wasSuccessful():
        print(f"FAILED: {len(result.failures)} failures, {len(result.errors)} errors")
        sys.exit(1)
    print("ALL TESTS PASSED SUCCESSFULLY")
    return True

if __name__ == "__main__":
    is_fast = "--fast" in sys.argv
    run_all(fast=is_fast)
