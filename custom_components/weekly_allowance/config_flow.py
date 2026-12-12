"""Config flow (one entry per child) and options flow (settings and tasks)."""

from __future__ import annotations

from typing import Any
import uuid

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TimeSelector,
)

from .const import (
    CONF_CHILD_NAME,
    CONF_CLOSING_TIME,
    CONF_CLOSING_WEEKDAY,
    CONF_NOTIFY_SERVICES,
    CONF_REMINDER_ENABLED,
    CONF_REMINDER_TIME,
    CONF_TASKS,
    CONF_WEEKLY_AMOUNT,
    DEFAULT_CLOSING_TIME,
    DEFAULT_CLOSING_WEEKDAY,
    DEFAULT_REMINDER_TIME,
    DEFAULT_WEEKLY_AMOUNT,
    DOMAIN,
    WEEKDAYS,
)

AMOUNT_SELECTOR = NumberSelector(NumberSelectorConfig(min=0, max=1000, step=0.5, mode=NumberSelectorMode.BOX))


def _weekday_selector(multiple: bool) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=WEEKDAYS, multiple=multiple, mode=SelectSelectorMode.LIST, translation_key="weekday"
        )
    )


class WeeklyAllowanceConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title=user_input[CONF_CHILD_NAME],
                data={CONF_CHILD_NAME: user_input[CONF_CHILD_NAME]},
                options={
                    CONF_WEEKLY_AMOUNT: user_input[CONF_WEEKLY_AMOUNT],
                    CONF_CLOSING_WEEKDAY: DEFAULT_CLOSING_WEEKDAY,
                    CONF_CLOSING_TIME: DEFAULT_CLOSING_TIME,
                    CONF_REMINDER_ENABLED: False,
                    CONF_REMINDER_TIME: DEFAULT_REMINDER_TIME,
                    CONF_NOTIFY_SERVICES: [],
                    CONF_TASKS: [],
                },
            )
        schema = vol.Schema(
            {
                vol.Required(CONF_CHILD_NAME): TextSelector(),
                vol.Required(CONF_WEEKLY_AMOUNT, default=DEFAULT_WEEKLY_AMOUNT): AMOUNT_SELECTOR,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> WeeklyAllowanceOptionsFlow:
        return WeeklyAllowanceOptionsFlow()


class WeeklyAllowanceOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=["settings", "add_task", "remove_task"])

    async def async_step_settings(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        options = self.config_entry.options
        if user_input is not None:
            return self.async_create_entry(data={**options, **user_input})

        notify_choices = sorted(f"notify.{name}" for name in self.hass.services.async_services_for_domain("notify"))
        schema = vol.Schema(
            {
                vol.Required(CONF_WEEKLY_AMOUNT, default=options.get(CONF_WEEKLY_AMOUNT)): AMOUNT_SELECTOR,
                vol.Required(
                    CONF_CLOSING_WEEKDAY, default=options.get(CONF_CLOSING_WEEKDAY)
                ): _weekday_selector(multiple=False),
                vol.Required(CONF_CLOSING_TIME, default=options.get(CONF_CLOSING_TIME)): TimeSelector(),
                vol.Required(CONF_REMINDER_ENABLED, default=options.get(CONF_REMINDER_ENABLED)): BooleanSelector(),
                vol.Required(CONF_REMINDER_TIME, default=options.get(CONF_REMINDER_TIME)): TimeSelector(),
                vol.Optional(CONF_NOTIFY_SERVICES, default=options.get(CONF_NOTIFY_SERVICES, [])): SelectSelector(
                    SelectSelectorConfig(
                        options=notify_choices, multiple=True, custom_value=True, mode=SelectSelectorMode.DROPDOWN
                    )
                ),
            }
        )
        return self.async_show_form(step_id="settings", data_schema=schema)

    async def async_step_add_task(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input["name"].strip()
            if not name:
                errors["name"] = "empty_name"
            elif not user_input["days"]:
                errors["days"] = "no_days"
            else:
                new_task = {"id": uuid.uuid4().hex, "name": name, "days": sorted(user_input["days"])}
                tasks = [*self.config_entry.options.get(CONF_TASKS, []), new_task]
                return self.async_create_entry(data={**self.config_entry.options, CONF_TASKS: tasks})

        schema = vol.Schema(
            {
                vol.Required("name"): TextSelector(),
                vol.Required("days", default=WEEKDAYS): _weekday_selector(multiple=True),
            }
        )
        return self.async_show_form(step_id="add_task", data_schema=schema, errors=errors)

    async def async_step_remove_task(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        tasks = self.config_entry.options.get(CONF_TASKS, [])
        if not tasks:
            return self.async_abort(reason="no_tasks")
        if user_input is not None:
            remove_ids = set(user_input["tasks"])
            remaining = [task for task in tasks if task["id"] not in remove_ids]
            return self.async_create_entry(data={**self.config_entry.options, CONF_TASKS: remaining})

        choices = [SelectOptionDict(value=task["id"], label=task["name"]) for task in tasks]
        schema = vol.Schema(
            {
                vol.Required("tasks"): SelectSelector(
                    SelectSelectorConfig(options=choices, multiple=True, mode=SelectSelectorMode.LIST)
                )
            }
        )
        return self.async_show_form(step_id="remove_task", data_schema=schema)
