"""Diagnostic buttons."""
from homeassistant.components.button import ButtonEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        AblDiagnosticButton(coordinator, entry, True),
        AblDiagnosticButton(coordinator, entry, False),
    ])


class AblDiagnosticButton(ButtonEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, connected):
        self.coordinator = coordinator
        self.connected = connected
        self._attr_unique_id = f"{entry.entry_id}_{'plugged' if connected else 'unplugged'}"
        self._attr_name = "Fahrzeug eingesteckt" if connected else "Fahrzeug nicht eingesteckt"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name=entry.title,
                                            manufacturer="ABL", model="eMH1")

    async def async_press(self):
        try:
            await self.coordinator.async_run_diagnostic(self.connected)
        except Exception as err:
            raise HomeAssistantError(f"ABL-Diagnose fehlgeschlagen: {err}") from err
