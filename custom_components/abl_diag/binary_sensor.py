"""EVCC feedback entities."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.const import EntityCategory

from .const import DOMAIN
from .entity import AblEmh1Entity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Set up EVCC feedback entities."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AblEvccEnabledFeedback(coordinator)])


class AblEvccEnabledFeedback(AblEmh1Entity, BinarySensorEntity):
    """Expose the logical enabled feedback intended for EVCC."""

    _attr_name = "EVCC freigegeben"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "evcc_enabled_feedback")

    @property
    def is_on(self) -> bool:
        """Return the logical EVCC enable state."""
        return self.coordinator.evcc_enabled

    @property
    def available(self) -> bool:
        """Keep feedback unavailable until the EVCC state machine exists."""
        return False
