"""One-shot diagnostic workflow and persistent CSV history."""
from __future__ import annotations

import asyncio
import csv
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import CMD_DISABLE, CMD_ENABLE, CONTROL_REGISTER, DOMAIN, READ_BLOCKS
from .serial_protocol import AblSerial

_LOGGER = logging.getLogger(__name__)


class AblDiagCoordinator(DataUpdateCoordinator):
    """No periodic polling: a run is started only by a button press."""

    def __init__(self, hass: HomeAssistant, entry):
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=None)
        self.entry = entry
        self.client = AblSerial(entry.data["port"], entry.data["address"], entry.data["baudrate"])
        self.running = False
        self.last_result = {}
        self.history_file = Path(hass.config.path("abl_diag_measurements.csv"))
        self._lock = asyncio.Lock()

    def _read_all(self):
        values = {}
        errors = {}
        for start, count in READ_BLOCKS:
            try:
                words = self.client.read_registers(start, count)
                values.update({f"0x{start+i:04X}": f"0x{word:04X}" for i, word in enumerate(words)})
            except Exception as err:  # Continue so every documented block gets attempted.
                errors[f"0x{start:04X}"] = str(err)
        if errors:
            raise RuntimeError(f"Register-Lesefehler: {json.dumps(errors, ensure_ascii=False)}")
        return values

    def _set_state(self, enabled: bool):
        self.client.write_register(CONTROL_REGISTER, CMD_ENABLE if enabled else CMD_DISABLE)

    async def async_run_diagnostic(self, vehicle_connected: bool):
        async with self._lock:
            if self.running:
                raise RuntimeError("Eine Diagnose läuft bereits")
            self.running = True
            try:
                enabled = await self.hass.async_add_executor_job(self._set_state, True)
                first = await self.hass.async_add_executor_job(self._read_all)
                disabled = await self.hass.async_add_executor_job(self._set_state, False)
                second = await self.hass.async_add_executor_job(self._read_all)
                result = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "vehicle_selection": "eingesteckt" if vehicle_connected else "nicht_eingesteckt",
                    "enabled_registers": first,
                    "disabled_registers": second,
                    "differences": {key: {"enabled": first.get(key), "disabled": second.get(key)}
                                   for key in sorted(set(first) | set(second)) if first.get(key) != second.get(key)},
                    "status": "complete",
                }
                await self.hass.async_add_executor_job(self._append_csv, result)
                self.last_result = result
                self.async_set_updated_data(result)
                return result
            except Exception as err:
                self.last_result = {"status": "error", "error": str(err),
                                    "timestamp": datetime.now(timezone.utc).isoformat()}
                self.async_set_updated_data(self.last_result)
                raise
            finally:
                self.running = False

    def _append_csv(self, result):
        exists = self.history_file.exists()
        with self.history_file.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=["timestamp", "vehicle_selection", "status",
                "enabled_registers_json", "disabled_registers_json", "differences_json"])
            if not exists:
                writer.writeheader()
            writer.writerow({
                "timestamp": result["timestamp"], "vehicle_selection": result["vehicle_selection"],
                "status": result["status"],
                "enabled_registers_json": json.dumps(result["enabled_registers"], ensure_ascii=False),
                "disabled_registers_json": json.dumps(result["disabled_registers"], ensure_ascii=False),
                "differences_json": json.dumps(result["differences"], ensure_ascii=False),
            })
