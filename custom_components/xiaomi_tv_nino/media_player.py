from __future__ import annotations

from pathlib import Path
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import APP_ICONS, DOMAIN
from .coordinator import XiaomiTVNinoCoordinator

ICONS_DIR = Path(__file__).parent / "icons"

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: XiaomiTVNinoCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([XiaomiTVNinoMediaPlayer(coordinator)])

class XiaomiTVNinoMediaPlayer(MediaPlayerEntity):
    _attr_has_entity_name = True
    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.TV
    _attr_supported_features = (
        MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.TURN_OFF
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.VOLUME_MUTE
        | MediaPlayerEntityFeature.PLAY
        | MediaPlayerEntityFeature.PAUSE
        | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.PREVIOUS_TRACK
        | MediaPlayerEntityFeature.NEXT_TRACK
    )

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{coordinator.host}_media_player"
        self._attr_device_info = coordinator.device_info

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            self._coordinator.async_add_listener(self.async_write_ha_state)
        )

    @property
    def state(self) -> MediaPlayerState:
        return MediaPlayerState.ON if self._coordinator.effective_is_on else MediaPlayerState.OFF

    @property
    def available(self) -> bool:
        return True

    @property
    def app_id(self) -> str | None:
        if not self._coordinator.effective_is_on:
            return None
        return self._coordinator.current_app

    @property
    def app_name(self) -> str | None:
        if not self._coordinator.effective_is_on:
            return None
        return self._coordinator.friendly_app_name

    @property
    def media_title(self) -> str | None:
        return self.app_name

    def _get_current_icon_path(self) -> Path | None:
        if not self._coordinator.effective_is_on:
            return None
        pkg = self._coordinator.current_app
        if not pkg:
            return None
        icon_name = APP_ICONS.get(pkg)
        if not icon_name:
            return None
        path = ICONS_DIR / icon_name
        return path if path.exists() else None

    @property
    def media_image_url(self) -> str | None:
        icon_path = self._get_current_icon_path()
        if icon_path is None:
            return None
        return self.get_browse_image_url("app", icon_path.stem)

    async def async_get_media_image(self) -> tuple[bytes | None, str | None]:
        icon_path = self._get_current_icon_path()
        if icon_path is None:
            return None, None
        data = await self.hass.async_add_executor_job(icon_path.read_bytes)
        return data, "image/png"

    @property
    def volume_level(self) -> float | None:
        if (
            self._coordinator.volume_level is None
            or self._coordinator.volume_max <= 0
        ):
            return None
        return min(
            1.0,
            max(0.0, self._coordinator.volume_level / self._coordinator.volume_max),
        )

    @property
    def is_volume_muted(self) -> bool | None:
        if not self._coordinator.is_connected:
            return None
        return self._coordinator.is_muted

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "host": self._coordinator.host,
            "connection_status": self._coordinator.connection_status_text,
            "raw_app_package": self._coordinator.current_app,
            "power_watts": self._coordinator.power_watts,
            "monthly_energy_kwh": self._coordinator.monthly_energy_kwh,
            "total_energy_kwh": self._coordinator.total_energy_kwh,
        }

    async def async_turn_on(self) -> None:
        await self._coordinator.async_turn_on()

    async def async_turn_off(self) -> None:
        await self._coordinator.async_turn_off()

    async def async_volume_up(self) -> None:
        await self._coordinator.async_send_key("VOLUME_UP")

    async def async_volume_down(self) -> None:
        await self._coordinator.async_send_key("VOLUME_DOWN")

    async def async_mute_volume(self, mute: bool) -> None:
        await self._coordinator.async_send_key("VOLUME_MUTE")

    async def async_media_play(self) -> None:
        await self._coordinator.async_send_key("MEDIA_PLAY_PAUSE")

    async def async_media_pause(self) -> None:
        await self._coordinator.async_send_key("MEDIA_PLAY_PAUSE")

    async def async_media_play_pause(self) -> None:
        await self._coordinator.async_send_key("MEDIA_PLAY_PAUSE")

    async def async_media_stop(self) -> None:
        await self._coordinator.async_send_key("MEDIA_STOP")

    async def async_media_previous_track(self) -> None:
        await self._coordinator.async_send_key("CHANNEL_DOWN")

    async def async_media_next_track(self) -> None:
        await self._coordinator.async_send_key("CHANNEL_UP")

