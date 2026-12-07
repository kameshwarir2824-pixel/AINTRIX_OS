"""Venture health score with critical-risk override, and Command Centre indicators.

SRS references: section 4. Weights: Financial 30, Execution 25, KPI 20, Governance 15, Risk 10.
"A good average score must never conceal a serious unresolved issue", so critical issues are
returned separately and cap the displayed rating.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Dict, List, Optional, Sequence

WEIGHTS = {"financial": 30, "execution": 25, "kpi": 20, "governance": 15, "risk": 10}


class ScoreError(ValueError):
    pass


def _r1(x: float) -> float:
    """Round to one decimal, half up (Python's round() is half-to-even)."""
    return float(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def rating(score: float) -> str:
    return "GREEN" if score >= 75 else "AMBER" if score >= 50 else "RED"


def health(components: Dict[str, Optional[float]], critical_issues: Sequence[str],
           weights: Dict[str, int] = None) -> Dict:
    """Each component is 0-100 or None (no data). Missing data is shown, never treated as 100."""
    w = weights or WEIGHTS
    if sum(w.values()) != 100:
        raise ScoreError("Weights must add up to 100")
    unknown = [k for k in w if components.get(k) is None]
    known = {k: components[k] for k in w if components.get(k) is not None}
    for k, v in known.items():
        if not 0 <= v <= 100:
            raise ScoreError(f"{k} must be between 0 and 100")
    total_w = sum(w[k] for k in known)
    raw = sum(known[k] * w[k] for k in known) / total_w if total_w else None
    shown = raw
    capped = False
    if raw is not None and critical_issues and raw >= 50:
        shown, capped = 49.0, True  # never above RED threshold with a critical issue open
    return {"score": None if shown is None else _r1(shown),
            "raw_score": None if raw is None else _r1(raw),
            "rating": None if shown is None else rating(shown),
            "capped_by_critical": capped, "critical_issues": list(critical_issues),
            "missing_components": unknown,
            "coverage_pct": total_w}


def rank_ventures(scores: Dict[str, Dict]) -> List[str]:
    """Order ventures worst first so intervention is obvious; ventures with critical issues come first."""
    def key(item):
        name, s = item
        return (not s["critical_issues"], s["score"] if s["score"] is not None else -1, name)
    return [n for n, _ in sorted(scores.items(), key=key)]


def intervention_list(scores: Dict[str, Dict]) -> List[Dict]:
    out = []
    for name in rank_ventures(scores):
        s = scores[name]
        if s["critical_issues"] or (s["rating"] == "RED") or s["missing_components"]:
            out.append({"venture": name, "rating": s["rating"], "critical": s["critical_issues"],
                        "missing": s["missing_components"]})
    return out
