"""Coordinator lifecycle; protocol writes intentionally absent in bootstrap."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


class AblEmh1Coordinator:
    """Own transport, protocol session and decoded wallbox state.

    Register addresses and wire framing are not guessed. No serial command is sent
    until the ABL eMH1 protocol has been validated against authoritative material
    and captured traffic.
    """
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.connected = False
        self.last_error = "Protocol driver not implemented yet"
        self.wallbox_state = "unknown"
        self.charging_current = None
    async def async_setup(self) -> None:
        """Prepare resources without transmitting unverified bus traffic."""
    async def async_shutdown(self) -> None:
        """Close transport resources when implemented."""
    async def async_refresh(self) -> None:
        self.connected = False
        self.last_error = "ABL eMH1 protocol driver is not implemented"
    async def async_set_charging_current(self, amperes: float) -> None:
        raise NotImplementedError("ABL eMH1 write protocol is not implemented")
    async def async_set_wallbox_enable(self, enabled: bool) -> None:
        raise NotImplementedError("ABL eMH1 enable protocol is not implemented")
