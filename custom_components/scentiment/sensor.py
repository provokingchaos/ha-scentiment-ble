"""Sensor platform for Scentiment Diffuser."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import ScentimentConfigEntry
from .const import DOMAIN
from .coordinator import ScentimentCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ScentimentConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Scentiment oil level sensor."""
    async_add_entities([ScentimentOilSensor(entry.runtime_data)])


class ScentimentOilSensor(SensorEntity):
    """Oil level sensor reported over BLE."""

    _attr_has_entity_name = True
    _attr_name = "Oil Level"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:oil-level"

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{coordinator.address}_oil_level"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, self._coordinator.address)},
            name=self._coordinator.name,
            manufacturer="Scentiment",
            model=self._coordinator.model,
            sw_version=self._coordinator.sw_version,
        )

    @property
    def available(self) -> bool:
        return self._coordinator.available and self._coordinator.oil_level is not None

    @property
    def native_value(self) -> int | None:
        return self._coordinator.oil_level

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self._coordinator.async_add_listener(self._handle_coordinator_update)
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()
