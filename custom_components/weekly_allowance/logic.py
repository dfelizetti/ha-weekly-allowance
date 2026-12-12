"""Pure allowance rules, kept free of Home Assistant imports so they are easy to test."""

from __future__ import annotations

import math
from typing import Any

ROUNDING_STEP = 0.5
_FLOAT_TOLERANCE = 1e-9


def calculate_amount(full_amount: float, done: int, possible: int) -> float:
    """Proportional amount, always rounded up to the next ROUNDING_STEP, never above full_amount."""
    if possible <= 0 or done <= 0:
        return 0.0
    raw = full_amount * done / possible
    rounded = math.ceil(raw / ROUNDING_STEP - _FLOAT_TOLERANCE) * ROUNDING_STEP
    return min(rounded, full_amount)


def tasks_for_weekday(tasks: list[dict[str, Any]], weekday: int) -> list[dict[str, Any]]:
    """Tasks that apply on a weekday (0 = Monday). Task days are stored as strings."""
    return [task for task in tasks if str(weekday) in task["days"]]
