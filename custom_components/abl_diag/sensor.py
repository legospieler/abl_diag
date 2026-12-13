"""Wallbox and communication sensors."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory

from .const import DOMAIN, STATE_UNKNOWN
from .entity import AblEmh1Entity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Set up ABL eMH1 sensors."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            AblConnectionSensor(coordinator),
            AblStateSensor(coordinator),
            AblIecStatusSensor(coordinator),
        ]
    )


class AblConnectionSensor(AblEmh1Entity, SensorEntity):
    """Expose whether a validated device connection is available."""

    _attr_name = "Verbindungsstatus"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "connection")

    @property
    def native_value(self) -> str:
        """Return a truthful connection state."""
        return "Verbunden" if self.coordinator.connected else "Nicht verbunden"


class AblStateSensor(AblEmh1Entity, SensorEntity):
    """Expose the actual wallbox state when decoded."""

    _attr_name = "Wallbox-Status"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "wallbox_state")

    @property
    def native_value(self) -> str:
        """Return the decoded wallbox state."""
        return self.coordinator.wallbox_state

    @property
    def available(self) -> bool:
        """Do not present placeholder data as a live device value."""
        return self.coordinator.connected


class AblIecStatusSensor(AblEmh1Entity, SensorEntity):
    """Expose actual IEC state, never synthesized from EVCC state."""

    _attr_name = "IEC-Status"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "iec_status")

    @property
    def native_value(self) -> str:
        """Return the protocol-decoded IEC status."""
        return self.coordinator.iec_status

    @property
    def available(self) -> bool:
        """Only report IEC state after a real protocol read."""
        return (
            self.coordinator.connected
            and self.coordinator.iec_status != STATE_UNKNOWN
        )
