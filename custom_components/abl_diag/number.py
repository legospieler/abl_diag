"""Charging current entity placeholder."""
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import AblEmh1Entity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([AblChargingCurrentNumber(hass.data[DOMAIN][entry.entry_id])])

class AblChargingCurrentNumber(AblEmh1Entity, NumberEntity):
    _attr_name = "Ladestromvorgabe"
    _attr_native_min_value = 0
    _attr_native_max_value = 32
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "A"
    _attr_mode = NumberMode.BOX
    @property
    def available(self):
        return False
    async def async_set_native_value(self, value: float) -> None:
        raise HomeAssistantError("ABL eMH1 Schreibprotokoll ist noch nicht freigegeben")
