from __future__ import annotations

from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import XiaomiTVNinoCoordinator

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: XiaomiTVNinoCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            XiaomiTVCurrentAppSensor(coordinator),
            XiaomiTVVolumeLevelSensor(coordinator),
            XiaomiTVStatusSensor(coordinator),
            XiaomiTVModelSensor(coordinator),
            XiaomiTVServiceVersionSensor(coordinator),
            XiaomiTVLastSeenSensor(coordinator),
            XiaomiTVErrorsSensor(coordinator),
            XiaomiTVPowerSensor(coordinator),
            XiaomiTVMonthlyEnergySensor(coordinator),
            XiaomiTVTotalEnergySensor(coordinator),
        ]
    )

class _BaseXiaomiSensor(SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: XiaomiTVNinoCoordinator, key: str, name: str, icon: str) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{coordinator.host}_{key}"
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = coordinator.device_info

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._coordinator.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

class XiaomiTVCurrentAppSensor(_BaseXiaomiSensor):
    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "current_app", "Current App", "mdi:application")

    @property
    def native_value(self) -> str:
        if not self._coordinator.is_connected:
            return "Offline"
        return self._coordinator.friendly_app_name or "Idle"

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        return {"package_name": self._coordinator.current_app}

class XiaomiTVVolumeLevelSensor(_BaseXiaomiSensor):
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "volume_level", "Volume Level", "mdi:volume-high")

    @property
    def native_value(self) -> int | None:
        if not self._coordinator.is_connected:
            return None
        return self._coordinator.volume_level

    @property
    def extra_state_attributes(self) -> dict[str, int | bool]:
        return {
            "max": self._coordinator.volume_max,
            "muted": self._coordinator.is_muted,
        }

class XiaomiTVStatusSensor(_BaseXiaomiSensor):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "connection_status", "Connection Status", "mdi:television-classic")

    @property
    def native_value(self) -> str:
        return self._coordinator.connection_status_text

class XiaomiTVModelSensor(_BaseXiaomiSensor):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "model_info", "TV Model", "mdi:information-outline")

    @property
    def native_value(self) -> str:
        return self._coordinator.model_name

class XiaomiTVServiceVersionSensor(_BaseXiaomiSensor):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "remote_service_version", "Remote Service Version", "mdi:chip")

    @property
    def native_value(self) -> str | None:
        return self._coordinator.remote_service_version

class XiaomiTVLastSeenSensor(_BaseXiaomiSensor):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "last_seen", "Last Seen", "mdi:clock-check-outline")

    @property
    def native_value(self) -> datetime | None:
        return self._coordinator.last_seen

class XiaomiTVErrorsSensor(_BaseXiaomiSensor):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "connection_errors", "Connection Errors", "mdi:alert-circle-outline")

    @property
    def native_value(self) -> int:
        return self._coordinator.connection_errors

class XiaomiTVPowerSensor(_BaseXiaomiSensor):
    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "power_watts", "☇ Power Now", "mdi:flash")

    @property
    def available(self) -> bool:
        return self._coordinator.power_sensor is not None

    @property
    def native_value(self) -> float | None:
        return self._coordinator.power_watts

class XiaomiTVMonthlyEnergySensor(_BaseXiaomiSensor):
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "monthly_energy_kwh", "☇ Monthly Energy", "mdi:calendar-month")

    @property
    def available(self) -> bool:
        return self._coordinator.power_sensor is not None

    @property
    def native_value(self) -> float:
        return self._coordinator.monthly_energy_kwh

class XiaomiTVTotalEnergySensor(_BaseXiaomiSensor):
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, coordinator: XiaomiTVNinoCoordinator) -> None:
        super().__init__(coordinator, "total_energy_kwh", "☇ Total Energy", "mdi:counter")

    @property
    def available(self) -> bool:
        return self._coordinator.power_sensor is not None

    @property
    def native_value(self) -> float:
        return self._coordinator.total_energy_kwh

