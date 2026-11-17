"""Pure arithmetic for diagnostic comparisons, independent of ledger writes."""

from decimal import Decimal


def expense_variance(budget, amount, entries):
    budget = Decimal(str(budget))
    if not budget.is_finite() or budget < 0 or not isinstance(entries, int) or entries < 0:
        raise ValueError("Finite nonnegative budget and integer entry count required")
    if not entries:
        return {"actual": None, "variance": None, "variance_percent": None}
    actual = Decimal(str(amount))
    if not actual.is_finite():
        raise ValueError("Finite ledger aggregate required")
    variance = actual - budget
    return {"actual": actual, "variance": variance,
            "variance_percent": variance / budget * 100 if budget else None}
