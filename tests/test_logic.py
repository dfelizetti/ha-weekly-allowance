import importlib.util
from pathlib import Path

import pytest

# Load logic.py directly so these tests do not need Home Assistant installed.
_LOGIC_PATH = Path(__file__).parents[1] / "custom_components" / "weekly_allowance" / "logic.py"
_spec = importlib.util.spec_from_file_location("allowance_logic", _LOGIC_PATH)
logic = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(logic)


@pytest.mark.parametrize(
    ("done", "possible", "expected"),
    [
        (28, 28, 20.0),
        (27, 28, 19.5),  # 19.29 rounds up to 19.50
        (14, 28, 10.0),  # exact value stays as is
        (1, 28, 1.0),  # 0.71 rounds up to 1.00
        (20, 28, 14.5),  # 14.29 rounds up to 14.50
        (7, 35, 4.0),
        (34, 35, 19.5),
        (0, 28, 0.0),
        (0, 0, 0.0),
    ],
)
def test_calculate_amount_rounds_up_to_half(done, possible, expected):
    assert logic.calculate_amount(20.0, done, possible) == expected


def test_calculate_amount_never_exceeds_full_amount():
    assert logic.calculate_amount(20.25, 28, 28) == 20.25


def test_tasks_for_weekday_filters_by_day():
    tasks = [
        {"id": "a", "name": "Bed", "days": ["0", "1", "2", "3", "4", "5", "6"]},
        {"id": "b", "name": "Homework", "days": ["0", "1", "2", "3", "4"]},
        {"id": "c", "name": "Dishes", "days": ["5", "6"]},
    ]
    assert [t["id"] for t in logic.tasks_for_weekday(tasks, 0)] == ["a", "b"]
    assert [t["id"] for t in logic.tasks_for_weekday(tasks, 6)] == ["a", "c"]
