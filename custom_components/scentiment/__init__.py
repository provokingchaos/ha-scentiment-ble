"""The Scentiment Diffuser integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME, Platform
from homeassistant.core import HomeAssistant

from .coordinator import ScentimentCoordinator

PLATFORMS: list[Platform] = [Platform.FAN, Platform.SENSOR]

type ScentimentConfigEntry = ConfigEntry[ScentimentCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: ScentimentConfigEntry) -> bool:
    """Set up Scentiment Diffuser from a config entry."""
    coordinator = ScentimentCoordinator(
        hass=hass,
        address=entry.data[CONF_ADDRESS],
        name=entry.data.get(CONF_NAME, entry.title),
    )
    entry.runtime_data = coordinator
    await coordinator.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ScentimentConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        await entry.runtime_data.async_stop()
    return unload_ok
