from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import APP_BUTTONS, DOMAIN, REMOTE_KEYS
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

    for app_id, (label, app_uri, icon) in APP_BUTTONS.items():
        entities.append(XiaomiTVNinoAppButton(coordinator, app_id, label, app_uri, icon))

    entities.append(XiaomiTVCheckEnergyButton(coordinator))

    async_add_entities(entities)

class _BaseXiaomiButton(ButtonEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: XiaomiTVNinoCoordinator, key_id: str, name: str, icon: str) -> None:
        self._coordinator = coordinator
        self._key_id = key_id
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
        if self._key_id in ("power_on", "check_consumption"):
            return True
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
        if self._key_code == "POWER_ON":
            await self._coordinator.async_turn_on()
        else:
            await self._coordinator.async_send_key(self._key_code)

class XiaomiTVNinoAppButton(_BaseXiaomiButton):
    def __init__(
        self,
        coordinator: XiaomiTVNinoCoordinator,
        app_id: str,
        name: str,
        app_uri: str,
        icon: str,
    ) -> None:
        super().__init__(coordinator, app_id, name, icon)
        self._app_uri = app_uri

    async def async_press(self) -> None:
        await self._coordinator.async_launch_app(self._app_uri)

class XiaomiTVCheckEnergyButton(_BaseXiaomiButton):
    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "check_consumption", "☇ Check Consumption", "mdi:receipt-text-outline")

    async def async_press(self) -> None:
        await self.hass.services.async_call(
            "persistent_notification",
            "create",
            {
                "title": f"☇ {self._coordinator.name} — Energy Report",
                "message": self._coordinator.energy_history_report,
                "notification_id": f"xiaomi_tv_energy_{self._coordinator.host}",
            },
            blocking=False,
        )
