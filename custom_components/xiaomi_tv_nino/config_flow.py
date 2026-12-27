from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from androidtvremote2 import AndroidTVRemote, CannotConnect, InvalidAuth
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CERT_FILE,
    CONF_HOST,
    CONF_MAC,
    CONF_NAME,
    CONF_POWER_CYCLE_WAKE,
    CONF_POWER_SENSOR,
    CONF_SETTINGS_STEPS,
    CONF_SLOT_KODI,
    CONF_SLOT_OTT,
    CONF_SLOT_SOLID_EXPLORER,
    CONF_SLOT_TV_MANAGER,
    CONF_SLOT_VRADIO,
    CONF_SLOT_XIAOMI_HOME,
    CONF_WAKE_ENTITY,
    DEFAULT_NAME,
    DOMAIN,
    KEY_FILE,
)

_LOGGER = logging.getLogger(__name__)

SLOT_OPTIONS: list[selector.SelectOptionDict] = [
    {"value": "0", "label": "Disabled (Hidden)"},
    {"value": "1", "label": "Slot 1"},
    {"value": "2", "label": "Slot 2"},
    {"value": "3", "label": "Slot 3"},
    {"value": "4", "label": "Slot 4"},
    {"value": "5", "label": "Slot 5"},
    {"value": "6", "label": "Slot 6"},
    {"value": "7", "label": "Slot 7"},
    {"value": "8", "label": "Slot 8"},
]

SETTINGS_STEP_OPTIONS: list[selector.SelectOptionDict] = [
    {"value": "-1", "label": "Disabled (Hidden)"},
    {"value": "0", "label": "0 Steps Right"},
    {"value": "1", "label": "1 Step Right"},
    {"value": "2", "label": "2 Steps Right"},
    {"value": "3", "label": "3 Steps Right"},
    {"value": "4", "label": "4 Steps Right (Default)"},
    {"value": "5", "label": "5 Steps Right"},
    {"value": "6", "label": "6 Steps Right"},
]

def _slot_selector() -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=SLOT_OPTIONS,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )

def _settings_selector() -> selector.SelectSelector:
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=SETTINGS_STEP_OPTIONS,
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )

class XiaomiTVNinoConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._user_input: dict[str, Any] = {}
        self._remote: AndroidTVRemote | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return XiaomiTVNinoOptionsFlow(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()

            cleaned: dict[str, Any] = {
                CONF_HOST: host,
                CONF_NAME: user_input.get(CONF_NAME, DEFAULT_NAME).strip() or DEFAULT_NAME,
                CONF_MAC: (user_input.get(CONF_MAC) or "").strip(),
                CONF_WAKE_ENTITY: user_input.get(CONF_WAKE_ENTITY),
                CONF_POWER_CYCLE_WAKE: bool(user_input.get(CONF_POWER_CYCLE_WAKE, True)),
                CONF_POWER_SENSOR: user_input.get(CONF_POWER_SENSOR),
                CONF_SLOT_OTT: int(user_input.get(CONF_SLOT_OTT, "1")),
                CONF_SLOT_VRADIO: int(user_input.get(CONF_SLOT_VRADIO, "3")),
                CONF_SLOT_XIAOMI_HOME: int(user_input.get(CONF_SLOT_XIAOMI_HOME, "4")),
                CONF_SLOT_TV_MANAGER: int(user_input.get(CONF_SLOT_TV_MANAGER, "5")),
                CONF_SLOT_SOLID_EXPLORER: int(user_input.get(CONF_SLOT_SOLID_EXPLORER, "6")),
                CONF_SLOT_KODI: int(user_input.get(CONF_SLOT_KODI, "7")),
                CONF_SETTINGS_STEPS: int(user_input.get(CONF_SETTINGS_STEPS, "4")),
            }
            self._user_input = cleaned

            storage = Path(self.hass.config.path(".storage"))
            storage.mkdir(parents=True, exist_ok=True)
            self._remote = AndroidTVRemote(
                client_name="Home Assistant",
                certfile=str(storage / CERT_FILE),
                keyfile=str(storage / KEY_FILE),
                host=host,
            )

            try:
                await self._remote.async_generate_cert_if_missing()
                await self._remote.async_connect()
                self._remote.disconnect()
                return self.async_create_entry(
                    title=cleaned[CONF_NAME],
                    data=cleaned,
                )
            except InvalidAuth:
                try:
                    await self._remote.async_start_pairing()
                    return await self.async_step_pair()
                except Exception:
                    _LOGGER.exception("Failed to start pairing with %s", host)
                    errors["base"] = "cannot_connect"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error connecting to %s", host)
                errors["base"] = "unknown"
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Optional(CONF_MAC, default=""): str,
                vol.Optional(CONF_WAKE_ENTITY): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain=["switch", "button", "script"])
                ),
                vol.Optional(CONF_POWER_CYCLE_WAKE, default=True): bool,
                vol.Optional(CONF_POWER_SENSOR): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor")
                ),
                vol.Optional(CONF_SLOT_OTT, default="1"): _slot_selector(),
                vol.Optional(CONF_SLOT_VRADIO, default="3"): _slot_selector(),
                vol.Optional(CONF_SLOT_XIAOMI_HOME, default="4"): _slot_selector(),
                vol.Optional(CONF_SLOT_TV_MANAGER, default="5"): _slot_selector(),
                vol.Optional(CONF_SLOT_SOLID_EXPLORER, default="6"): _slot_selector(),
                vol.Optional(CONF_SLOT_KODI, default="7"): _slot_selector(),
                vol.Optional(CONF_SETTINGS_STEPS, default="4"): _settings_selector(),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_pair(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None and self._remote is not None:
            pin = user_input["pin"].strip()
            try:
                await self._remote.async_finish_pairing(pin)
                await self._remote.async_connect()
                self._remote.disconnect()
                return self.async_create_entry(
                    title=self._user_input[CONF_NAME],
                    data=self._user_input,
                )
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception:
                _LOGGER.exception("Pairing failed with %s", self._user_input[CONF_HOST])
                errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="pair",
            data_schema=vol.Schema({vol.Required("pin"): str}),
            errors=errors,
        )

