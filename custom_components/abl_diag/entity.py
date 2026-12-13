"""Common entity base without coordinator API assumptions."""
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .coordinator import AblEmh1Coordinator


class AblEmh1Entity(Entity):
    _attr_has_entity_name = True
    def __init__(self, coordinator: AblEmh1Coordinator) -> None:
        self.coordinator = coordinator
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, coordinator.entry.entry_id)}, name=coordinator.entry.title, manufacturer="ABL", model="eMH1")
