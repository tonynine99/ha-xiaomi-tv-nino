from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.components.persistent_notification import async_create
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import APP_BUTTONS, DOMAIN, REMOTE_KEYS, SLOT_APP_BUTTONS
from .coordinator import XiaomiTVNinoCoordinator

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: XiaomiTVNinoCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[ButtonEntity] = [
        XiaomiTVNinoKeyButton(coordinator, key, name, key_code, icon)
        for key, (name, key_code, icon) in REMOTE_KEYS.items()
    ]
    for key, (name, app_link, icon) in APP_BUTTONS.items():
        entities.append(XiaomiTVNinoAppButton(coordinator, key, name, app_link, icon))

    for key, (name, slot_conf_key, target_pkg, icon, _default_slot) in SLOT_APP_BUTTONS.items():
        slot_num = coordinator.get_app_slot(slot_conf_key)
        if slot_num > 0:
            entities.append(
                XiaomiTVNinoSlotAppButton(
                    coordinator, key, name, slot_conf_key, target_pkg, icon
                )
            )

    if coordinator.get_settings_steps() >= 0:
        entities.append(XiaomiTVNinoSettingsButton(coordinator))

    entities.append(XiaomiTVNinoCheckConsumptionButton(coordinator))
    async_add_entities(entities)

class XiaomiTVNinoKeyButton(ButtonEntity):
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: XiaomiTVNinoCoordinator,
        key: str,
        name: str,
        key_code: str,
        icon: str,
    ) -> None:
        self._coordinator = coordinator
        self._key_code = key_code
        self._attr_unique_id = f"{coordinator.host}_btn_{key}"
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = coordinator.device_info

    async def async_press(self) -> None:
        if self._key_code == "POWER_ON":
            await self._coordinator.async_turn_on()
        else:
            await self._coordinator.async_send_key(self._key_code)

class XiaomiTVNinoAppButton(ButtonEntity):
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: XiaomiTVNinoCoordinator,
        key: str,
        name: str,
        app_link: str,
        icon: str,
    ) -> None:
        self._coordinator = coordinator
        self._app_link = app_link
        self._attr_unique_id = f"{coordinator.host}_btn_{key}"
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = coordinator.device_info

    async def async_press(self) -> None:
        await self._coordinator.async_launch_app(self._app_link)

class XiaomiTVNinoSlotAppButton(ButtonEntity):
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: XiaomiTVNinoCoordinator,
        key: str,
        name: str,
        slot_conf_key: str,
        target_pkg: str,
        icon: str,
    ) -> None:
        self._coordinator = coordinator
        self._slot_conf_key = slot_conf_key
        self._target_pkg = target_pkg
        self._attr_unique_id = f"{coordinator.host}_btn_{key}"
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = coordinator.device_info

    async def async_press(self) -> None:
        slot_num = self._coordinator.get_app_slot(self._slot_conf_key)
        await self._coordinator.async_launch_slot_app(slot_num, self._target_pkg)

class XiaomiTVNinoSettingsButton(ButtonEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{coordinator.host}_btn_launch_settings"
        self._attr_name = "◳ ▸ Settings"
        self._attr_icon = "mdi:cog"
        self._attr_device_info = coordinator.device_info

    async def async_press(self) -> None:
        await self._coordinator.async_launch_settings()

class XiaomiTVNinoCheckConsumptionButton(ButtonEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{coordinator.host}_check_consumption"
        self._attr_name = "☇ Check Consumption"
        self._attr_icon = "mdi:receipt-text-clock"
        self._attr_device_info = coordinator.device_info

    async def async_press(self) -> None:
        async_create(
            self.hass,
            self._coordinator.energy_history_report,
            title=f"{self._coordinator.name} — Energy Consumption",
            notification_id=f"{DOMAIN}_energy_{self._coordinator.host}",
        )
