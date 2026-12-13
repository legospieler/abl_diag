"""Config flow for ABL eMH1."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback

from .const import CONF_BAUDRATE, CONF_SERIAL_PORT, DEFAULT_NAME, DOMAIN


class AblEmh1ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            port = user_input[CONF_SERIAL_PORT].strip()
            if not port:
                errors[CONF_SERIAL_PORT] = "required"
            else:
                await self.async_set_unique_id(port)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input[CONF_NAME],
                    data={**user_input, CONF_SERIAL_PORT: port},
                )
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_SERIAL_PORT, default="/dev/ttyUSB0"): str,
                vol.Required(CONF_BAUDRATE, default=19200): vol.In(
                    [9600, 19200, 38400, 57600, 115200]
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return AblEmh1OptionsFlow(config_entry)


class AblEmh1OptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        schema = vol.Schema({vol.Required("phase_switching", default=False): bool})
        return self.async_show_form(step_id="init", data_schema=schema)
