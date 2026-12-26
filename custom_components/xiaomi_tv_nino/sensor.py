from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfPower
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import XiaomiTVNinoCoordinator


@dataclass(frozen=True, kw_only=True)
class XiaomiTVSensorDescription(SensorEntityDescription):
    value_fn: Callable[[XiaomiTVNinoCoordinator], Any]


SENSORS: tuple[XiaomiTVSensorDescription, ...] = (
    XiaomiTVSensorDescription(
        key="current_app",
        name="Current App",
        icon="mdi:application",
        value_fn=lambda c: c.friendly_app_name if c.is_connected else None,
    ),
    XiaomiTVSensorDescription(
        key="volume_level",
        name="Volume Level",
        icon="mdi:volume-high",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda c: (
            round((c.volume_level / c.volume_max) * 100)
            if c.is_connected and c.volume_max > 0 and c.volume_level is not None
            else None
        ),
    ),
    XiaomiTVSensorDescription(
        key="power_consumption",
        name="Power Consumption",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda c: c.power_watts,
    ),
    XiaomiTVSensorDescription(
        key="connection_status",
        name="Connection Status",
        icon="mdi:lan-connect",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.connection_status_text,
    ),
    XiaomiTVSensorDescription(
        key="model",
        name="Model",
        icon="mdi:television",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.model_name,
    ),
    XiaomiTVSensorDescription(
        key="remote_service_version",
        name="Remote Service Version",
        icon="mdi:tag-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.remote_service_version,
    ),
    XiaomiTVSensorDescription(
        key="last_seen",
        name="Last Seen",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.last_seen,
    ),
    XiaomiTVSensorDescription(
        key="connection_errors",
        name="Connection Errors",
        icon="mdi:alert-circle-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda c: c.connection_errors,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: XiaomiTVNinoCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(XiaomiTVNinoSensor(coordinator, desc) for desc in SENSORS)


class XiaomiTVNinoSensor(SensorEntity):
    entity_description: XiaomiTVSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: XiaomiTVNinoCoordinator,
        description: XiaomiTVSensorDescription,
    ) -> None:
        self._coordinator = coordinator
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.host}_{description.key}"
        self._attr_device_info = coordinator.device_info

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._coordinator.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self._coordinator)

