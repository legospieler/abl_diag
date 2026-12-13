"""Tests for the safe bootstrap integration."""
import json
from pathlib import Path
ROOT = Path(__file__).parents[1]

def test_manifest_domain_and_config_flow():
    manifest = json.loads((ROOT / "custom_components/abl_diag/manifest.json").read_text())
    assert manifest["domain"] == "abl_diag"
    assert manifest["config_flow"] is True
    assert manifest["version"] == "0.3.0-dev1"

def test_physical_wallbox_switch_is_disabled_by_default():
    source = (ROOT / "custom_components/abl_diag/switch.py").read_text()
    assert "_attr_entity_registry_enabled_default = False" in source

def test_bootstrap_does_not_send_unverified_commands():
    source = (ROOT / "custom_components/abl_diag/coordinator.py").read_text()
    assert "not implemented" in source
    assert "write_register" not in source
