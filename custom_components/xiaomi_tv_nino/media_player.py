from __future__ import annotations

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import XiaomiTVNinoCoordinator

POSTER_LOGO_URL = (
    "https://githubusercontent.com"
    "custom_components/xiaomi_tv_nino/brand/logo.png"
)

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
        | MediaPlayerEntityFeature.NEXT_TRACK
        | MediaPlayerEntityFeature.PREVIOUS_TRACK
    )

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{coordinator.host}_media_player"
        self._attr_device_info = coordinator.device_info

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._coordinator.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        return True

    @property
    def state(self) -> MediaPlayerState:
        return MediaPlayerState.ON if self._coordinator.effective_is_on else MediaPlayerState.OFF

    @property
    def is_volume_muted(self) -> bool | None:
        if not self._coordinator.is_connected:
            return None
        return self._coordinator.is_muted

    @property
    def volume_level(self) -> float | None:
        if not self._coordinator.is_connected:
            return None
        if self._coordinator.volume_level is None or self._coordinator.volume_max <= 0:
            return None
        return round(self._coordinator.volume_level / self._coordinator.volume_max, 2)

    @property
    def app_id(self) -> str | None:
        return self._coordinator.current_app if self._coordinator.is_connected else None

    @property
    def app_name(self) -> str | None:
        return self._coordinator.friendly_app_name if self._coordinator.is_connected else None

    @property
    def media_content_type(self) -> MediaType | None:
        if self._coordinator.effective_is_on:
            return MediaType.APP
        return None

    @property
    def media_title(self) -> str | None:
        if not self._coordinator.effective_is_on:
            return None
        return self._coordinator.friendly_app_name or "Xiaomi TV 4S"

    @property
    def media_image_url(self) -> str | None:
        if not self._coordinator.effective_is_on:
            return None
        return POSTER_LOGO_URL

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
        await self._coordinator.async_send_key("MEDIA_PLAY")

    async def async_media_pause(self) -> None:
        await self._coordinator.async_send_key("MEDIA_PAUSE")

    async def async_media_play_pause(self) -> None:
        await self._coordinator.async_send_key("MEDIA_PLAY_PAUSE")

    async def async_media_stop(self) -> None:
        await self._coordinator.async_send_key("MEDIA_STOP")

    async def async_media_next_track(self) -> None:
        await self._coordinator.async_send_key("CHANNEL_UP")

    async def async_media_previous_track(self) -> None:
        await self._coordinator.async_send_key("CHANNEL_DOWN")
