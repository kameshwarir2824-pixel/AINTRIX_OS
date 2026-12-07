"""Inter-company funding: repayment schedules, settlement and balance reconciliation.

SRS references: section 7.4 (inter-company funding workflow steps 12-13).

An approved funding request is not proof of transfer, and an executed agreement
is not proof of payment, so balances here only move on RECORDED bank evidence.

Classifications:
- Loan: principal + simple interest, repaid by schedule.
- Advance: repaid in full, no interest, due on a date.
- Reimbursement / Service payment: settled once against the underlying claim.
- Equity contribution: never repaid; excluded from receivable balances.
- Other reviewed category: tracked, settled manually.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Dict, Iterable, List, Optional, Sequence

CENT = Decimal("0.01")
REPAYABLE = {"Loan", "Advance"}
SETTLE_ONCE = {"Reimbursement", "Service payment", "Other reviewed category"}
NON_REPAYABLE = {"Equity contribution"}
ALL_CLASSES = REPAYABLE | SETTLE_ONCE | NON_REPAYABLE


def money(value) -> Decimal:
    return (value if isinstance(value, Decimal) else Decimal(str(value))).quantize(CENT, rounding=ROUND_HALF_UP)


class FundingError(ValueError):
    pass


@dataclass
class Installment:
    number: int
    due_date: date
    principal: Decimal
    interest: Decimal
    paid_principal: Decimal = Decimal("0.00")
    paid_interest: Decimal = Decimal("0.00")

    @property
    def due(self) -> Decimal:
        return money(self.principal + self.interest)

    @property
    def outstanding(self) -> Decimal:
        return money(self.due - self.paid_principal - self.paid_interest)


@dataclass(frozen=True)
class BankPayment:
    reference: str  # UTR / bank reference: duplicates are rejected
    paid_on: date
    amount: Decimal
    evidence_hash: str = ""  # SHA-256 of uploaded bank evidence, required


@dataclass
class FundingAccount:
    request_id: str
    classification: str
    lender: str
    borrower: str
    principal: Decimal
    transferred: bool = False  # True only after bank evidence of the original transfer
    annual_rate_pct: Decimal = Decimal("0")
    start: Optional[date] = None
    schedule: List[Installment] = field(default_factory=list)
    payments: List[BankPayment] = field(default_factory=list)

    @property
    def interest_free(self) -> bool:
        return self.annual_rate_pct == 0


def _add_months(d: date, months: int) -> date:
    month_index = d.month - 1 + months
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    day = min(d.day, [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
                      31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
    return date(year, month, day)


def build_schedule(account: FundingAccount, installments: int = 1, frequency_months: int = 1) -> List[Installment]:
    """Equal-principal schedule with simple interest on the declining balance."""
    if account.classification not in REPAYABLE:
        raise FundingError(f"{account.classification} has no repayment schedule")
    if not account.transferred:
        raise FundingError("Cannot schedule repayment before the transfer is evidenced by the bank")
    if installments < 1 or frequency_months < 1 or account.start is None:
        raise FundingError("installments, frequency_months and start date are required")
    principal = money(account.principal)
    base = (principal / installments).quantize(CENT, rounding=ROUND_HALF_UP)
    remaining = principal
    rows: List[Installment] = []
    for i in range(1, installments + 1):
        part = remaining if i == installments else base
        interest = money(remaining * account.annual_rate_pct / Decimal(100) * Decimal(frequency_months) / Decimal(12))
        rows.append(Installment(i, _add_months(account.start, frequency_months * i), part, interest))
        remaining = money(remaining - part)
    account.schedule = rows
    return rows


def apply_payment(account: FundingAccount, payment: BankPayment) -> Dict[str, Decimal]:
    """Apply a bank-evidenced payment: oldest installment first, interest before principal."""
    if account.classification in NON_REPAYABLE:
        raise FundingError("Equity contributions are not repaid")
    if not account.transferred:
        raise FundingError("No repayment can be recorded before the original transfer is evidenced")
    if not payment.evidence_hash:
        raise FundingError("Bank evidence hash is required")
    if any(p.reference == payment.reference for p in account.payments):
        raise FundingError(f"Duplicate bank reference {payment.reference}")
    amount = money(payment.amount)
    if amount <= 0:
        raise FundingError("Payment must be positive")
    if amount > outstanding(account):
        raise FundingError("Payment exceeds outstanding balance; record an overpayment as a separate refund")

    left = amount
    applied_interest = applied_principal = Decimal("0.00")
    for inst in account.schedule:
        if left <= 0:
            break
        if inst.outstanding <= 0:
            continue
        i_due = money(inst.interest - inst.paid_interest)
        take_i = min(left, i_due)
        inst.paid_interest = money(inst.paid_interest + take_i)
        left = money(left - take_i)
        p_due = money(inst.principal - inst.paid_principal)
        take_p = min(left, p_due)
        inst.paid_principal = money(inst.paid_principal + take_p)
        left = money(left - take_p)
        applied_interest += take_i
        applied_principal += take_p
    if left > 0:  # unscheduled classifications (Advance without schedule, Reimbursement, ...)
        applied_principal += left
    account.payments.append(payment)
    return {"interest": money(applied_interest), "principal": money(applied_principal)}


def paid_total(account: FundingAccount) -> Decimal:
    return money(sum((money(p.amount) for p in account.payments), Decimal("0")))


def outstanding(account: FundingAccount) -> Decimal:
    """Amount still owed by the borrower. Zero for equity and for untransferred requests."""
    if account.classification in NON_REPAYABLE or not account.transferred:
        return Decimal("0.00")
    if account.schedule:
        return money(sum((i.outstanding for i in account.schedule), Decimal("0")))
    return money(max(money(account.principal) - paid_total(account), Decimal("0")))


def overdue_installments(account: FundingAccount, today: date) -> List[Installment]:
    return [i for i in account.schedule if i.due_date < today and i.outstanding > 0]


def status(account: FundingAccount, today: date) -> str:
    if not account.transferred:
        return "NOT_TRANSFERRED"
    if account.classification in NON_REPAYABLE:
        return "NOT_REPAYABLE"
    if outstanding(account) == 0:
        return "SETTLED"
    return "OVERDUE" if overdue_installments(account, today) else "ACTIVE"


@dataclass
class Balance:
    lender: str
    borrower: str
    receivable: Decimal

    def key(self):
        return (self.lender, self.borrower)


def pairwise_balances(accounts: Iterable[FundingAccount]) -> Dict[tuple, Decimal]:
    """Outstanding receivable per (lender, borrower) pair."""
    out: Dict[tuple, Decimal] = {}
    for a in accounts:
        owed = outstanding(a)
        if owed:
            out[(a.lender, a.borrower)] = money(out.get((a.lender, a.borrower), Decimal("0")) + owed)
    return out


def reconcile(accounts: Sequence[FundingAccount], lender_books: Dict[tuple, Decimal],
              borrower_books: Dict[tuple, Decimal]) -> List[Dict]:
    """Compare what the lender shows as receivable and the borrower as payable with the engine.

    Returns one finding per mismatching pair; an empty list means the three views agree.
    Group consolidation must not net these off until every pair reconciles.
    """
    expected = pairwise_balances(accounts)
    findings: List[Dict] = []
    for pair in sorted(set(expected) | set(lender_books) | set(borrower_books)):
        e = expected.get(pair, Decimal("0.00"))
        l = money(lender_books.get(pair, Decimal("0")))
        b = money(borrower_books.get(pair, Decimal("0")))
        if not (e == l == b):
            findings.append({"lender": pair[0], "borrower": pair[1], "engine": e, "lender_books": l,
                             "borrower_books": b, "difference_lender": money(l - e),
                             "difference_borrower": money(b - e)})
    return findings
