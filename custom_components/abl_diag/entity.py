"""Common entity base."""
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN
from .coordinator import AblEmh1Coordinator

class AblEmh1Entity(CoordinatorEntity[AblEmh1Coordinator]):
    _attr_has_entity_name = True
    def __init__(self, coordinator: AblEmh1Coordinator) -> None:
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, coordinator.entry.entry_id)}, name=coordinator.entry.title, manufacturer="ABL", model="eMH1")
