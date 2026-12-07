"""Budgets, variance control and cash-flow forecasting.

SRS references: section 8 (budgeting and forecasting).

- Budget vs actual per category, remaining budget, overspend and unplanned flags.
- Additional approval required when a limit is exceeded.
- Revisions are append-only with who authorised each.
- Forecast scenarios (best / expected / worst) and cash runway.
- Forecast numbers are ALWAYS labelled ESTIMATE; actuals are labelled ACTUAL.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Dict, List, Optional, Sequence

CENT = Decimal("0.01")
CATEGORIES = (
    "Payroll", "Rent", "Marketing", "Software", "Infrastructure", "Operations", "Travel",
    "Equipment", "Product development", "Legal and professional fees", "Other approved expenses",
)


def money(v) -> Decimal:
    return (v if isinstance(v, Decimal) else Decimal(str(v))).quantize(CENT, rounding=ROUND_HALF_UP)


class BudgetError(ValueError):
    pass


@dataclass(frozen=True)
class Revision:
    category: str
    old_limit: Decimal
    new_limit: Decimal
    authorised_by: str
    at: datetime
    reason: str


@dataclass
class Budget:
    entity: str
    period: str  # e.g. "2027-04" (monthly), "2027-Q2", "FY2027"
    limits: Dict[str, Decimal]
    revisions: List[Revision] = field(default_factory=list)
    overrun_tolerance_pct: Decimal = Decimal("0")

    def revise(self, category: str, new_limit, authorised_by: str, reason: str, at: datetime) -> Revision:
        if not authorised_by:
            raise BudgetError("A revision must record who authorised it")
        if category not in self.limits:
            raise BudgetError(f"{category} is not a budgeted category; add it through a new budget line")
        rev = Revision(category, money(self.limits[category]), money(new_limit), authorised_by, at, reason)
        self.limits[category] = rev.new_limit
        self.revisions.append(rev)
        return rev


def variance(budget: Budget, actuals: Dict[str, Decimal]) -> List[Dict]:
    """Per-category comparison. Unbudgeted spend is flagged as unplanned."""
    rows: List[Dict] = []
    for cat in sorted(set(budget.limits) | set(actuals)):
        limit = money(budget.limits.get(cat, 0))
        spent = money(actuals.get(cat, 0))
        planned = cat in budget.limits
        remaining = money(limit - spent)
        allowed = money(limit * (Decimal(100) + budget.overrun_tolerance_pct) / Decimal(100))
        rows.append({
            "category": cat, "label": "ACTUAL", "limit": limit, "spent": spent, "remaining": remaining,
            "utilisation_pct": (money(spent / limit * 100) if limit else None),
            "overspent": spent > limit, "unplanned": not planned and spent > 0,
            "needs_additional_approval": spent > allowed,
        })
    return rows


def check_expense(budget: Budget, actuals: Dict[str, Decimal], category: str, amount) -> Dict:
    """Decide whether a new expense can proceed within budget or needs additional approval."""
    amt = money(amount)
    if amt <= 0:
        raise BudgetError("Expense must be positive")
    limit = money(budget.limits.get(category, 0))
    after = money(actuals.get(category, 0)) + amt
    planned = category in budget.limits
    allowed = money(limit * (Decimal(100) + budget.overrun_tolerance_pct) / Decimal(100))
    ok = planned and after <= allowed
    reasons = []
    if not planned:
        reasons.append("Unplanned expense: category has no approved budget")
    elif after > allowed:
        reasons.append(f"Exceeds {category} limit by {money(after - limit)}")
    return {"within_budget": ok, "requires_additional_approval": not ok, "reasons": reasons,
            "projected_spend": after, "limit": limit}


@dataclass
class Scenario:
    name: str  # "best", "expected", "worst"
    collections_factor: Decimal  # multiplier on expected collections
    cost_factor: Decimal  # multiplier on variable costs
    collection_delay_months: int = 0


DEFAULT_SCENARIOS = (
    Scenario("best", Decimal("1.10"), Decimal("0.95"), 0),
    Scenario("expected", Decimal("1.00"), Decimal("1.00"), 0),
    Scenario("worst", Decimal("0.70"), Decimal("1.10"), 1),
)


@dataclass
class ForecastInputs:
    opening_cash: Decimal  # an ACTUAL bank balance
    monthly_collections: Sequence[Decimal]  # ESTIMATES, one per month ahead
    payroll: Sequence[Decimal]  # committed, per month
    fixed_costs: Sequence[Decimal]  # rent / overhead, per month
    variable_costs: Sequence[Decimal]
    debt_repayments: Sequence[Decimal]  # from funding schedules, per month


def forecast(inputs: ForecastInputs, scenario: Scenario) -> Dict:
    n = len(inputs.monthly_collections)
    for series in (inputs.payroll, inputs.fixed_costs, inputs.variable_costs, inputs.debt_repayments):
        if len(series) != n:
            raise BudgetError("All forecast series must cover the same number of months")
    cash = money(inputs.opening_cash)
    months: List[Dict] = []
    delayed = [Decimal("0")] * n
    for i, c in enumerate(inputs.monthly_collections):
        j = i + scenario.collection_delay_months
        if j < n:
            delayed[j] += money(c) * scenario.collections_factor
    first_negative: Optional[int] = None
    for i in range(n):
        inflow = money(delayed[i])
        outflow = money(inputs.payroll[i] + inputs.fixed_costs[i] + inputs.debt_repayments[i]
                        + inputs.variable_costs[i] * scenario.cost_factor)
        cash = money(cash + inflow - outflow)
        months.append({"month_index": i + 1, "label": "ESTIMATE", "inflow": inflow, "outflow": outflow,
                       "closing_cash": cash})
        if cash < 0 and first_negative is None:
            first_negative = i + 1
    return {"scenario": scenario.name, "opening_cash_label": "ACTUAL", "opening_cash": money(inputs.opening_cash),
            "months": months, "first_negative_month": first_negative, "closing_cash": cash}


def runway_months(opening_cash, monthly_net_burn) -> Optional[Decimal]:
    """Months of cash left at the current net burn; None when not burning cash."""
    burn = money(monthly_net_burn)
    if burn <= 0:
        return None
    return (money(opening_cash) / burn).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def all_scenarios(inputs: ForecastInputs, scenarios: Sequence[Scenario] = DEFAULT_SCENARIOS) -> List[Dict]:
    return [forecast(inputs, s) for s in scenarios]
