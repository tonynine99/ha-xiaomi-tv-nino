from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import json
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
from homeassistant.helpers.event import async_track_time_interval

from .const import (
    CERT_FILE,
    CONF_HOST,
    CONF_MAC,
    CONF_NAME,
    CONF_POWER_CYCLE_WAKE,
    CONF_POWER_SENSOR,
    CONF_SETTINGS_STEPS,
    CONF_WAKE_ENTITY,
    DEFAULT_NAME,
    DOMAIN,
    ENERGY_FILE,
    KEY_FILE,
    POWER_CYCLE_DELAY,
    SLOT_APP_BUTTONS,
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
        self._opts = opts
        self.host: str = opts[CONF_HOST]
        self.name: str = opts.get(CONF_NAME, DEFAULT_NAME)
        self.mac: str = (opts.get(CONF_MAC) or "").strip()
        self.wake_entity: str | None = opts.get(CONF_WAKE_ENTITY)
        self.power_cycle_wake: bool = opts.get(CONF_POWER_CYCLE_WAKE, True)
        self.power_sensor: str | None = opts.get(CONF_POWER_SENSOR)

        storage = Path(hass.config.path(".storage"))
        storage.mkdir(parents=True, exist_ok=True)
        self._energy_path = storage / ENERGY_FILE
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
        self._unsub_energy_timer: callback | None = None

        self._energy_data: dict[str, Any] = {
            "total_kwh": 0.0,
            "current_month": datetime.now().strftime("%Y-%m"),
            "monthly_kwh": 0.0,
            "history": {},
        }
        self._last_energy_tick: float = time.monotonic()
        self._last_energy_save: float = time.monotonic()
        self._load_energy_safe()

    def get_app_slot(self, slot_conf_key: str) -> int:
        default_slot = 0
        for _key, (_name, conf_k, _pkg, _icon, def_val) in SLOT_APP_BUTTONS.items():
            if conf_k == slot_conf_key:
                default_slot = def_val
                break
        val = self._opts.get(slot_conf_key, default_slot)
        try:
            return int(val)
        except (TypeError, ValueError):
            return default_slot

    def get_settings_steps(self) -> int:
        val = self._opts.get(CONF_SETTINGS_STEPS, 4)
        try:
            return int(val)
        except (TypeError, ValueError):
            return 4

    def _load_energy_safe(self) -> None:
        try:
            if self._energy_path.exists():
                raw = json.loads(self._energy_path.read_text(encoding="utf-8"))
                host_data = raw.get(self.host)
                if isinstance(host_data, dict):
                    self._energy_data["total_kwh"] = float(host_data.get("total_kwh", 0.0))
                    self._energy_data["current_month"] = str(
                        host_data.get("current_month", datetime.now().strftime("%Y-%m"))
                    )
                    self._energy_data["monthly_kwh"] = float(host_data.get("monthly_kwh", 0.0))
                    hist = host_data.get("history", {})
                    if isinstance(hist, dict):
                        self._energy_data["history"] = hist
            self._rollover_month_if_needed()
        except Exception:
            _LOGGER.debug("Energy load skipped safely for %s", self.host, exc_info=True)

    def _save_energy_safe(self) -> None:
        try:
            raw: dict[str, Any] = {}
            if self._energy_path.exists():
                try:
                    raw = json.loads(self._energy_path.read_text(encoding="utf-8"))
                except Exception:
                    raw = {}
            raw[self.host] = self._energy_data
            self._energy_path.write_text(json.dumps(raw, indent=2), encoding="utf-8")
        except Exception:
            _LOGGER.debug("Energy save skipped safely for %s", self.host, exc_info=True)

    def _rollover_month_if_needed(self) -> None:
        now_ym = datetime.now().strftime("%Y-%m")
        saved_ym = self._energy_data.get("current_month", now_ym)
        if saved_ym != now_ym:
            history = self._energy_data.setdefault("history", {})
            history[saved_ym] = round(float(self._energy_data.get("monthly_kwh", 0.0)), 3)
            self._energy_data["current_month"] = now_ym
            self._energy_data["monthly_kwh"] = 0.0

    @callback
    def _on_energy_tick(self, _now: datetime | None = None) -> None:
        try:
            now_mono = time.monotonic()
            dt = now_mono - self._last_energy_tick
            self._last_energy_tick = now_mono
            self._rollover_month_if_needed()

            watts = self.power_watts
            if watts is not None and 0.0 < watts < 1000.0 and 0.0 < dt < 300.0:
                delta_kwh = (watts * dt) / 3_600_000.0
                self._energy_data["total_kwh"] = float(self._energy_data.get("total_kwh", 0.0)) + delta_kwh
                self._energy_data["monthly_kwh"] = float(self._energy_data.get("monthly_kwh", 0.0)) + delta_kwh

            if now_mono - self._last_energy_save >= 300.0:
                self._last_energy_save = now_mono
                self.hass.async_add_executor_job(self._save_energy_safe)

            self._notify_listeners()
        except Exception:
            _LOGGER.debug("Energy tick skipped safely for %s", self.host, exc_info=True)

    @property
    def monthly_energy_kwh(self) -> float:
        return round(float(self._energy_data.get("monthly_kwh", 0.0)), 3)

    @property
    def total_energy_kwh(self) -> float:
        return round(float(self._energy_data.get("total_kwh", 0.0)), 3)

    @property
    def energy_history_report(self) -> str:
        self._rollover_month_if_needed()
        cur_ym = self._energy_data.get("current_month", datetime.now().strftime("%Y-%m"))
        cur_val = self.monthly_energy_kwh
        tot_val = self.total_energy_kwh
        now_w = self.power_watts

        lines = [
            f"Current Power: {f'{now_w:.1f} W' if now_w is not None else 'N/A (no power sensor)'}",
            f"This Month ({cur_ym}): {cur_val:.3f} kWh",
            f"All-Time Total: {tot_val:.3f} kWh",
        ]
        history: dict[str, Any] = self._energy_data.get("history", {})
        if history:
            lines.append("")
            lines.append("Previous Months:")
            for ym in sorted(history.keys(), reverse=True)[:12]:
                lines.append(f"• {ym}: {float(history[ym]):.3f} kWh")
        return "\n".join(lines)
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

        self._unsub_energy_timer = async_track_time_interval(
            self.hass, self._on_energy_tick, timedelta(seconds=30)
        )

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
        if self._unsub_energy_timer:
            self._unsub_energy_timer()
            self._unsub_energy_timer = None
        await self.hass.async_add_executor_job(self._save_energy_safe)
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
            elif key_code == "REBOOT_TV":
                self._remote.send_key_command("POWER", "START_LONG")
                await asyncio.sleep(1.8)
                self._remote.send_key_command("POWER", "END_LONG")
                await asyncio.sleep(0.6)
                self._remote.send_key_command("DPAD_DOWN")
                await asyncio.sleep(0.3)
                self._remote.send_key_command("DPAD_CENTER")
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

    async def async_launch_slot_app(self, slot_num: int, target_pkg: str) -> None:
        if not self.is_connected or slot_num <= 0:
            return
        if self.current_app == target_pkg:
            _LOGGER.debug("App %s is already active on %s, skipping slot macro", target_pkg, self.host)
            return
        await self.async_send_key("HOME")
        await asyncio.sleep(0.8)
        await self.async_send_key("HOME")
        await asyncio.sleep(0.45)
        for _ in range(slot_num - 1):
            await self.async_send_key("DPAD_RIGHT")
            await asyncio.sleep(0.30)
        await self.async_send_key("DPAD_CENTER")

    async def async_launch_settings(self) -> None:
        steps = self.get_settings_steps()
        if not self.is_connected or steps < 0:
            return
        if self.current_app == "com.android.tv.settings":
            _LOGGER.debug("Settings is already active on %s, skipping macro", self.host)
            return
        await self.async_send_key("HOME")
        await asyncio.sleep(0.8)
        await self.async_send_key("HOME")
        await asyncio.sleep(0.45)
        await self.async_send_key("DPAD_UP")
        await asyncio.sleep(0.35)
        for _ in range(steps):
            await self.async_send_key("DPAD_RIGHT")
            await asyncio.sleep(0.30)
        await self.async_send_key("DPAD_CENTER")

    async def async_send_raw(
        self,
        key_code: str | None = None,
        app_link: str | None = None,
        macro_input_ok: bool = False,
    ) -> None:
        if macro_input_ok:
            await self.async_send_key("TV_INPUT")
            await asyncio.sleep(0.5)
            await self.async_send_key("DPAD_CENTER")
        if key_code:
            await self.async_send_key(key_code.strip())
        if app_link:
            await self.async_launch_app(app_link.strip())

    async def async_turn_off(self) -> None:
        if self.is_connected and self.is_tv_on:
            await self.async_send_key("POWER")

    async def async_turn_on(self) -> None:
        if self.is_connected and self.is_tv_on:
            return

        if self.is_connected and not self.is_tv_on:
            await self.async_send_key("WAKEUP")

        if self.mac:
            try:
                await self.hass.async_add_executor_job(_send_magic_packet, self.mac)
                self._last_wake_ts = time.monotonic()
                self._notify_listeners()
                return
            except Exception:
                _LOGGER.debug("WoL packet failed for %s", self.mac, exc_info=True)

        if self.is_connected and not self.is_tv_on:
            await self.async_send_key("POWER")
            return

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