class XiaomiTVNinoOptionsFlow(OptionsFlow):
    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        current = {**self._entry.data, **self._entry.options}

        if user_input is not None:
            updated: dict[str, Any] = {
                CONF_HOST: user_input[CONF_HOST].strip(),
                CONF_NAME: user_input.get(CONF_NAME, DEFAULT_NAME).strip() or DEFAULT_NAME,
                CONF_MAC: (user_input.get(CONF_MAC) or "").strip(),
                CONF_WAKE_ENTITY: user_input.get(CONF_WAKE_ENTITY),
                CONF_POWER_CYCLE_WAKE: bool(user_input.get(CONF_POWER_CYCLE_WAKE, True)),
                CONF_POWER_SENSOR: user_input.get(CONF_POWER_SENSOR),
                CONF_SLOT_OTT: int(user_input.get(CONF_SLOT_OTT, "1")),
                CONF_SLOT_VRADIO: int(user_input.get(CONF_SLOT_VRADIO, "3")),
                CONF_SLOT_XIAOMI_HOME: int(user_input.get(CONF_SLOT_XIAOMI_HOME, "4")),
                CONF_SLOT_TV_MANAGER: int(user_input.get(CONF_SLOT_TV_MANAGER, "5")),
                CONF_SLOT_SOLID_EXPLORER: int(user_input.get(CONF_SLOT_SOLID_EXPLORER, "6")),
                CONF_SLOT_KODI: int(user_input.get(CONF_SLOT_KODI, "7")),
                CONF_SETTINGS_STEPS: int(user_input.get(CONF_SETTINGS_STEPS, "4")),
            }
            return self.async_create_entry(title="", data=updated)

        wake_default = current.get(CONF_WAKE_ENTITY)
        power_default = current.get(CONF_POWER_SENSOR)

        schema_fields: dict[Any, Any] = {
            vol.Required(CONF_HOST, default=current.get(CONF_HOST, "")): str,
            vol.Optional(CONF_NAME, default=current.get(CONF_NAME, DEFAULT_NAME)): str,
            vol.Optional(CONF_MAC, default=current.get(CONF_MAC, "")): str,
        }
        if wake_default:
            schema_fields[vol.Optional(CONF_WAKE_ENTITY, default=wake_default)] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["switch", "button", "script"])
            )
        else:
            schema_fields[vol.Optional(CONF_WAKE_ENTITY)] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain=["switch", "button", "script"])
            )

        schema_fields[
            vol.Optional(CONF_POWER_CYCLE_WAKE, default=current.get(CONF_POWER_CYCLE_WAKE, True))
        ] = bool

        if power_default:
            schema_fields[vol.Optional(CONF_POWER_SENSOR, default=power_default)] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor")
            )
        else:
            schema_fields[vol.Optional(CONF_POWER_SENSOR)] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor")
            )

        schema_fields[vol.Optional(CONF_SLOT_OTT, default=str(current.get(CONF_SLOT_OTT, 1)))] = _slot_selector()
        schema_fields[vol.Optional(CONF_SLOT_VRADIO, default=str(current.get(CONF_SLOT_VRADIO, 3)))] = _slot_selector()
        schema_fields[vol.Optional(CONF_SLOT_XIAOMI_HOME, default=str(current.get(CONF_SLOT_XIAOMI_HOME, 4)))] = _slot_selector()
        schema_fields[vol.Optional(CONF_SLOT_TV_MANAGER, default=str(current.get(CONF_SLOT_TV_MANAGER, 5)))] = _slot_selector()
        schema_fields[vol.Optional(CONF_SLOT_SOLID_EXPLORER, default=str(current.get(CONF_SLOT_SOLID_EXPLORER, 6)))] = _slot_selector()
        schema_fields[vol.Optional(CONF_SLOT_KODI, default=str(current.get(CONF_SLOT_KODI, 7)))] = _slot_selector()
        schema_fields[vol.Optional(CONF_SETTINGS_STEPS, default=str(current.get(CONF_SETTINGS_STEPS, 4)))] = _settings_selector()

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(schema_fields),
        )
