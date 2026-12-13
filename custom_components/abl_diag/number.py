"""Charging current entity, unavailable until writes are verified."""
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import AblEmh1Entity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Set up the charging-current entity."""
    async_add_entities(
        [AblChargingCurrentNumber(hass.data[DOMAIN][entry.entry_id])]
    )


class AblChargingCurrentNumber(AblEmh1Entity, NumberEntity):
    """Represent the wallbox current setpoint."""

    _attr_name = "Ladestromvorgabe"
    _attr_native_min_value = 0
    _attr_native_max_value = 32
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "A"
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "charging_current")

    @property
    def native_value(self) -> float | None:
        """Return the last confirmed charging-current setpoint."""
        return self.coordinator.charging_current

    @property
    def available(self) -> bool:
        """Keep the control unavailable until a verified driver exists."""
        return False

    async def async_set_native_value(self, value: float) -> None:
        """Reject writes until protocol semantics and limits are verified."""
        raise HomeAssistantError(
            "ABL eMH1-Stromvorgabe ist noch nicht implementiert"
        )
