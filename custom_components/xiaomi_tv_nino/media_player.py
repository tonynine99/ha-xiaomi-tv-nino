from __future__ import annotations

import hashlib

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

_APP_THEMES: dict[str, tuple[str, str, str]] = {
    "SmartTube": ("#1e0b16", "#e63946", "SMARTTUBE"),
    "YouTube": ("#1e0b16", "#ff0033", "YOUTUBE"),
    "OTT Navigator": ("#0b1d2e", "#00b4d8", "OTT NAVIGATOR"),
    "Kodi": ("#0b2239", "#17b2e7", "KODI MEDIA"),
    "VRadio": ("#1d1128", "#9b5de5", "VRADIO FM"),
    "HDMI-CEC": ("#11221d", "#2ec4b6", "HDMI-CEC INPUT"),
    "Home Screen": ("#161b22", "#58a6ff", "ANDROID TV HOME"),
    "Xiaomi PatchWall": ("#24160b", "#ff6900", "PATCHWALL"),
    "Kinopoisk": ("#1f1209", "#ff5500", "KINOPOISK"),
    "VLC Player": ("#231409", "#ff8800", "VLC PLAYER"),
}


def _build_retro_poster_svg(app_label: str) -> bytes:
    bg, accent, badge = _APP_THEMES.get(app_label, ("#141824", "#4cc9f0", app_label.upper()[:18]))
    safe_title = app_label.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    safe_badge = badge.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    svg = (
        f'<svg xmlns="http://w3.org" width="800" height="450" viewBox="0 0 800 450">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="{bg}"/>'
        f'<stop offset="100%" stop-color="#090b10"/>'
        f'</linearGradient>'
        f'<linearGradient id="rb" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="#ff595e"/>'
        f'<stop offset="25%" stop-color="#ffca3a"/>'
        f'<stop offset="50%" stop-color="#8ac926"/>'
        f'<stop offset="75%" stop-color="#1982c4"/>'
        f'<stop offset="100%" stop-color="#6a4c93"/>'
        f'</linearGradient></defs>'
        f'<rect width="800" height="450" fill="url(#g)"/>'
        f'<rect x="44" y="38" width="712" height="374" rx="26" fill="none" stroke="{accent}" stroke-opacity="0.35" stroke-width="2"/>'
        f'<rect x="76" y="72" width="140" height="8" rx="4" fill="url(#rb)"/>'
        f'<text x="76" y="122" fill="{accent}" font-family="sans-serif" font-size="20" font-weight="700" letter-spacing="3">{safe_badge}</text>'
        f'<text x="76" y="255" fill="#ffffff" font-family="sans-serif" font-size="54" font-weight="800">{safe_title}</text>'
        f'<text x="76" y="310" fill="#9ba3b4" font-family="sans-serif" font-size="22">XIAOMI TV 4S • LOCAL NATIVE CONTROL</text>'
        f'<rect x="76" y="366" width="648" height="6" rx="3" fill="url(#rb)" opacity="0.85"/>'
        f'</svg>'
    )
    return svg.encode("utf-8")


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
    def media_image_hash(self) -> str | None:
        if not self._coordinator.effective_is_on:
            return None
        label = self._coordinator.friendly_app_name or "Xiaomi TV 4S"
        return hashlib.sha256(label.encode("utf-8")).hexdigest()[:16]

    async def async_get_media_image(self) -> tuple[bytes | None, str | None]:
        if not self._coordinator.effective_is_on:
            return None, None
        label = self._coordinator.friendly_app_name or "Xiaomi TV 4S"
        return _build_retro_poster_svg(label), "image/svg+xml"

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

