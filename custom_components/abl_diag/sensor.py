"""Diagnostic result sensor."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.entity import DeviceInfo
from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([AblDiagnosticSensor(hass.data[DOMAIN][entry.entry_id], entry)])


class AblDiagnosticSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_name = "Messprotokoll"
    _attr_icon = "mdi:clipboard-pulse"

    def __init__(self, coordinator, entry):
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_measurement_log"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name=entry.title,
                                            manufacturer="ABL", model="eMH1")

    @property
    def native_value(self):
        return self.coordinator.last_result.get("status", "Noch keine Messung")

    @property
    def extra_state_attributes(self):
        return self.coordinator.last_result

    async def async_added_to_hass(self):
        self.async_on_remove(self.coordinator.async_add_listener(self.async_write_ha_state))
