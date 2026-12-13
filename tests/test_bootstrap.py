"""Home Assistant integration bootstrap tests."""
import json
from pathlib import Path

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

ROOT = Path(__file__).parents[1]
DOMAIN = "abl_diag"


def test_manifest_is_valid_json_and_matches_domain():
    manifest = json.loads(
        (ROOT / "custom_components/abl_diag/manifest.json").read_text()
    )
    assert manifest["domain"] == DOMAIN
    assert manifest["config_flow"] is True
    assert manifest["iot_class"] == "local_polling"
    assert manifest["integration_type"] == "device"
    assert manifest["categories"] == ["energy.ev_charging"]
    assert manifest["version"] == "0.3.0-dev1"


def test_physical_wallbox_switch_is_disabled_by_default():
    source = (ROOT / "custom_components/abl_diag/switch.py").read_text()
    assert "_attr_entity_registry_enabled_default = False" in source


@pytest.mark.asyncio
async def test_config_entry_loads_all_platforms_without_serial_writes(hass):
    """The bootstrap loads in HA but never claims an unverified device is online."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="ABL eMH1",
        data={
            "serial_port": "/dev/ttyUSB0",
            "baudrate": 19200,
            "name": "ABL eMH1",
        },
        options={},
    )
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert (
        hass.states.get("sensor.abl_emh1_verbindungsstatus").state
        == "Nicht verbunden"
    )
    for entity_id in (
        "sensor.abl_emh1_wallbox_status",
        "sensor.abl_emh1_iec_status",
        "number.abl_emh1_ladestromvorgabe",
        "switch.abl_emh1_evcc_freigabe",
        "binary_sensor.abl_emh1_evcc_freigegeben",
    ):
        assert hass.states.get(entity_id).state == STATE_UNAVAILABLE

    registry = er.async_get(hass)
    physical_switch = next(
        entity
        for entity in registry.entities.values()
        if entity.unique_id == f"{entry.entry_id}_physical_enable"
    )
    assert physical_switch.disabled_by is not None

    coordinator = hass.data[DOMAIN][entry.entry_id]
    assert coordinator.connected is False
    await hass.config_entries.async_unload(entry.entry_id)
