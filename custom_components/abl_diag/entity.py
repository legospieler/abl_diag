"""Common entity base for the ABL eMH1 integration."""
from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import AblEmh1Coordinator


class AblEmh1Entity(CoordinatorEntity[dict[str, Any]]):
    """Base class with stable registry identity and device information."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: AblEmh1Coordinator, entity_key: str
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{entity_key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name=coordinator.entry.title,
            manufacturer="ABL",
            model="eMH1",
        )
