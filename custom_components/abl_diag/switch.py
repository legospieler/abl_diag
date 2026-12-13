"""Separate physical and EVCC enable entities."""
from homeassistant.components.switch import SwitchEntity
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import AblEmh1Entity


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    """Set up wallbox control entities."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            AblWallboxEnableSwitch(coordinator),
            AblEvccEnableSwitch(coordinator),
        ]
    )


class AblWallboxEnableSwitch(AblEmh1Entity, SwitchEntity):
    """Physical wallbox charging enable, distinct from EVCC soft disable."""

    _attr_name = "Wallbox-Ladefreigabe"
    _attr_icon = "mdi:ev-station"
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "physical_enable")

    @property
    def is_on(self) -> bool:
        """Return the last confirmed physical enable state."""
        return False

    @property
    def available(self) -> bool:
        """Do not expose unimplemented physical control."""
        return False

    async def async_turn_on(self, **kwargs) -> None:
        """Reject physical enable until the protocol is verified."""
        raise HomeAssistantError(
            "ABL eMH1-Ladefreigabe ist noch nicht implementiert"
        )

    async def async_turn_off(self, **kwargs) -> None:
        """Reject physical disable until the protocol is verified."""
        raise HomeAssistantError(
            "ABL eMH1-Ladefreigabe ist noch nicht implementiert"
        )


class AblEvccEnableSwitch(AblEmh1Entity, SwitchEntity):
    """Logical EVCC enable; not the physical wallbox enable."""

    _attr_name = "EVCC-Freigabe"
    _attr_icon = "mdi:ev-plug-type2"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "evcc_enable")

    @property
    def is_on(self) -> bool:
        """Return the last EVCC enable request."""
        return self.coordinator.evcc_enabled

    @property
    def available(self) -> bool:
        """Keep unavailable until EVCC command handling is implemented."""
        return False

    async def async_turn_on(self, **kwargs) -> None:
        """Reject EVCC commands until the command state machine exists."""
        raise HomeAssistantError("EVCC-Steuerlogik ist noch nicht implementiert")

    async def async_turn_off(self, **kwargs) -> None:
        """Reject EVCC commands until the command state machine exists."""
        raise HomeAssistantError("EVCC-Steuerlogik ist noch nicht implementiert")
