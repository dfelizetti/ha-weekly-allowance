"""Sensors: amount earned so far this week and total paid."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import AllowanceConfigEntry
from .entity import AllowanceEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: AllowanceConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    manager = entry.runtime_data
    async_add_entities([CurrentAmountSensor(manager, "current_amount"), TotalPaidSensor(manager, "total_paid")])


class CurrentAmountSensor(AllowanceEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_icon = "mdi:cash-check"

    @property
    def native_unit_of_measurement(self) -> str:
        return self.hass.config.currency

    @property
    def native_value(self) -> float:
        return self.manager.summary().amount

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        week = self.manager.summary()
        return {"done": week.done, "possible": week.possible, "full_amount": week.full_amount}


class TotalPaidSensor(AllowanceEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL
    _attr_icon = "mdi:piggy-bank"

    @property
    def native_unit_of_measurement(self) -> str:
        return self.hass.config.currency

    @property
    def native_value(self) -> float:
        return self.manager.total_paid
