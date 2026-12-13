"""Config flow for ABL eMH1."""
from __future__ import annotations

import os

from homeassistant import config_entries
from homeassistant.const import CONF_NAME

import voluptuous as vol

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
            raw_port = str(user_input[CONF_SERIAL_PORT]).strip()
            if not raw_port:
                errors[CONF_SERIAL_PORT] = "required"
            else:
                port = os.path.normpath(raw_port)
                await self.async_set_unique_id(port)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=str(user_input[CONF_NAME]).strip() or DEFAULT_NAME,
                    data={**user_input, CONF_SERIAL_PORT: port},
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_SERIAL_PORT, default="/dev/ttyUSB0"): str,
                vol.Required(
                    CONF_BAUDRATE, default=DEFAULT_BAUDRATE
                ): vol.In(SUPPORTED_BAUDRATES),
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors
        )
