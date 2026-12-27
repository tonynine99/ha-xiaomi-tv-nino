from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv, entity_registry as er

from .const import APP_BUTTONS, DOMAIN, REMOTE_KEYS, SLOT_APP_BUTTONS
from .coordinator import XiaomiTVNinoCoordinator

PLATFORMS: list[Platform] = [
    Platform.MEDIA_PLAYER,
    Platform.BUTTON,
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
]

SERVICE_SEND_RAW = "send_raw"
SEND_RAW_SCHEMA = vol.Schema(
    {
        vol.Optional("key_code"): cv.string,
        vol.Optional("app_link"): cv.string,
        vol.Optional("macro_input_ok", default=False): cv.boolean,
    }
)

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = XiaomiTVNinoCoordinator(hass, entry)
    await coordinator.async_setup()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await _cleanup_stale_entities(hass, entry, coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if not hass.services.has_service(DOMAIN, SERVICE_SEND_RAW):

        async def _handle_send_raw(call: ServiceCall) -> None:
            key_code = call.data.get("key_code")
            app_link = call.data.get("app_link")
            macro_input_ok = bool(call.data.get("macro_input_ok", False))
            for coord in list(hass.data.get(DOMAIN, {}).values()):
                if isinstance(coord, XiaomiTVNinoCoordinator):
                    await coord.async_send_raw(
                        key_code=key_code,
                        app_link=app_link,
                        macro_input_ok=macro_input_ok,
                    )

        hass.services.async_register(
            DOMAIN,
            SERVICE_SEND_RAW,
            _handle_send_raw,
            schema=SEND_RAW_SCHEMA,
        )

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True

async def _cleanup_stale_entities(
    hass: HomeAssistant, entry: ConfigEntry, coordinator: XiaomiTVNinoCoordinator
) -> None:
    host = coordinator.host
    ent_reg = er.async_get(hass)
    valid_unique_ids: set[str] = {
        f"{host}_media_player",
        f"{host}_online",
        f"{host}_connection_status",
        f"{host}_current_app",
        f"{host}_volume_level",
        f"{host}_model_info",
        f"{host}_remote_version",
        f"{host}_last_seen",
        f"{host}_connection_errors",
        f"{host}_power_now",
        f"{host}_monthly_energy",
        f"{host}_total_energy",
        f"{host}_check_consumption",
    }
    for key in REMOTE_KEYS:
        valid_unique_ids.add(f"{host}_btn_{key}")
    for key in APP_BUTTONS:
        valid_unique_ids.add(f"{host}_btn_{key}")
    for key, (_name, slot_conf_key, _pkg, _icon, _default_slot) in SLOT_APP_BUTTONS.items():
        if coordinator.get_app_slot(slot_conf_key) > 0:
            valid_unique_ids.add(f"{host}_btn_{key}")
    if coordinator.get_settings_steps() >= 0:
        valid_unique_ids.add(f"{host}_btn_launch_settings")

    for entity_entry in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
        if entity_entry.unique_id not in valid_unique_ids:
            ent_reg.async_remove(entity_entry.entity_id)

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: XiaomiTVNinoCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()
        if not hass.data.get(DOMAIN):
            hass.services.async_remove(DOMAIN, SERVICE_SEND_RAW)
    return unload_ok

async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)

