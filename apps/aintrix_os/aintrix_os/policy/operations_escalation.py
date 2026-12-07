"""Tasks with milestones and dependencies, blocker/risk/incident handling, escalation.

SRS references: sections 11 and 12, acceptance test 17 (overdue tasks and blockers escalate).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Dict, Iterable, List, Optional, Sequence

TASK_STATES = ("NOT_STARTED", "IN_PROGRESS", "BLOCKED", "UNDER_REVIEW", "COMPLETED", "CANCELLED")
_ALLOWED = {
    "NOT_STARTED": {"IN_PROGRESS", "CANCELLED"},
    "IN_PROGRESS": {"BLOCKED", "UNDER_REVIEW", "CANCELLED"},
    "BLOCKED": {"IN_PROGRESS", "CANCELLED"},
    "UNDER_REVIEW": {"IN_PROGRESS", "COMPLETED", "CANCELLED"},
    "COMPLETED": {"IN_PROGRESS"},  # reopen keeps history
    "CANCELLED": set(),
}
LEVELS = {1: "Department Head", 2: "Venture CEO", 3: "Group Authority", 4: "Joint decision"}


class OpsError(ValueError):
    pass


@dataclass
class Task:
    task_id: str
    title: str
    owner: str
    deadline: date
    state: str = "NOT_STARTED"
    depends_on: List[str] = field(default_factory=list)
    milestone: Optional[str] = None
    evidence: str = ""
    history: List[tuple] = field(default_factory=list)


def move(task: Task, new_state: str, actor: str, at: datetime, all_tasks: Dict[str, Task] = None) -> None:
    if new_state not in _ALLOWED.get(task.state, set()):
        raise OpsError(f"Cannot move task from {task.state} to {new_state}")
    if new_state == "IN_PROGRESS" and all_tasks:
        open_deps = [d for d in task.depends_on if all_tasks[d].state != "COMPLETED"]
        if open_deps and task.state == "NOT_STARTED":
            raise OpsError(f"Waiting on dependencies: {', '.join(open_deps)}")
    if new_state == "COMPLETED" and not task.evidence:
        raise OpsError("Evidence is required to complete a task")
    task.history.append((task.state, new_state, actor, at))
    task.state = new_state


def dependency_cycle(tasks: Dict[str, Task]) -> Optional[List[str]]:
    """Return one dependency cycle if present, else None."""
    WHITE, GREY, BLACK = 0, 1, 2
    colour = {k: WHITE for k in tasks}
    stack: List[str] = []

    def visit(n: str) -> Optional[List[str]]:
        colour[n] = GREY
        stack.append(n)
        for d in tasks[n].depends_on:
            if d not in tasks:
                raise OpsError(f"Unknown dependency {d}")
            if colour[d] == GREY:
                return stack[stack.index(d):] + [d]
            if colour[d] == WHITE:
                found = visit(d)
                if found:
                    return found
        colour[n] = BLACK
        stack.pop()
        return None

    for n in tasks:
        if colour[n] == WHITE:
            found = visit(n)
            if found:
                return found
    return None


def milestone_progress(tasks: Iterable[Task], milestone: str) -> Dict:
    ts = [t for t in tasks if t.milestone == milestone and t.state != "CANCELLED"]
    done = sum(1 for t in ts if t.state == "COMPLETED")
    return {"milestone": milestone, "total": len(ts), "completed": done,
            "percent": (round(done * 100 / len(ts), 1) if ts else None)}


def overdue(tasks: Iterable[Task], today: date) -> List[Task]:
    return [t for t in tasks if t.state not in ("COMPLETED", "CANCELLED") and t.deadline < today]


def classify(*, has_happened: bool, blocks_work_now: bool, probability_known: bool = False) -> str:
    """Distinguish INCIDENT (it happened), BLOCKER (stopping work now) and RISK (might happen)."""
    if has_happened and not blocks_work_now:
        return "INCIDENT"
    if blocks_work_now:
        return "BLOCKER"
    return "RISK"


@dataclass
class Blocker:
    blocker_id: str
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    raised_at: datetime
    owner: str
    resolved: bool = False


# Hours a blocker may sit at a level before moving up, by severity.
_SLA_HOURS = {"LOW": 120, "MEDIUM": 72, "HIGH": 24, "CRITICAL": 4}


def escalation_level(b: Blocker, now: datetime) -> int:
    """Level 1-4 based on age and severity. CRITICAL jumps straight to Group Authority."""
    if b.resolved:
        return 0
    if b.severity not in _SLA_HOURS:
        raise OpsError(f"Unknown severity {b.severity}")
    start = 3 if b.severity == "CRITICAL" else 1
    steps = int((now - b.raised_at) / timedelta(hours=_SLA_HOURS[b.severity]))
    return min(start + max(steps, 0), 4)


def blockers_needing_escalation(blockers: Sequence[Blocker], now: datetime) -> List[Dict]:
    out = []
    for b in blockers:
        lvl = escalation_level(b, now)
        if lvl >= 2:
            out.append({"blocker_id": b.blocker_id, "level": lvl, "escalate_to": LEVELS[lvl]})
    return out
