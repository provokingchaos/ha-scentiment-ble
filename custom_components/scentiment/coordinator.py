"""BLE coordinator for Scentiment Diffuser."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import json
import logging
import re

from bleak.exc import BleakError
from bleak_retry_connector import (
    BleakClientWithServiceCache,
    establish_connection,
)

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant, callback

from .const import LEVEL_TO_PRESET, UUID_INFO, UUID_NOTIFY, UUID_WRITE

_LOGGER = logging.getLogger(__name__)


class ScentimentCoordinator:
    """Manage a persistent BLE connection to a Scentiment diffuser."""

    def __init__(self, hass: HomeAssistant, address: str, name: str) -> None:
        self.hass = hass
        self.address = address.upper()
        self.name = name

        self.is_on: bool = False
        self.level: int = 1
        self.oil_level: int | None = None
        self.available: bool = False

        self.model: str = "Scentiment Diffuser"
        self.sw_version: str | None = None
        self.device_id: str = self.address.replace(":", "")

        self._client: BleakClientWithServiceCache | None = None
        self._lock = asyncio.Lock()
        self._listeners: list[Callable[[], None]] = []
        self._stop_event = asyncio.Event()
        self._task: asyncio.Task | None = None

    @callback
    def async_add_listener(self, update_callback: Callable[[], None]) -> Callable[[], None]:
        """Register an entity listener."""
        self._listeners.append(update_callback)

        @callback
        def _remove() -> None:
            if update_callback in self._listeners:
                self._listeners.remove(update_callback)

        return _remove

    @callback
    def _async_notify_listeners(self) -> None:
        for update_callback in list(self._listeners):
            update_callback()

    async def async_start(self) -> None:
        """Start the background BLE connection loop."""
        self._stop_event.clear()
        self._task = self.hass.async_create_background_task(
            self._connection_loop(),
            name=f"scentiment_ble_{self.address}",
        )

    async def async_stop(self) -> None:
        """Stop the background task and disconnect."""
        self._stop_event.set()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        if self._client and self._client.is_connected:
            await self._client.disconnect()
        self._client = None

    async def _connection_loop(self) -> None:
        """Maintain a persistent BLE connection with automatic reconnect."""
        while not self._stop_event.is_set():
            disconnected_event = asyncio.Event()

            def _on_disconnect(_client: BleakClientWithServiceCache) -> None:
                _LOGGER.warning("BLE disconnected from %s", self.address)
                self.available = False
                self._async_notify_listeners()
                disconnected_event.set()

            ble_device = bluetooth.async_ble_device_from_address(
                self.hass, self.address, connectable=True
            )
            if not ble_device:
                _LOGGER.debug("Diffuser %s not currently visible; retrying in 15s", self.address)
                self.available = False
                self._async_notify_listeners()
                await asyncio.sleep(15)
                continue

            try:
                client = await establish_connection(
                    BleakClientWithServiceCache,
                    ble_device,
                    name=self.name,
                    disconnected_callback=_on_disconnect,
                    max_attempts=3,
                )
                self._client = client
                _LOGGER.info("Connected to Scentiment diffuser %s", self.address)

                await self._read_device_info(client)
                await client.start_notify(UUID_NOTIFY, self._on_ble_notify)
                _LOGGER.debug(
                    "Subscribed to notifications on %s; sending wake delimiter",
                    UUID_NOTIFY,
                )
                await client.write_gatt_char(UUID_WRITE, b"-|", response=True)

                self.available = True
                self._async_notify_listeners()

                while not self._stop_event.is_set() and not disconnected_event.is_set():
                    await asyncio.sleep(1)

            except (BleakError, TimeoutError, OSError) as err:
                _LOGGER.warning("BLE error for %s: %s", self.address, err)
                self.available = False
                self._async_notify_listeners()
            finally:
                if self._client and self._client.is_connected:
                    try:
                        await self._client.disconnect()
                    except BleakError:
                        pass
                self._client = None

            if not self._stop_event.is_set():
                await asyncio.sleep(10)

    async def _read_device_info(self, client: BleakClientWithServiceCache) -> None:
        """Read model and firmware metadata from 0xFEF4."""
        try:
            raw = (await client.read_gatt_char(UUID_INFO)).decode("utf-8", errors="ignore")
            parts = raw.split("|")
            if len(parts) >= 5:
                self.model = f"{parts[1]} ({parts[2]})"
                self.device_id = parts[3]
                self.sw_version = parts[4]
            _LOGGER.debug("Read 0xFEF4 info: %s", raw)
        except Exception as err:
            _LOGGER.debug("Could not read 0xFEF4 metadata: %s", err)

    @callback
    def _on_ble_notify(self, _sender: object, data: bytearray) -> None:
        """Parse incoming notifications on 0xFEF3."""
        text = data.decode("utf-8", errors="ignore").strip()
        _LOGGER.debug(
            "BLE notify from %s: %r (raw hex: %s)",
            self.address,
            text,
            data.hex(),
        )

        if text.startswith("{") or text.startswith("data="):
            nums: list[int] = []
            if text.startswith("{"):
                try:
                    payload = json.loads(text)
                    data_arr = payload.get("data")
                    if isinstance(data_arr, list):
                        nums = [int(x) for x in data_arr]
                except (ValueError, TypeError):
                    pass
            else:
                nums = [int(x) for x in re.findall(r"\b\d+\b", text)]

            if len(nums) >= 10 and nums[0] == 85 and nums[1] == 170:
                self.is_on = nums[4] == 1
                self.oil_level = nums[7]
                if nums[9] in LEVEL_TO_PRESET:
                    self.level = nums[9]
                _LOGGER.debug(
                    "Parsed data frame: is_on=%s, oil_level=%s%%, level=%s",
                    self.is_on,
                    self.oil_level,
                    self.level,
                )
                self._async_notify_listeners()
            return

        if text.startswith("enable:"):
            self.is_on = text.split(":")[1].strip() == "1"
            self._async_notify_listeners()
            return

        if text.startswith("level:"):
            try:
                lvl = int(text.split(":")[1].strip())
                if lvl in LEVEL_TO_PRESET:
                    self.level = lvl
                    self._async_notify_listeners()
            except ValueError:
                pass
            return

        match = re.search(r"S:(\d+),L:(\d+)", text)
        if match:
            self.is_on = match.group(1) == "1"
            lvl = int(match.group(2))
            if lvl in LEVEL_TO_PRESET:
                self.level = lvl
            self._async_notify_listeners()

    async def async_set_state(self, enable: bool, level: int | None = None) -> None:
        """Send TURN_ON and/or SET_LEVEL commands over 0xDEAD."""
        async with self._lock:
            if not self._client or not self._client.is_connected:
                raise BleakError(f"Diffuser {self.address} is not connected")

            if enable != self.is_on or level is None:
                power_cmd = (
                    json.dumps(
                        {"action": "TURN_ON", "payload": {"on": 1 if enable else 0}},
                        separators=(",", ":"),
                    )
                    + "-|"
                )
                _LOGGER.debug("Sending command to %s: %s", self.address, power_cmd)
                await self._client.write_gatt_char(UUID_WRITE, b"-|", response=True)
                await self._client.write_gatt_char(
                    UUID_WRITE, power_cmd.encode("utf-8"), response=True
                )
                self.is_on = enable
                await asyncio.sleep(0.5)

            if enable and level is not None:
                level_cmd = (
                    json.dumps(
                        {"action": "SET_LEVEL", "payload": {"intensity": level}},
                        separators=(",", ":"),
                    )
                    + "-|"
                )
                _LOGGER.debug("Sending command to %s: %s", self.address, level_cmd)
                await self._client.write_gatt_char(UUID_WRITE, b"-|", response=True)
                await self._client.write_gatt_char(
                    UUID_WRITE, level_cmd.encode("utf-8"), response=True
                )
                self.level = level
                await asyncio.sleep(0.5)

            self._async_notify_listeners()
