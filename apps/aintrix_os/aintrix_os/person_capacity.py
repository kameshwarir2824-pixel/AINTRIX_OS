"""Explicit synthetic hours per calendar day; no inferred working schedule."""

from collections import defaultdict
from decimal import Decimal

from frappe.utils import getdate


def effective_windows(rows):
    """Correction intervals retain the original bounds; remove superseded records."""
    superseded = {row.get("supersedes") for row in rows if row.get("supersedes")}
    return [row for row in rows if row.get("name") not in superseded]


def summarize_windows(rows, start, end):
    """Integrate daily windows once per person, with an inclusive date interval."""
    start, end = getdate(start), getdate(end)
    events = defaultdict(list)
    for row in effective_windows(rows):
        left, right = max(start, getdate(row.period_start)), min(end, getdate(row.period_end))
        if left > right:
            continue
        daily = Decimal(str(row.daily_allocated))
        capacity = Decimal(str(row.daily_capacity))
        # Ordinals preserve inclusive bounds even for date.max.
        events[left.toordinal()].append((1, capacity, daily))
        events[right.toordinal() + 1].append((-1, capacity, daily))
    limits = defaultdict(int)
    allocated = Decimal(0)
    total_capacity = Decimal(0)
    total_allocated = Decimal(0)
    peak = Decimal(0)
    last = None
    conflict = False
    known_days = 0
    for day in sorted(events):
        if last is not None and limits:
            days = day - last
            capacities = [value for value, count in limits.items() if count]
            if capacities:
                limit = min(capacities)
                known_days += days
                total_capacity += limit * days
                total_allocated += allocated * days
                peak = max(peak, allocated)
                conflict = conflict or len(capacities) != 1 or allocated > limit
        for sign, capacity, quantity in events[day]:
            limits[capacity] += sign
            if not limits[capacity]:
                del limits[capacity]
            allocated += sign * quantity
        last = day
    return {
        "capacity_hours": total_capacity, "allocated_hours": total_allocated,
        "remaining_hours": total_capacity - total_allocated, "peak_daily_allocated": peak,
        "conflict": conflict,
        "known_days": known_days,
        "unknown_days": (end - start).days + 1 - known_days,
        "utilization_percent": total_allocated / total_capacity * 100 if total_capacity else None,
    }
