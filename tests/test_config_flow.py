"""Config flow tests for ABL eMH1."""

from homeassistant.config_entries import SOURCE_USER
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.abl_diag.const import DOMAIN


async def test_user_flow_creates_entry(hass):
    """A valid serial configuration creates one config entry."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] == "form"
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={"serial_port": "/dev/ttyUSB0", "baudrate": 19200},
    )
    assert result["type"] == "create_entry"
    assert result["title"] == "ABL eMH1"
    assert result["data"]["serial_port"] == "/dev/ttyUSB0"


async def test_user_flow_rejects_duplicate_serial_path(hass):
    """A serial path cannot be configured twice."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="ABL eMH1",
        unique_id="/dev/ttyUSB0",
        data={"serial_port": "/dev/ttyUSB0", "baudrate": 19200},
    )
    entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={"serial_port": "/dev/ttyUSB0", "baudrate": 19200},
    )
    assert result["type"] == "abort"
    assert result["reason"] == "already_configured"
