from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from pathlib import Path
import time
from typing import Any

from androidtvremote2 import AndroidTVRemote, CannotConnect, ConnectionClosed

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_ENTITY_ID, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo

from .const import (
    CERT_FILE,
    CONF_HOST,
    CONF_IPTV_URL,
    CONF_NAME,
    CONF_POWER_CYCLE_WAKE,
    CONF_POWER_SENSOR,
    CONF_WAKE_ENTITY,
    DEFAULT_IPTV_URL,
    DEFAULT_NAME,
    DOMAIN,
    KEY_FILE,
    POWER_CYCLE_DELAY,
    POWER_ON_THRESHOLD_WATTS,
    WAKE_COOLDOWN_SECONDS,
    format_app_name,
)

_LOGGER = logging.getLogger(__name__)

class XiaomiTVNinoCoordinator:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._listeners: list[callback] = []

        opts = {**entry.data, **entry.options}
        self.host: str = opts[CONF_HOST]
        self.name: str = opts.get(CONF_NAME, DEFAULT_NAME)
        self.wake_entity: str | None = opts.get(CONF_WAKE_ENTITY)
        self.power_cycle_wake: bool = opts.get(CONF_POWER_CYCLE_WAKE, True)
        self.power_sensor: str | None = opts.get(CONF_POWER_SENSOR)
        self.iptv_url: str = opts.get(CONF_IPTV_URL, DEFAULT_IPTV_URL)

        storage = Path(hass.config.path(".storage"))
        storage.mkdir(parents=True, exist_ok=True)
        self._remote = AndroidTVRemote(
            client_name="Home Assistant",
            certfile=str(storage / CERT_FILE),
            keyfile=str(storage / KEY_FILE),
            host=self.host,
        )

        self.is_connected: bool = False
        self.is_tv_on: bool = False
        self.current_app: str | None = None
        self.volume_level: int | None = None
        self.volume_max: int = 0
        self.is_muted: bool = False
        self.last_seen: datetime | None = None
        self.connection_errors: int = 0
        self._last_wake_ts: float = 0.0
        self._connect_task: asyncio.Task[None] | None = None

    @property
    def device_info(self) -> DeviceInfo:
        dev = self._remote.device_info or {}
        return DeviceInfo(
            identifiers={(DOMAIN, self.host)},
            name=self.name,
            manufacturer="TN9",
            model=dev.get("model", "MiTV-MSSP1 (L55M5-5ARU)"),
            sw_version=dev.get("sw_version"),
            hw_version="Ethernet / Wi-Fi TCP :6466 + :6467",
            configuration_url="https://github.com",
        )

    @property
    def model_name(self) -> str:
        dev = self._remote.device_info or {}
        return dev.get("model", "MiTV-MSSP1")

    @property
    def remote_service_version(self) -> str | None:
        dev = self._remote.device_info or {}
        return dev.get("sw_version")

    @property
    def friendly_app_name(self) -> str | None:
        return format_app_name(self.current_app)

    @property
    def power_watts(self) -> float | None:
        if not self.power_sensor:
            return None
        state = self.hass.states.get(self.power_sensor)
        if not state or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        try:
            return float(state.state)
        except ValueError:
            return None

    @property
    def connection_status_text(self) -> str:
        if self.is_connected and self.is_tv_on:
            return "Connected"
        if self.is_connected and not self.is_tv_on:
            return "Standby"
        watts = self.power_watts
        if watts is not None and watts >= POWER_ON_THRESHOLD_WATTS:
            return "Booting"
        return "Deep Sleep"

    @property
    def effective_is_on(self) -> bool:
        if self.is_connected:
            return self.is_tv_on
        watts = self.power_watts
        if watts is not None:
            return watts >= POWER_ON_THRESHOLD_WATTS
        return False

    @callback
    def async_add_listener(self, update_callback: callback) -> callback:
        self._listeners.append(update_callback)

        @callback
        def remove_listener() -> None:
            if update_callback in self._listeners:
                self._listeners.remove(update_callback)

        return remove_listener

    @callback
    def _notify_listeners(self) -> None:
        for listener in list(self._listeners):
            listener()

    def _touch_last_seen(self) -> None:
        self.last_seen = datetime.now(timezone.utc)
