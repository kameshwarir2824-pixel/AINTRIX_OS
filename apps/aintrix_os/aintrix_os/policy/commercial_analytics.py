"""Customer pipeline conversion, revenue stages, vendor performance and quotation comparison.

SRS references: sections 13 and 14, acceptance tests 18 and 20.

- Booked revenue, invoiced revenue and cash received are DIFFERENT numbers; an opportunity
  is never counted as income.
- A vendor invoice alone never approves a purchase.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, List, Optional, Sequence

STAGES = ("NEW", "CONTACTED", "QUALIFIED", "MEETING", "PROPOSAL", "NEGOTIATION", "WON", "LOST", "ON_HOLD")
_ORDER = {s: i for i, s in enumerate(STAGES)}


class CommercialError(ValueError):
    pass


@dataclass
class Opportunity:
    opp_id: str
    entity: str
    value: Decimal
    stage: str = "NEW"
    stage_history: List[tuple] = field(default_factory=list)  # (stage, date)


def advance(opp: Opportunity, stage: str, on: date) -> None:
    if stage not in STAGES:
        raise CommercialError(f"Unknown stage {stage}")
    if opp.stage in ("WON", "LOST"):
        raise CommercialError("Closed opportunities cannot move; create a new one")
    opp.stage_history.append((opp.stage, on))
    opp.stage = stage


def conversion_report(opps: Sequence[Opportunity]) -> Dict:
    """Funnel counts using the history so a lead that reached a stage counts for it even if it later left."""
    reached = {s: 0 for s in STAGES[:7]}
    for o in opps:
        seen = {o.stage} | {s for s, _ in o.stage_history}
        best = max((_ORDER[s] for s in seen if s in reached), default=0)
        for s in reached:
            if _ORDER[s] <= best:
                reached[s] += 1
    won = sum(1 for o in opps if o.stage == "WON")
    lost = sum(1 for o in opps if o.stage == "LOST")
    closed = won + lost
    return {"funnel": reached, "won": won, "lost": lost,
            "win_rate_pct": round(won * 100 / closed, 1) if closed else None,
            "open_pipeline_value": sum((o.value for o in opps if o.stage not in ("WON", "LOST", "ON_HOLD")), Decimal("0")),
            "note": "Pipeline value is not revenue"}


def revenue_stages(contracted: Decimal, invoiced: Decimal, collected: Decimal) -> Dict:
    if invoiced > contracted:
        raise CommercialError("Invoiced exceeds contracted; record the extra scope as a new contract")
    if collected > invoiced:
        raise CommercialError("Collected cash exceeds invoiced amount")
    return {"booked": contracted, "invoiced": invoiced, "cash_received": collected,
            "uninvoiced": contracted - invoiced, "outstanding_receivable": invoiced - collected}


def customer_concentration(revenue_by_customer: Dict[str, Decimal], limit_pct: Decimal = Decimal("40")) -> Dict:
    total = sum(revenue_by_customer.values(), Decimal("0"))
    if total <= 0:
        return {"top_customer": None, "share_pct": None, "at_risk": False}
    top, amt = max(revenue_by_customer.items(), key=lambda kv: kv[1])
    share = (amt / total * 100).quantize(Decimal("0.1"))
    return {"top_customer": top, "share_pct": share, "at_risk": share >= limit_pct}


@dataclass
class Quote:
    vendor: str
    amount: Decimal
    delivery_days: int
    quality_score: int = 3  # 1-5 from past performance
    terms_ok: bool = True


def compare_quotes(quotes: Sequence[Quote], min_quotes: int = 3) -> Dict:
    """Rank quotes by a transparent score. Fewer than min_quotes needs a written justification."""
    if not quotes:
        raise CommercialError("No quotations")
    lowest = min(q.amount for q in quotes)
    ranked = []
    for q in quotes:
        price_pts = float(lowest / q.amount) * 60  # 60 points for price
        qual_pts = q.quality_score / 5 * 30  # 30 for quality
        speed_pts = max(0.0, 10 - q.delivery_days / 10)  # 10 for delivery
        ranked.append({"vendor": q.vendor, "score": round(price_pts + qual_pts + speed_pts, 1),
                       "eligible": q.terms_ok})
    ranked.sort(key=lambda r: (not r["eligible"], -r["score"]))
    return {"ranking": ranked, "needs_justification": len(quotes) < min_quotes}


@dataclass
class PurchaseRequest:
    pr_id: str
    entity: str
    amount: Decimal
    requester: str
    approved_by: Optional[str] = None
    invoice_uploaded: bool = False


def purchase_committed_ok(pr: PurchaseRequest) -> bool:
    """A purchase is approved only by a person other than the requester; an invoice proves nothing."""
    return pr.approved_by is not None and pr.approved_by != pr.requester


def vendor_score(on_time: int, total_deliveries: int, defects: int, disputes: int) -> Optional[float]:
    if total_deliveries <= 0:
        return None
    base = on_time / total_deliveries * 100
    return round(max(0.0, base - defects * 5 - disputes * 10), 1)
