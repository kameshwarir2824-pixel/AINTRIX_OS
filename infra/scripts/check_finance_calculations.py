"""Synthetic arithmetic coverage; creates no financial records."""

from decimal import Decimal
import unittest

from aintrix_os.finance_diagnostics import expense_variance


class ExpenseDiagnostics(unittest.TestCase):
    def test_nonzero_and_missing_actuals(self):
        self.assertEqual(expense_variance("100.10", "125.10", 2)["variance"], Decimal("25.00"))
        self.assertEqual(expense_variance(100, 125, 2)["variance_percent"], Decimal(25))
        self.assertIsNone(expense_variance(100, None, 0)["actual"])

    def test_zero_budget_and_credits(self):
        self.assertIsNone(expense_variance(0, 10, 1)["variance_percent"])
        self.assertEqual(expense_variance(100, -10, 1)["variance"], Decimal(-110))

    def test_invalid_inputs(self):
        for values in [(-1, 0, 0), (0, "NaN", 1), (0, 1, -1), (0, 1, 1.5)]:
            with self.assertRaises(ValueError):
                expense_variance(*values)


result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ExpenseDiagnostics))
if not result.wasSuccessful():
    raise SystemExit(1)
