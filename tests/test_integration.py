"""End to end tests against a real Home Assistant test instance."""

from datetime import datetime

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util

from custom_components.weekly_allowance.const import DOMAIN, WEEKDAYS

# Monday 2026-12-14, 10:00 in the test time zone.
MONDAY_MORNING = "2026-12-14 10:00:00"
WEEK_TODO = "todo.pedro_week"
HISTORY_TODO = "todo.pedro_history"
CURRENT_AMOUNT = "sensor.pedro_current_amount"
TOTAL_PAID = "sensor.pedro_total_paid"
CLOSE_BUTTON = "button.pedro_close_week_paid"

OPTIONS = {
    "weekly_amount": 20.0,
    "closing_weekday": "0",
    "closing_time": "19:00:00",
    "reminder_enabled": True,
    "reminder_time": "18:00:00",
    "notify_services": ["notify.mobile_app_phone"],
    "tasks": [
        {"id": "bed", "name": "Bed", "days": WEEKDAYS},
        {"id": "homework", "name": "Homework", "days": ["0", "1", "2", "3", "4"]},
        {"id": "dishes", "name": "Dishes", "days": ["5", "6"]},
    ],
}


def _local(text: str) -> datetime:
    return dt_util.as_utc(datetime.fromisoformat(text).replace(tzinfo=dt_util.get_default_time_zone()))


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Pedro", data={"child_name": "Pedro"}, options=OPTIONS)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _week_items(hass: HomeAssistant, entity_id: str = WEEK_TODO) -> list[dict]:
    response = await hass.services.async_call(
        "todo",
        "get_items",
        {"entity_id": entity_id, "status": ["needs_action", "completed"]},
        blocking=True,
        return_response=True,
    )
    return response[entity_id]["items"]


async def _complete(hass: HomeAssistant, summary: str) -> None:
    await hass.services.async_call(
        "todo", "update_item", {"entity_id": WEEK_TODO, "item": summary, "status": "completed"}, blocking=True
    )


async def test_generates_only_todays_tasks(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(_local(MONDAY_MORNING))
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass)

    summaries = [item["summary"] for item in await _week_items(hass)]
    assert summaries == ["Mon 12/14: Bed", "Mon 12/14: Homework"]


async def test_generation_does_not_duplicate(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(_local(MONDAY_MORNING))
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass)

    await hass.services.async_call(
        "button", "press", {"entity_id": "button.pedro_generate_today_s_tasks"}, blocking=True
    )
    assert len(await _week_items(hass)) == 2


async def test_next_day_adds_its_tasks(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(_local(MONDAY_MORNING))
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass)

    freezer.move_to(_local("2026-12-15 00:05:00"))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    summaries = [item["summary"] for item in await _week_items(hass)]
    assert summaries[2:] == ["Tue 12/15: Bed", "Tue 12/15: Homework"]


async def test_amount_is_proportional_and_rounded_up(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(_local(MONDAY_MORNING))
    async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass)

    assert float(hass.states.get(CURRENT_AMOUNT).state) == 0.0
    await _complete(hass, "Mon 12/14: Bed")
    await hass.async_block_till_done()

    state = hass.states.get(CURRENT_AMOUNT)
    assert float(state.state) == 10.0
    assert state.attributes["done"] == 1
    assert state.attributes["possible"] == 2


async def test_close_week_records_history_and_starts_over(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(_local(MONDAY_MORNING))
    notify_calls = async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass)
    await _complete(hass, "Mon 12/14: Bed")

    await hass.services.async_call("button", "press", {"entity_id": CLOSE_BUTTON}, blocking=True)
    await hass.async_block_till_done()

    assert float(hass.states.get(TOTAL_PAID).state) == 10.0
    history = await _week_items(hass, HISTORY_TODO)
    assert len(history) == 1
    assert "1 of 2 tasks" in history[0]["summary"]
    # Week cleared and today's tasks generated again, all pending.
    week = await _week_items(hass)
    assert [item["status"] for item in week] == ["needs_action", "needs_action"]
    assert [call.data["message"] for call in notify_calls][0] == "clear_notification"
    assert len(notify_calls) == 2


async def test_closing_notification_and_pay_action(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(_local(MONDAY_MORNING))
    notify_calls = async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await _setup(hass)
    await _complete(hass, "Mon 12/14: Bed")

    freezer.move_to(_local("2026-12-14 19:00:00"))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    # Jumping to 19:00 also fires the 18:00 reminder, in no fixed order, so pick the closing call.
    closing = next(call.data for call in notify_calls if "actions" in call.data.get("data", {}))
    assert "1 of 2 tasks done" in closing["message"]
    actions = closing["data"]["actions"]
    pay_action = actions[0]["action"]
    assert pay_action.startswith(f"WEEKLY_ALLOWANCE_PAY_{entry.entry_id}_")
    assert actions[1]["uri"] == f"/todo?entity_id={WEEK_TODO}"

    hass.bus.async_fire("mobile_app_notification_action", {"action": pay_action})
    await hass.async_block_till_done()
    assert float(hass.states.get(TOTAL_PAID).state) == 10.0

    # The other phone presses Paid on the same old notification: nothing happens.
    hass.bus.async_fire("mobile_app_notification_action", {"action": pay_action})
    await hass.async_block_till_done()
    assert float(hass.states.get(TOTAL_PAID).state) == 10.0
    assert len(await _week_items(hass, HISTORY_TODO)) == 1


async def test_no_closing_notification_on_other_days(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(_local("2026-12-15 10:00:00"))  # Tuesday
    notify_calls = async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass)

    freezer.move_to(_local("2026-12-15 19:00:00"))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert not [call for call in notify_calls if "actions" in call.data.get("data", {})]


async def test_reminder_lists_pending_tasks_of_today(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(_local(MONDAY_MORNING))
    notify_calls = async_mock_service(hass, "notify", "mobile_app_phone")
    await _setup(hass)
    await _complete(hass, "Mon 12/14: Bed")

    freezer.move_to(_local("2026-12-14 18:00:00"))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert notify_calls[-1].data["message"] == "Homework"


async def test_config_flow_creates_entry(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"child_name": "Ana", "weekly_amount": 15.0}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Ana"
    assert result["options"]["weekly_amount"] == 15.0
    assert result["options"]["tasks"] == []


async def test_options_flow_adds_and_removes_tasks(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    freezer.move_to(_local(MONDAY_MORNING))
    async_mock_service(hass, "notify", "mobile_app_phone")
    entry = await _setup(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "add_task"})
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"name": "Read", "days": ["0"]}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert [task["name"] for task in entry.options["tasks"]] == ["Bed", "Homework", "Dishes", "Read"]
    # Reload after the options change generates the new task for today.
    assert "Mon 12/14: Read" in [item["summary"] for item in await _week_items(hass)]

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"next_step_id": "remove_task"})
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"tasks": ["dishes"]})
    await hass.async_block_till_done()
    assert [task["name"] for task in entry.options["tasks"]] == ["Bed", "Homework", "Read"]
