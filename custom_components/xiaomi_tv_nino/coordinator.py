from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from pathlib import Path
import socket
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
    CONF_MAC,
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


def _send_magic_packet(mac_address: str) -> None:
    clean = mac_address.replace(":", "").replace("-", "").strip()
    if len(clean) != 12:
        return
    packet = b"\xff" * 6 + bytes.fromhex(clean) * 16
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(packet, ("255.255.255.255", 9))


class XiaomiTVNinoCoordinator:
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._listeners: list[callback] = []

        opts = {**entry.data, **entry.options}
        self.host: str = opts[CONF_HOST]
        self.name: str = opts.get(CONF_NAME, DEFAULT_NAME)
        self.mac: str = (opts.get(CONF_MAC) or "").strip()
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
        if self._last_wake_ts > 0 and (time.monotonic() - self._last_wake_ts) < 45:
            return "Booting"
        return "Deep Sleep"

    @property
    def effective_is_on(self) -> bool:
        if self.is_connected:
            return self.is_tv_on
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
    @callback
    def _on_is_on_updated(self, is_on: bool) -> None:
        self.is_tv_on = is_on
        self._touch_last_seen()
        self._notify_listeners()

    @callback
    def _on_current_app_updated(self, current_app: str) -> None:
        self.current_app = current_app
        self._touch_last_seen()
        self._notify_listeners()

    @callback
    def _on_volume_info_updated(self, volume_info: dict[str, Any]) -> None:
        self.volume_level = volume_info.get("level")
        self.volume_max = volume_info.get("max", 0)
        self.is_muted = bool(volume_info.get("muted", False))
        self._touch_last_seen()
        self._notify_listeners()

    @callback
    def _on_is_available_updated(self, is_available: bool) -> None:
        self.is_connected = is_available
        if is_available:
            self._touch_last_seen()
        else:
            self.is_tv_on = False
        self._notify_listeners()

    async def async_setup(self) -> None:
        self._remote.add_is_on_updated_callback(self._on_is_on_updated)
        self._remote.add_current_app_updated_callback(self._on_current_app_updated)
        self._remote.add_volume_info_updated_callback(self._on_volume_info_updated)
        self._remote.add_is_available_updated_callback(self._on_is_available_updated)

        self._connect_task = self.hass.async_create_background_task(
            self._async_initial_connect(),
            f"{DOMAIN}_{self.host}_connect",
        )

    async def _async_initial_connect(self) -> None:
        try:
            await self._remote.async_generate_cert_if_missing()
            await self._remote.async_connect()
            self.is_connected = True
            self.is_tv_on = bool(self._remote.is_on)
            self.current_app = self._remote.current_app
            vol = self._remote.volume_info or {}
            self.volume_level = vol.get("level")
            self.volume_max = vol.get("max", 0)
            self.is_muted = bool(vol.get("muted", False))
            self._touch_last_seen()
        except CannotConnect:
            _LOGGER.debug("TV %s is currently asleep/unreachable on startup", self.host)
            self.is_connected = False
            self.is_tv_on = False
        except Exception:
            self.connection_errors += 1
            _LOGGER.debug("Initial connection check error for %s", self.host, exc_info=True)
        finally:
            self._notify_listeners()
            self._remote.keep_reconnecting()

    async def async_shutdown(self) -> None:
        if self._connect_task and not self._connect_task.done():
            self._connect_task.cancel()
        self._remote.disconnect()

    async def async_send_key(self, key_code: str) -> None:
        if not self.is_connected:
            _LOGGER.debug("Ignored key %s: TV %s is in deep sleep", key_code, self.host)
            return
        try:
            if key_code == "LONG_HOME":
                self._remote.send_key_command("HOME", "START_LONG")
                await asyncio.sleep(0.6)
                self._remote.send_key_command("HOME", "END_LONG")
            else:
                self._remote.send_key_command(key_code)
            self._touch_last_seen()
        except ConnectionClosed:
            self.is_connected = False
            self.is_tv_on = False
            self._notify_listeners()
        except Exception:
            self.connection_errors += 1
            self._notify_listeners()

    async def async_launch_app(self, app_link: str) -> None:
        if not self.is_connected or not app_link:
            return
        try:
            self._remote.send_launch_app_command(app_link)
            self._touch_last_seen()
        except ConnectionClosed:
            self.is_connected = False
            self.is_tv_on = False
            self._notify_listeners()
        except Exception:
            self.connection_errors += 1
            self._notify_listeners()

    async def async_turn_off(self) -> None:
        if self.is_connected and self.is_tv_on:
            await self.async_send_key("POWER")

    async def async_turn_on(self) -> None:
        if self.is_connected:
            if not self.is_tv_on:
                await self.async_send_key("POWER")
            return

        if self.mac:
            try:
                await self.hass.async_add_executor_job(_send_magic_packet, self.mac)
                self._last_wake_ts = time.monotonic()
                self._notify_listeners()
                return
            except Exception:
                _LOGGER.debug("WoL packet failed for %s", self.mac, exc_info=True)

        if not self.wake_entity:
            _LOGGER.warning("TV %s is in deep sleep and no MAC or wake_entity is configured", self.host)
            return

        now = time.monotonic()
        if now - self._last_wake_ts < WAKE_COOLDOWN_SECONDS:
            _LOGGER.debug("Wake cooldown active for %s, skipping duplicate trigger", self.host)
            return
        self._last_wake_ts = now
        self._notify_listeners()

        domain = self.wake_entity.split(".", 1)[0]
        if domain == "switch":
            state = self.hass.states.get(self.wake_entity)
            is_plug_on = state is not None and state.state == STATE_ON
            if is_plug_on and self.power_cycle_wake:
                await self.hass.services.async_call(
                    "switch", "turn_off", {ATTR_ENTITY_ID: self.wake_entity}, blocking=True
                )
                await asyncio.sleep(POWER_CYCLE_DELAY)
            await self.hass.services.async_call(
                "switch", "turn_on", {ATTR_ENTITY_ID: self.wake_entity}, blocking=True
            )
        elif domain == "button":
            await self.hass.services.async_call(
                "button", "press", {ATTR_ENTITY_ID: self.wake_entity}, blocking=True
            )
        elif domain == "script":
            await self.hass.services.async_call(
                "script", "turn_on", {ATTR_ENTITY_ID: self.wake_entity}, blocking=True
            )
        else:
            await self.hass.services.async_call(
                domain, "turn_on", {ATTR_ENTITY_ID: self.wake_entity}, blocking=True
            )
