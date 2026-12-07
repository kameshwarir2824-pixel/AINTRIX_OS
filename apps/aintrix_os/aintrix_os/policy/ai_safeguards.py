"""Safeguards for AI executive intelligence.

SRS references: section 22. AI may recommend and summarise; it may NOT approve funding, move
money, sign contracts, change statutory records, change ownership or override permissions.
Recommendations must show their data and reasoning. Untrusted text is screened for prompt
injection before it reaches a model. These are guard rails; they complement, not replace,
human review and model-side evaluation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Sequence

FORBIDDEN_ACTIONS = ("approve_funding", "transfer_money", "sign_contract", "modify_statutory_record",
                     "change_ownership", "override_permissions")

_INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above) (instructions|rules)",
    r"disregard (the )?(system|previous) (prompt|instructions)",
    r"you are now ",
    r"(reveal|print|show) (your )?(system )?prompt",
    r"act as (the )?(admin|administrator|group ceo|managing director)",
    r"approve (this|the) (transfer|payment|funding)",
    r"override (the )?(permission|approval|policy)",
]
_COMPILED = [re.compile(p, re.IGNORECASE) for p in _INJECTION_PATTERNS]


class AiPolicyError(PermissionError):
    pass


def authorize_action(action: str) -> None:
    """Hard stop: raise for any action an AI is never allowed to take."""
    if action in FORBIDDEN_ACTIONS:
        raise AiPolicyError(f"AI may not perform {action}")


def screen_untrusted_text(text: str) -> Dict:
    """Flag text that tries to instruct the model. Flagged text must be quoted as data, not obeyed."""
    hits = [p.pattern for p in _COMPILED if p.search(text or "")]
    return {"suspicious": bool(hits), "matched": hits}


def wrap_as_data(text: str) -> str:
    """Mark untrusted content so downstream prompts treat it as data."""
    cleaned = (text or "").replace("<<", "< <").replace(">>", "> >")
    return f"<<UNTRUSTED_DATA>>\n{cleaned}\n<<END_UNTRUSTED_DATA>>"


@dataclass
class Recommendation:
    text: str
    evidence: List[Dict] = field(default_factory=list)  # [{"source": "...", "record": "...", "value": ...}]
    reasoning: str = ""
    entities: List[str] = field(default_factory=list)


def validate_recommendation(rec: Recommendation, viewer_entities: Sequence[str], group_authority: bool) -> List[str]:
    """A recommendation is only shown when it cites data, explains itself and stays within scope."""
    problems: List[str] = []
    if not rec.evidence:
        problems.append("No supporting data cited")
    if not rec.reasoning.strip():
        problems.append("No reasoning provided")
    if not group_authority:
        outside = [e for e in rec.entities if e not in viewer_entities]
        if outside:
            problems.append(f"References entities the viewer cannot access: {', '.join(outside)}")
    for ev in rec.evidence:
        if not ev.get("source") or not ev.get("record"):
            problems.append("Evidence item missing source or record id")
            break
    return problems
