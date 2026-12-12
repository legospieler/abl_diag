"""Config flow for ABL eMH1."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback

from .const import CONF_ADDRESS, CONF_BAUDRATE, CONF_PORT, DEFAULT_ADDRESS, DEFAULT_BAUDRATE, DEFAULT_PORT, DOMAIN


class AblDiagConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            await self.async_set_unique_id(f"{user_input[CONF_PORT]}:{user_input[CONF_ADDRESS]}")
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=user_input[CONF_NAME], data=user_input)
        schema = vol.Schema({
            vol.Required(CONF_NAME, default="ABL eMH1"): str,
            vol.Required(CONF_PORT, default=DEFAULT_PORT): str,
            vol.Required(CONF_ADDRESS, default=DEFAULT_ADDRESS): vol.All(vol.Coerce(int), vol.Range(min=1, max=16)),
            vol.Required(CONF_BAUDRATE, default=DEFAULT_BAUDRATE): vol.In([9600, 19200, 38400, 57600]),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
