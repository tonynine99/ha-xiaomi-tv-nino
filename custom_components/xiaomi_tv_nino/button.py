from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DEFAULT_SMARTTUBE_URL, DIGIT_KEYS, DOMAIN, REMOTE_KEYS
from .coordinator import XiaomiTVNinoCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: XiaomiTVNinoCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[ButtonEntity] = []

    for key_id, (label, key_code, icon) in REMOTE_KEYS.items():
        entities.append(XiaomiTVNinoKeyButton(coordinator, key_id, label, key_code, icon))

    for key_id, (label, key_code, icon) in DIGIT_KEYS.items():
        entities.append(XiaomiTVNinoKeyButton(coordinator, key_id, label, key_code, icon))

    entities.append(XiaomiTVNinoLaunchSmartTubeButton(coordinator))
    entities.append(XiaomiTVNinoLaunchIPTVButton(coordinator))
    async_add_entities(entities)


class _BaseXiaomiButton(ButtonEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: XiaomiTVNinoCoordinator, key_id: str, name: str, icon: str) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{coordinator.host}_{key_id}"
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = coordinator.device_info

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._coordinator.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        return self._coordinator.is_connected


class XiaomiTVNinoKeyButton(_BaseXiaomiButton):
    def __init__(
        self,
        coordinator: XiaomiTVNinoCoordinator,
        key_id: str,
        name: str,
        key_code: str,
        icon: str,
    ) -> None:
        super().__init__(coordinator, key_id, name, icon)
        self._key_code = key_code

    async def async_press(self) -> None:
        await self._coordinator.async_send_key(self._key_code)


class XiaomiTVNinoLaunchSmartTubeButton(_BaseXiaomiButton):
    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "launch_smarttube", "Launch SmartTube / YouTube", "mdi:youtube")

    async def async_press(self) -> None:
        await self._coordinator.async_launch_app(DEFAULT_SMARTTUBE_URL)


class XiaomiTVNinoLaunchIPTVButton(_BaseXiaomiButton):
    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "launch_iptv", "Launch OTT Navigator / IPTV", "mdi:television-classic")

    async def async_press(self) -> None:
        await self._coordinator.async_launch_app(self._coordinator.iptv_url)
