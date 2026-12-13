"""Coordinator lifecycle; protocol I/O is intentionally not implemented yet."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN, STATE_UNKNOWN

_LOGGER = logging.getLogger(__name__)


class AblEmh1Coordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Own serial transport lifecycle and normalized wallbox state.

    The class deliberately sends no bytes. The serial protocol, register map,
    framing and write acknowledgements must be verified before transport code
    is added. DataUpdateCoordinator provides HA-native entity subscriptions.
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=None,
        )
        self.entry = entry
        self.data = {
            "connected": False,
            "last_error": "Protokolltreiber noch nicht implementiert",
            "wallbox_state": STATE_UNKNOWN,
            "charging_current": None,
            "evcc_enabled": False,
            "iec_status": STATE_UNKNOWN,
        }

    @property
    def connected(self) -> bool:
        """Return whether a verified protocol connection is active."""
        return bool(self.data["connected"])

    @property
    def last_error(self) -> str:
        """Return the most recent transport or protocol error."""
        return str(self.data["last_error"])

    @property
    def wallbox_state(self) -> str:
        """Return the decoded wallbox state."""
        return str(self.data["wallbox_state"])

    @property
    def charging_current(self) -> float | None:
        """Return the last confirmed charging-current setpoint."""
        value = self.data["charging_current"]
        return float(value) if value is not None else None

    @property
    def evcc_enabled(self) -> bool:
        """Return the retained EVCC enable request."""
        return bool(self.data["evcc_enabled"])

    @property
    def iec_status(self) -> str:
        """Return the actual decoded IEC status."""
        return str(self.data["iec_status"])

    async def async_setup(self) -> None:
        """Prepare resources without transmitting unverified bus traffic."""
        self.async_set_updated_data(dict(self.data))

    async def async_refresh(self) -> None:
        """Publish disconnected state until protocol polling is implemented."""
        self.async_set_updated_data(
            {
                **self.data,
                "connected": False,
                "last_error": (
                    "ABL eMH1-Protokolltreiber ist noch nicht implementiert"
                ),
            }
        )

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
