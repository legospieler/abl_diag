"""Diagnostic and RS485 communication sensors."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        AblDiagnosticSensor(coordinator, entry),
        AblCommunicationSensor(coordinator, entry),
        AblLastSuccessSensor(coordinator, entry),
        AblLastErrorSensor(coordinator, entry),
    ])


class AblBaseSensor(SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, suffix, name):
        self.coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_{suffix}"
        self._attr_name = name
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


class AblDiagnosticSensor(AblBaseSensor):
    _attr_icon = "mdi:clipboard-pulse"

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry, "measurement_log", "Messprotokoll")

    @property
    def native_value(self):
        return self.coordinator.last_result.get("status", "Noch keine Messung")

    @property
    def extra_state_attributes(self):
        return self.coordinator.last_result


class AblCommunicationSensor(AblBaseSensor):
    """State of the most recent real RS485 transaction; no active probing."""

    _attr_icon = "mdi:lan-connect"

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry, "rs485_status", "RS485-Verbindung")

    @property
    def native_value(self):
        return self.coordinator.comm_state

    @property
    def extra_state_attributes(self):
        return {
            "port": self.coordinator.entry.data["port"],
            "letzter_erfolgreicher_zugriff": (
                self.coordinator.last_success.isoformat()
                if self.coordinator.last_success else None
            ),
            "letzter_fehler": self.coordinator.last_error,
            "hinweis": "Status des letzten tatsächlichen Zugriffs; keine laufende Überwachung.",
        }


class AblLastSuccessSensor(AblBaseSensor):
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:clock-check-outline"

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry, "rs485_last_success", "Letzter erfolgreicher RS485-Zugriff")

    @property
    def native_value(self):
        return self.coordinator.last_success


class AblLastErrorSensor(AblBaseSensor):
    _attr_icon = "mdi:alert-circle-outline"

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry, "rs485_last_error", "Letzter RS485-Fehler")

    @property
    def native_value(self):
        error = self.coordinator.last_error
        if not error:
            return "Kein Fehler aufgezeichnet"
        return error[:250]

    @property
    def extra_state_attributes(self):
        return {"vollständige_fehlermeldung": self.coordinator.last_error}
