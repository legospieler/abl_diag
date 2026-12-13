"""Wallbox and communication sensors."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from .const import DOMAIN
from .entity import AblEmh1Entity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AblConnectionSensor(coordinator), AblStateSensor(coordinator)])

class AblConnectionSensor(AblEmh1Entity, SensorEntity):
    _attr_name = "Verbindungsstatus"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    @property
    def native_value(self):
        return "Verbunden" if self.coordinator.connected else "Nicht verfügbar"

class AblStateSensor(AblEmh1Entity, SensorEntity):
    _attr_name = "Wallbox-Status"
    @property
    def native_value(self):
        return self.coordinator.wallbox_state
