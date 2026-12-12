"""Weekly Allowance: pay a weekly allowance based on daily tasks."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN, STORAGE_VERSION
from .manager import AllowanceManager

PLATFORMS = [Platform.BUTTON, Platform.SENSOR, Platform.TODO]

type AllowanceConfigEntry = ConfigEntry[AllowanceManager]


async def async_setup_entry(hass: HomeAssistant, entry: AllowanceConfigEntry) -> bool:
    manager = AllowanceManager(hass, entry)
    await manager.async_load()
    entry.runtime_data = manager

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await manager.async_start()

    entry.async_on_unload(manager.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_reload_on_options_change))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AllowanceConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: AllowanceConfigEntry) -> None:
    """Delete the stored week and history when the child is removed."""
    await Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}").async_remove()


async def _async_reload_on_options_change(hass: HomeAssistant, entry: AllowanceConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
