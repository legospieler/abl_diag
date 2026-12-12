"""Single consolidated diagnostic and communication log sensor."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AblDiagnosticSensor(coordinator, entry)])


class AblDiagnosticSensor(SensorEntity):
    """All diagnostic, raw register and RS485 details in one entity."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:clipboard-pulse"

    def __init__(self, coordinator, entry):
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_measurement_log"
        self._attr_name = "Messprotokoll"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="ABL",
            model="eMH1",
        )

    async def async_added_to_hass(self):
        self.async_on_remove(
            self.coordinator.async_add_listener(self.async_write_ha_state)
        )

    @property
    def native_value(self):
        if self.coordinator.running:
            return "running"
        return self.coordinator.last_result.get("status", "Noch keine Messung")

    @property
    def extra_state_attributes(self):
        result = dict(self.coordinator.last_result)
        result.update({
            "rs485_verbindung": self.coordinator.comm_state,
            "rs485_port": self.coordinator.entry.data["port"],
            "letzter_erfolgreicher_rs485_zugriff": (
                self.coordinator.last_success.isoformat()
                if self.coordinator.last_success else None
            ),
            "letzter_rs485_fehler": self.coordinator.last_error,
            "messung_laeuft": self.coordinator.running,
            "ereignisse": list(self.coordinator.event_log[-200:]),
            "ereignisprotokoll_datei": "abl_diag_events.jsonl",
            "messhistorie_datei": "abl_diag_measurements.csv",
        })
        return result
