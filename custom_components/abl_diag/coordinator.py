"""Coordinator lifecycle; protocol I/O is intentionally not implemented yet."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import STATE_UNKNOWN

_LOGGER = logging.getLogger(__name__)


class AblEmh1Coordinator:
    """Own the serial transport and normalized wallbox state.

    The class deliberately sends no bytes. The serial protocol, register map,
    framing and write acknowledgements must be verified before transport code
    is added. Entities subscribe to state changes through async_add_listener.
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        self.hass = hass
        self.entry = entry
        self.connected = False
        self.last_error = "Protokolltreiber noch nicht implementiert"
        self.wallbox_state = STATE_UNKNOWN
        self.charging_current: float | None = None
        self.evcc_enabled = False
        self.iec_status = STATE_UNKNOWN
        self._listeners: set[Any] = set()

    async def async_setup(self) -> None:
        """Prepare resources without transmitting unverified bus traffic."""

    async def async_shutdown(self) -> None:
        """Close transport resources when a verified transport is added."""
        self._listeners.clear()

    def async_add_listener(self, update_callback: Any) -> Any:
        """Register an entity update callback and return its unsubscribe."""
        self._listeners.add(update_callback)

        def remove_listener() -> None:
            self._listeners.discard(update_callback)

        return remove_listener

    def _notify_listeners(self) -> None:
        """Notify entities after normalized state changes."""
        for update_callback in tuple(self._listeners):
            update_callback()

    async def async_refresh(self) -> None:
        """Refresh wallbox state once protocol polling is implemented."""
        self.connected = False
        self.last_error = "ABL eMH1-Protokolltreiber ist noch nicht implementiert"
        self._notify_listeners()

    async def async_set_charging_current(self, amperes: float) -> None:
        """Set charging current only after the write protocol is verified."""
        raise HomeAssistantError(
            "ABL eMH1-Schreibprotokoll ist noch nicht freigegeben"
        )

    async def async_set_wallbox_enable(self, enabled: bool) -> None:
        """Change physical charging enable only after protocol validation."""
        raise HomeAssistantError(
            "ABL eMH1-Freigabesteuerung ist noch nicht implementiert"
        )
