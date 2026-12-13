"""Home Assistant integration bootstrap tests."""
import json
from pathlib import Path

import pytest

from homeassistant.config_entries import ConfigEntryState
from pytest_homeassistant_custom_component.common import MockConfigEntry

ROOT = Path(__file__).parents[1]
DOMAIN = "abl_diag"


def test_manifest_is_valid_json_and_matches_domain():
    manifest = json.loads(
        (ROOT / "custom_components/abl_diag/manifest.json").read_text()
    )
    assert manifest["domain"] == DOMAIN
    assert manifest["config_flow"] is True
    assert manifest["iot_class"] == "local_poll"
    assert manifest["version"] == "0.3.0-dev1"


def test_physical_wallbox_switch_is_disabled_by_default():
    source = (ROOT / "custom_components/abl_diag/switch.py").read_text()
    assert "_attr_entity_registry_enabled_default = False" in source


@pytest.mark.asyncio
async def test_config_entry_loads_all_platforms_without_serial_writes(hass):
    """The bootstrap must load cleanly without pretending the device is online."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="ABL eMH1",
        data={"serial_port": "/dev/ttyUSB0", "baudrate": 19200, "name": "ABL eMH1"},
        options={},
    )
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.abl_emh1_verbindungsstatus") is not None
    assert hass.states.get("sensor.abl_emh1_wallbox_status") is None
    assert hass.states.get("sensor.abl_emh1_iec_status") is None
    assert hass.states.get("switch.abl_emh1_wallbox_ladefreigabe") is None
    assert hass.states.get("switch.abl_emh1_evcc_freigabe") is None
    assert hass.states.get("binary_sensor.abl_emh1_evcc_freigegeben") is None

    assert not hass.data[DOMAIN][entry.entry_id].connected
    await hass.config_entries.async_unload(entry.entry_id)
