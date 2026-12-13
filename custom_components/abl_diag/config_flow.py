"""Config flow for ABL eMH1."""
from __future__ import annotations

import os

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback

from .const import (
    CONF_BAUDRATE,
    CONF_SERIAL_PORT,
    DEFAULT_BAUDRATE,
    DEFAULT_NAME,
    DOMAIN,
    SUPPORTED_BAUDRATES,
)


class AblEmh1ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the config flow for ABL eMH1."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, str | int] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial setup step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            port = os.path.normpath(str(user_input[CONF_SERIAL_PORT]).strip())
            if not port:
                errors[CONF_SERIAL_PORT] = "required"
            else:
                await self.async_set_unique_id(port)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=str(user_input[CONF_NAME]).strip() or DEFAULT_NAME,
                    data={**user_input, CONF_SERIAL_PORT: port},
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(
                    CONF_SERIAL_PORT, default="/dev/ttyUSB0"
                ): str,
                vol.Required(
                    CONF_BAUDRATE, default=DEFAULT_BAUDRATE
                ): vol.In(SUPPORTED_BAUDRATES),
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Return the options flow."""
        return AblEmh1OptionsFlow()


class AblEmh1OptionsFlow(config_entries.OptionsFlow):
    """Options flow reserved for validated device options."""

    async def async_step_init(
        self, user_input: dict[str, object] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Do not expose options that have no implemented behavior yet."""
        return self.async_abort(reason="no_options")
