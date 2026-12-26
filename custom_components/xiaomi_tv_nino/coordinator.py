from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from pathlib import Path
import struct
import time
from typing import Any
import zlib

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


def _build_tv_brand_png(size: int = 256) -> bytes:
    """Generate a crisp Mi-orange rounded square TV icon PNG with zero external deps."""
    raw = bytearray()
    r_corner = size * 0.22
    for y in range(size):
        raw.append(0)
        for x in range(size):
            dx = max(r_corner - x, 0.0, x - (size - 1 - r_corner))
            dy = max(r_corner - y, 0.0, y - (size - 1 - r_corner))
            dist = (dx * dx + dy * dy) ** 0.5
            if dist > r_corner + 0.5:
                raw.extend((0, 0, 0, 0))
                continue
            alpha = 255 if dist <= r_corner - 0.5 else int(255 * (r_corner + 0.5 - dist))
            # TV bezel (white)
            in_bezel = (0.18 * size <= x <= 0.82 * size) and (0.24 * size <= y <= 0.66 * size)
            in_screen = (0.23 * size <= x <= 0.77 * size) and (0.29 * size <= y <= 0.61 * size)
            # TV stand (white)
            in_neck = (0.46 * size <= x <= 0.54 * size) and (0.66 * size <= y <= 0.74 * size)
            in_base = (0.33 * size <= x <= 0.67 * size) and (0.74 * size <= y <= 0.79 * size)
            if (in_bezel and not in_screen) or in_neck or in_base:
                raw.extend((255, 255, 255, alpha))
            elif in_screen:
                raw.extend((255, 138, 61, alpha))
            else:
                # Signature Xiaomi orange (#FF6900)
                raw.extend((255, 105, 0, alpha))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")


def _ensure_brand_assets() -> None:
    brand_dir = Path(__file__).parent / "brand"
    brand_dir.mkdir(parents=True, exist_ok=True)
    png_bytes: bytes | None = None
    for filename in ("icon.png", "logo.png"):
        target = brand_dir / filename
        if not target.exists():
            if png_bytes is None:
                png_bytes = _build_tv_brand_png(256)
            target.write_bytes(png_bytes)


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
        await self.hass.async_add_executor_job(_ensure_brand_assets)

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

        if not self.wake_entity:
            _LOGGER.warning("TV %s is in deep sleep and no wake_entity is configured", self.host)
            return

        now = time.monotonic()
        if now - self._last_wake_ts < WAKE_COOLDOWN_SECONDS:
            _LOGGER.debug("Wake cooldown active for %s, skipping duplicate trigger", self.host)
            return
        self._last_wake_ts = now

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
