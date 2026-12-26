from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import CONF_HOST, DOMAIN
from .coordinator import XiaomiTVNinoCoordinator

PLATFORMS: list[Platform] = [
    Platform.MEDIA_PLAYER,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
]

OBSOLETE_KEY_IDS = {
    "digit_0",
    "digit_1",
    "digit_2",
    "digit_3",
    "digit_4",
    "digit_5",
    "digit_6",
    "digit_7",
    "digit_8",
    "digit_9",
    "input_source",
    "launch_iptv",
    "launch_youtube",
    "google_assistant",
    "hdmi_1",
    "hdmi_2",
    "hdmi_3",
    "hdmi_cec",
    "settings",
    "menu",
    "launch_ott",
    "launch_vradio",
    "launch_xiaomi_home",
    "launch_tv_manager",
    "launch_solid_explorer",
    "launch_kodi",
}

def _cleanup_obsolete_entities(hass: HomeAssistant, entry: ConfigEntry) -> None:
    host = entry.data.get(CONF_HOST)
    if not host:
        return
    ent_reg = er.async_get(hass)
    obsolete_unique_ids = {f"{host}_{key_id}" for key_id in OBSOLETE_KEY_IDS}
    for entity_entry in er.async_entries_for_config_entry(ent_reg, entry.entry_id):
        if entity_entry.unique_id in obsolete_unique_ids:
            ent_reg.async_remove(entity_entry.entity_id)

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    _cleanup_obsolete_entities(hass, entry)

    coordinator = XiaomiTVNinoCoordinator(hass, entry)
    await coordinator.async_setup()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True

async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: XiaomiTVNinoCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()
    return unload_ok
