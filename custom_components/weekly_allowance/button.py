"""Buttons: close the week (paid) and generate today's tasks now."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AllowanceConfigEntry
from .entity import AllowanceEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: AllowanceConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    manager = entry.runtime_data
    async_add_entities([CloseWeekButton(manager, "close_week"), GenerateTodayButton(manager, "generate_today")])


class CloseWeekButton(AllowanceEntity, ButtonEntity):
    _attr_icon = "mdi:cash-check"

    async def async_press(self) -> None:
        await self.manager.async_close_week()


class GenerateTodayButton(AllowanceEntity, ButtonEntity):
    _attr_icon = "mdi:playlist-plus"

    async def async_press(self) -> None:
        await self.manager.async_generate_today()
