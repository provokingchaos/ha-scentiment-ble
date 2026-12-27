"""Fan platform for Scentiment Diffuser."""

from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util.percentage import (
    ordered_list_item_to_percentage,
    percentage_to_ordered_list_item,
)

from . import ScentimentConfigEntry
from .const import DOMAIN
from .coordinator import ScentimentCoordinator

ORDERED_SPEEDS = [1, 2, 3]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ScentimentConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Scentiment fan entity."""
    async_add_entities([ScentimentFan(entry.runtime_data)])


class ScentimentFan(FanEntity):
    """Representation of a Scentiment Diffuser as a Fan entity."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_speed_count = len(ORDERED_SPEEDS)
    _attr_supported_features = (
        FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
        | FanEntityFeature.SET_SPEED
    )

    def __init__(self, coordinator: ScentimentCoordinator) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{coordinator.address}_fan"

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
        return self._coordinator.available

    @property
    def is_on(self) -> bool:
        return self._coordinator.is_on

    @property
    def percentage(self) -> int | None:
        if not self._coordinator.is_on:
            return 0
        return ordered_list_item_to_percentage(ORDERED_SPEEDS, self._coordinator.level)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self._coordinator.async_add_listener(self._handle_coordinator_update)
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        if percentage is not None:
            if percentage == 0:
                await self.async_turn_off()
                return
            level = percentage_to_ordered_list_item(ORDERED_SPEEDS, percentage)
        else:
            level = self._coordinator.level
        await self._coordinator.async_set_state(enable=True, level=level)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._coordinator.async_set_state(enable=False)

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage == 0:
            await self.async_turn_off()
            return
        level = percentage_to_ordered_list_item(ORDERED_SPEEDS, percentage)
        await self._coordinator.async_set_state(enable=True, level=level)
