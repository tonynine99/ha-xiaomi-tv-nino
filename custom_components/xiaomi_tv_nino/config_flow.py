from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from androidtvremote2 import AndroidTVRemote, CannotConnect, InvalidAuth
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig

from .const import (
    CERT_FILE,
    CONF_HOST,
    CONF_IPTV_URL,
    CONF_NAME,
    CONF_POWER_CYCLE_WAKE,
    CONF_POWER_SENSOR,
    CONF_WAKE_ENTITY,
    DEFAULT_IPTV_URL,
    DEFAULT_NAME,
    DOMAIN,
    KEY_FILE,
)

_LOGGER = logging.getLogger(__name__)


def _build_options_schema(defaults: dict[str, Any]) -> vol.Schema:
    schema_dict: dict[Any, Any] = {}
    wake_val = defaults.get(CONF_WAKE_ENTITY)
    wake_selector = EntitySelector(
        EntitySelectorConfig(domain=["switch", "button", "script", "remote", "media_player"])
    )
    if wake_val:
        schema_dict[vol.Optional(CONF_WAKE_ENTITY, default=wake_val)] = wake_selector
    else:
        schema_dict[vol.Optional(CONF_WAKE_ENTITY)] = wake_selector

    schema_dict[
        vol.Optional(CONF_POWER_CYCLE_WAKE, default=defaults.get(CONF_POWER_CYCLE_WAKE, True))
    ] = bool

    power_val = defaults.get(CONF_POWER_SENSOR)
    power_selector = EntitySelector(EntitySelectorConfig(domain=["sensor"]))
    if power_val:
        schema_dict[vol.Optional(CONF_POWER_SENSOR, default=power_val)] = power_selector
    else:
        schema_dict[vol.Optional(CONF_POWER_SENSOR)] = power_selector

    schema_dict[
        vol.Optional(CONF_IPTV_URL, default=defaults.get(CONF_IPTV_URL, DEFAULT_IPTV_URL))
    ] = str
    return vol.Schema(schema_dict)


class XiaomiTVNinoConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._remote: AndroidTVRemote | None = None

    def _cert_paths(self) -> tuple[str, str]:
        storage = Path(self.hass.config.path(".storage"))
        storage.mkdir(parents=True, exist_ok=True)
        return str(storage / CERT_FILE), str(storage / KEY_FILE)

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()

            cert_file, key_file = self._cert_paths()
            remote = AndroidTVRemote(
                client_name="Home Assistant",
                certfile=cert_file,
                keyfile=key_file,
                host=host,
            )
            try:
                await remote.async_generate_cert_if_missing()
                await remote.async_start_pairing()
                self._remote = remote
                self._data = {**user_input, CONF_HOST: host}
                return await self.async_step_pair()
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error starting pairing with %s", host)
                errors["base"] = "unknown"

        base_schema: dict[Any, Any] = {
            vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
            vol.Required(CONF_HOST): str,
        }
        base_schema.update(_build_options_schema({}).schema)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(base_schema),
            errors=errors,
        )

    async def async_step_pair(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None and self._remote is not None:
            pin = user_input["pin"].strip()
            try:
                await self._remote.async_finish_pairing(pin)
                await self._remote.async_connect()
                dev_info = self._remote.device_info or {}
                self._remote.disconnect()
                title = self._data.get(CONF_NAME) or dev_info.get("model") or DEFAULT_NAME
                return self.async_create_entry(title=title, data=self._data)
            except InvalidAuth:
                errors["base"] = "invalid_pin"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error finishing pairing")
                errors["base"] = "unknown"

        return self.async_show_form(
            step_id="pair",
            data_schema=vol.Schema({vol.Required("pin"): str}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return XiaomiTVNinoOptionsFlow(config_entry)


class XiaomiTVNinoOptionsFlow(OptionsFlow):
    def __init__(self, config_entry: ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {**self._config_entry.data, **self._config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_build_options_schema(current),
        )
