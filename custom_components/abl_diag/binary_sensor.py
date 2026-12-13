"""EVCC feedback and actual IEC state entities."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from .const import DOMAIN
from .entity import AblEmh1Entity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AblEvccEnabledFeedback(coordinator), AblIecStatusSensor(coordinator)])

class AblEvccEnabledFeedback(AblEmh1Entity, BinarySensorEntity):
    _attr_name = "EVCC freigegeben"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    @property
    def is_on(self):
        return False
    @property
    def available(self):
        return False

class AblIecStatusSensor(AblEmh1Entity, SensorEntity):
    _attr_name = "IEC-Status"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    @property
    def native_value(self):
        return "unknown"
    @property
    def available(self):
        return False
