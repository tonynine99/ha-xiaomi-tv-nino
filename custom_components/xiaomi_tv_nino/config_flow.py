from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from androidtvremote2 import AndroidTVRemote, CannotConnect, InvalidAuth
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
    CERT_FILE,
    CONF_HOST,
    CONF_IPTV_URL,
    CONF_MAC,
    CONF_NAME,
    CONF_POWER_CYCLE_WAKE,
    CONF_POWER_SENSOR,
    CONF_WAKE_ENTITY,
    DEFAULT_IPTV_URL,
    DEFAULT_NAME,
    DOMAIN,
    KEY_FILE,
)


def _normalize_mac(raw_mac: str | None) -> str:
    if not raw_mac:
        return ""
    cleaned = re.sub(r"[^0-9a-fA-F]", "", raw_mac.strip())
    if len(cleaned) != 12:
        raise ValueError("invalid_mac")
    return ":".join(cleaned[i : i + 2].upper() for i in range(0, 12, 2))


class XiaomiTVNinoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._host: str = ""
        self._name: str = DEFAULT_NAME
        self._remote: AndroidTVRemote | None = None

    def _create_remote(self, host: str) -> AndroidTVRemote:
        storage = Path(self.hass.config.path(".storage"))
        storage.mkdir(parents=True, exist_ok=True)
        return AndroidTVRemote(
            client_name="Home Assistant",
            certfile=str(storage / CERT_FILE),
            keyfile=str(storage / KEY_FILE),
            host=host,
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            self._host = user_input[CONF_HOST].strip()
            self._name = user_input.get(CONF_NAME, DEFAULT_NAME).strip() or DEFAULT_NAME

            await self.async_set_unique_id(self._host)
            self._abort_if_unique_id_configured()

            self._remote = self._create_remote(self._host)
            try:
                await self._remote.async_generate_cert_if_missing()
                await self._remote.async_connect()
                self._remote.disconnect()
                return self.async_create_entry(
                    title=self._name,
                    data={CONF_HOST: self._host, CONF_NAME: self._name},
                )
            except InvalidAuth:
                try:
                    await self._remote.async_start_pairing()
                    return await self.async_step_pair()
                except Exception:
                    errors["base"] = "cannot_connect"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_pair(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None and self._remote is not None:
            pin = user_input["pin"].strip()
            try:
                await self._remote.async_finish_pairing(pin)
                await self._remote.async_connect()
                self._remote.disconnect()
                return self.async_create_entry(
                    title=self._name,
                    data={CONF_HOST: self._host, CONF_NAME: self._name},
                )
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception:
                errors["base"] = "cannot_connect"

        schema = vol.Schema({vol.Required("pin"): str})
        return self.async_show_form(
            step_id="pair",
            data_schema=schema,
            errors=errors,
            description_placeholders={"host": self._host},
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> XiaomiTVNinoOptionsFlow:
        return XiaomiTVNinoOptionsFlow(config_entry)


class XiaomiTVNinoOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        opts = {**self._config_entry.data, **self._config_entry.options}

        if user_input is not None:
            try:
                cleaned_data = dict(user_input)
                cleaned_data[CONF_MAC] = _normalize_mac(user_input.get(CONF_MAC))
                return self.async_create_entry(title="", data=cleaned_data)
            except ValueError:
                errors[CONF_MAC] = "invalid_mac"

        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_MAC,
                    description={"suggested_value": opts.get(CONF_MAC, "")},
                ): str,
                vol.Optional(
                    CONF_WAKE_ENTITY,
                    description={"suggested_value": opts.get(CONF_WAKE_ENTITY)},
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="switch")
                ),
                vol.Optional(
                    CONF_POWER_CYCLE_WAKE,
                    default=opts.get(CONF_POWER_CYCLE_WAKE, True),
                ): bool,
                vol.Optional(
                    CONF_POWER_SENSOR,
                    description={"suggested_value": opts.get(CONF_POWER_SENSOR)},
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="sensor")
                ),
                vol.Optional(
                    CONF_IPTV_URL,
                    default=opts.get(CONF_IPTV_URL, DEFAULT_IPTV_URL),
                ): str,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
