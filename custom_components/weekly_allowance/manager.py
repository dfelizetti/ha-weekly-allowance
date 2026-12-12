"""Allowance state and rules for one child (one config entry)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, time
import logging
from typing import Any
import uuid

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CHILD_NAME,
    CONF_CLOSING_TIME,
    CONF_CLOSING_WEEKDAY,
    CONF_NOTIFY_SERVICES,
    CONF_REMINDER_ENABLED,
    CONF_REMINDER_TIME,
    CONF_TASKS,
    CONF_WEEKLY_AMOUNT,
    DAILY_GENERATION_HOUR,
    DAILY_GENERATION_MINUTE,
    DEFAULT_CLOSING_TIME,
    DEFAULT_CLOSING_WEEKDAY,
    DEFAULT_REMINDER_TIME,
    DEFAULT_WEEKLY_AMOUNT,
    DOMAIN,
    NOTIFICATION_TAG_PREFIX,
    PAY_ACTION_PREFIX,
    STORAGE_VERSION,
    TEXTS,
)
from .logic import calculate_amount, tasks_for_weekday

_LOGGER = logging.getLogger(__name__)

STATUS_NEEDS_ACTION = "needs_action"
STATUS_COMPLETED = "completed"
WEEK_TODO_UNIQUE_SUFFIX = "week"


@dataclass(frozen=True)
class WeekSummary:
    done: int
    possible: int
    full_amount: float
    amount: float


class AllowanceManager:
    """Owns the week items, history and total paid, plus the timers that drive them."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.week_items: list[dict[str, Any]] = []
        self.history: list[dict[str, Any]] = []
        self.total_paid = 0.0
        # Changes on every close, so a Paid button from an older notification is ignored.
        self.week_id = uuid.uuid4().hex
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self._state_listeners: list[Callable[[], None]] = []
        self._unsubscribers: list[Callable[[], None]] = []

    # Configuration

    @property
    def child_name(self) -> str:
        return self.entry.data[CONF_CHILD_NAME]

    @property
    def full_amount(self) -> float:
        return float(self.entry.options.get(CONF_WEEKLY_AMOUNT, DEFAULT_WEEKLY_AMOUNT))

    @property
    def tasks(self) -> list[dict[str, Any]]:
        return self.entry.options.get(CONF_TASKS, [])

    @property
    def notify_services(self) -> list[str]:
        return self.entry.options.get(CONF_NOTIFY_SERVICES, [])

    @property
    def pay_action(self) -> str:
        return f"{PAY_ACTION_PREFIX}_{self.entry.entry_id}_{self.week_id}"

    @property
    def notification_tag(self) -> str:
        return f"{NOTIFICATION_TAG_PREFIX}_{self.entry.entry_id}"

    @property
    def texts(self) -> dict[str, Any]:
        return TEXTS["pt"] if self.hass.config.language.startswith("pt") else TEXTS["en"]

    # Lifecycle

    async def async_load(self) -> None:
        stored = await self._store.async_load() or {}
        self.week_items = stored.get("week_items", [])
        self.history = stored.get("history", [])
        self.total_paid = float(stored.get("total_paid", 0.0))
        self.week_id = stored.get("week_id", self.week_id)

    async def async_start(self) -> None:
        self._unsubscribers.append(
            async_track_time_change(
                self.hass,
                self._async_on_daily_generation,
                hour=DAILY_GENERATION_HOUR,
                minute=DAILY_GENERATION_MINUTE,
                second=0,
            )
        )
        closing = _parse_time(self.entry.options.get(CONF_CLOSING_TIME, DEFAULT_CLOSING_TIME))
        self._unsubscribers.append(
            async_track_time_change(
                self.hass, self._async_on_closing_time, hour=closing.hour, minute=closing.minute, second=0
            )
        )
        if self.entry.options.get(CONF_REMINDER_ENABLED, False):
            reminder = _parse_time(self.entry.options.get(CONF_REMINDER_TIME, DEFAULT_REMINDER_TIME))
            self._unsubscribers.append(
                async_track_time_change(
                    self.hass, self._async_on_reminder_time, hour=reminder.hour, minute=reminder.minute, second=0
                )
            )
        self._unsubscribers.append(
            self.hass.bus.async_listen("mobile_app_notification_action", self._handle_notification_action)
        )
        # Covers Home Assistant being off at midnight and tasks added from the options flow.
        await self.async_generate_today()

    @callback
    def async_stop(self) -> None:
        for unsubscribe in self._unsubscribers:
            unsubscribe()
        self._unsubscribers.clear()

    @callback
    def add_state_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._state_listeners.append(listener)
        return lambda: self._state_listeners.remove(listener)

    # Rules

    def summary(self) -> WeekSummary:
        possible = len(self.week_items)
        done = sum(1 for item in self.week_items if item["status"] == STATUS_COMPLETED)
        return WeekSummary(done, possible, self.full_amount, calculate_amount(self.full_amount, done, possible))

    async def async_generate_today(self) -> None:
        now = dt_util.now()
        prefix = f"{self.texts['weekdays'][now.weekday()]} {now.strftime(self.texts['short_date_format'])}"
        existing = {item["summary"] for item in self.week_items}
        added = False
        for task in tasks_for_weekday(self.tasks, now.weekday()):
            summary = f"{prefix}: {task['name']}"
            if summary in existing:
                continue
            self.week_items.append(
                {
                    "uid": uuid.uuid4().hex,
                    "summary": summary,
                    "task": task["name"],
                    "due": now.date().isoformat(),
                    "status": STATUS_NEEDS_ACTION,
                }
            )
            added = True
        if added:
            await self._async_save_and_publish()

    async def async_set_item_status(self, uid: str, status: str) -> None:
        item = next((item for item in self.week_items if item["uid"] == uid), None)
        if item is None:
            raise HomeAssistantError(f"Item {uid} not found in this week")
        item["status"] = status
        await self._async_save_and_publish()

    async def async_close_week(self) -> bool:
        """Record the payment and clear the week. Returns False when there is nothing to close."""
        week = self.summary()
        if week.possible == 0:
            return False
        now = dt_util.now()
        amount_text = self.format_money(week.amount)
        self.history.append(
            {
                "uid": uuid.uuid4().hex,
                "summary": self.texts["history_item"].format(
                    date=now.strftime(self.texts["date_format"]),
                    amount=amount_text,
                    done=week.done,
                    possible=week.possible,
                ),
                "date": now.date().isoformat(),
                "amount": week.amount,
                "done": week.done,
                "possible": week.possible,
            }
        )
        self.total_paid += week.amount
        self.week_items = []
        self.week_id = uuid.uuid4().hex
        await self._async_save_and_publish()

        await self._async_notify({"message": "clear_notification", "data": {"tag": self.notification_tag}})
        await self._async_notify(
            {
                "title": self.texts["paid_title"].format(child=self.child_name),
                "message": self.texts["paid_message"].format(
                    amount=amount_text, done=week.done, possible=week.possible
                ),
            }
        )
        # The closing day keeps its own tasks instead of starting empty.
        await self.async_generate_today()
        return True

    # Timers and events

    async def _async_on_daily_generation(self, _now: datetime) -> None:
        await self.async_generate_today()

    async def _async_on_closing_time(self, now: datetime) -> None:
        closing_weekday = int(self.entry.options.get(CONF_CLOSING_WEEKDAY, DEFAULT_CLOSING_WEEKDAY))
        if dt_util.as_local(now).weekday() != closing_weekday:
            return
        week = self.summary()
        actions = [{"action": self.pay_action, "title": self.texts["pay_button"]}]
        week_entity_id = self._week_entity_id()
        if week_entity_id:
            actions.append(
                {"action": "URI", "title": self.texts["review_button"], "uri": f"/todo?entity_id={week_entity_id}"}
            )
        await self._async_notify(
            {
                "title": self.texts["closing_title"].format(child=self.child_name),
                "message": self.texts["closing_message"].format(
                    done=week.done, possible=week.possible, amount=self.format_money(week.amount)
                ),
                "data": {"tag": self.notification_tag, "actions": actions},
            }
        )

    async def _async_on_reminder_time(self, now: datetime) -> None:
        today = dt_util.as_local(now).date().isoformat()
        pending = [
            item["task"]
            for item in self.week_items
            if item["due"] == today and item["status"] == STATUS_NEEDS_ACTION
        ]
        if not pending:
            return
        await self._async_notify(
            {"title": self.texts["reminder_title"].format(child=self.child_name), "message": ", ".join(pending)}
        )

    @callback
    def _handle_notification_action(self, event: Event) -> None:
        if event.data.get("action") == self.pay_action:
            self.hass.async_create_task(self.async_close_week())

    # Helpers

    def format_money(self, amount: float) -> str:
        symbol = "R$" if self.hass.config.currency == "BRL" else self.hass.config.currency
        text = f"{amount:.2f}"
        if self.hass.config.language.startswith("pt"):
            text = text.replace(".", ",")
        return f"{symbol} {text}"

    def _week_entity_id(self) -> str | None:
        return er.async_get(self.hass).async_get_entity_id(
            "todo", DOMAIN, f"{self.entry.entry_id}_{WEEK_TODO_UNIQUE_SUFFIX}"
        )

    async def _async_notify(self, data: dict[str, Any]) -> None:
        for service in self.notify_services:
            service_name = service.removeprefix("notify.")
            if not self.hass.services.has_service("notify", service_name):
                _LOGGER.warning("Notify service notify.%s not found, skipping", service_name)
                continue
            await self.hass.services.async_call("notify", service_name, data, blocking=False)

    async def _async_save_and_publish(self) -> None:
        await self._store.async_save(
            {
                "week_items": self.week_items,
                "history": self.history,
                "total_paid": self.total_paid,
                "week_id": self.week_id,
            }
        )
        for listener in list(self._state_listeners):
            listener()


def _parse_time(value: str) -> time:
    parsed = dt_util.parse_time(value)
    if parsed is None:
        raise HomeAssistantError(f"Invalid time: {value}")
    return parsed
