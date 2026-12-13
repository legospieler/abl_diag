"""Separate physical and EVCC enable entities."""
from homeassistant.components.switch import SwitchEntity
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import AblEmh1Entity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AblWallboxEnableSwitch(coordinator), AblEvccEnableSwitch(coordinator)])

class AblWallboxEnableSwitch(AblEmh1Entity, SwitchEntity):
    _attr_name = "Wallbox-Ladefreigabe"
    _attr_icon = "mdi:ev-station"
    _attr_entity_registry_enabled_default = False
    @property
    def available(self):
        return False
    @property
    def is_on(self):
        return False
    async def async_turn_on(self, **kwargs):
        raise HomeAssistantError("ABL eMH1 Schreibprotokoll ist noch nicht freigegeben")
    async def async_turn_off(self, **kwargs):
        raise HomeAssistantError("ABL eMH1 Schreibprotokoll ist noch nicht freigegeben")

class AblEvccEnableSwitch(AblEmh1Entity, SwitchEntity):
    _attr_name = "EVCC-Freigabe"
    _attr_icon = "mdi:ev-plug-type2"
    @property
    def is_on(self):
        return False
    @property
    def available(self):
        return False
    async def async_turn_on(self, **kwargs):
        raise HomeAssistantError("EVCC-Steuerlogik folgt in einem separaten Entwicklungsschritt")
    async def async_turn_off(self, **kwargs):
        raise HomeAssistantError("EVCC-Steuerlogik folgt in einem separaten Entwicklungsschritt")
