"""One-shot diagnostic workflow and persistent CSV history."""
from __future__ import annotations

import asyncio
import csv
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import CMD_DISABLE, CMD_ENABLE, CONTROL_REGISTER, DOMAIN, READ_BLOCKS
from .serial_protocol import AblSerial

_LOGGER = logging.getLogger(__name__)

# State byte documented in the low byte of register 0x002E.
_DISABLED_STATE = 0xE0
_ENABLED_STATES = {0xA1, 0xB1, 0xB2, 0xC2, 0xC3, 0xC4, 0xF7}
_STATE_REGISTER_BLOCK = 0x002E
_STATE_REGISTER_COUNT = 5


def _now() -> datetime:
    return datetime.now(timezone.utc)


class AblDiagCoordinator(DataUpdateCoordinator):
    """No periodic polling: communication state changes only after real I/O."""

    def __init__(self, hass: HomeAssistant, entry):
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=None)
        self.entry = entry
        self.client = AblSerial(entry.data["port"], entry.data["address"], entry.data["baudrate"])
        self.running = False
        self.last_result: dict[str, Any] = {}
        self.comm_state = "unknown"
        self.last_success: datetime | None = None
        self.last_error: str | None = None
        self.history_file = Path(hass.config.path("abl_diag_measurements.csv"))
        self._lock = asyncio.Lock()

    def _publish(self) -> None:
        self.async_set_updated_data({
            "result": self.last_result,
            "communication": self.comm_state,
            "last_success": self.last_success,
            "last_error": self.last_error,
        })

    async def _async_io(self, function: Callable, *args):
        """Execute one serial transaction and update communication diagnostics."""
        try:
            result = await self.hass.async_add_executor_job(function, *args)
        except Exception as err:
            self.comm_state = "offline"
            self.last_error = f"{type(err).__name__}: {err}"
            self._publish()
            raise
        self.comm_state = "online"
        self.last_success = _now()
        self._publish()
        return result

    async def _async_read_all(self) -> dict[str, str]:
        values: dict[str, str] = {}
        errors: dict[str, str] = {}
        # Attempt every documented block, even if an earlier block fails.
        for start, count in READ_BLOCKS:
            try:
                words = await self._async_io(self.client.read_registers, start, count)
                values.update({f"0x{start+i:04X}": f"0x{word:04X}"
                               for i, word in enumerate(words)})
            except Exception as err:
                errors[f"0x{start:04X}"] = str(err)
        if errors:
            self.comm_state = "offline"
            self.last_error = f"Register-Lesefehler: {json.dumps(errors, ensure_ascii=False)}"
            self._publish()
            raise RuntimeError(self.last_error)
        return values

    async def _async_set_state(self, enabled: bool) -> None:
        command = CMD_ENABLE if enabled else CMD_DISABLE
        await self._async_io(self.client.write_register, CONTROL_REGISTER, command)

    async def _async_verify_state(self, enabled: bool) -> int:
        """Read the documented state byte and verify the requested outlet state."""
        words = await self._async_io(
            self.client.read_registers, _STATE_REGISTER_BLOCK, _STATE_REGISTER_COUNT
        )
        if len(words) != _STATE_REGISTER_COUNT:
            raise RuntimeError(
                f"Zustandsrückmeldung unvollständig: {len(words)} statt "
                f"{_STATE_REGISTER_COUNT} Register"
            )
        # In the combined 0x002E value, the first word contains ID 0x2E
        # in its high byte and the state code in its low byte.
        state = words[0] & 0xFF
        if enabled and state not in _ENABLED_STATES:
            raise RuntimeError(
                f"Wallbox wurde nicht als Enabled bestätigt (Status 0x{state:02X})"
            )
        if not enabled and state != _DISABLED_STATE:
            raise RuntimeError(
                f"Wallbox wurde nicht als Disabled bestätigt (Status 0x{state:02X})"
            )
        return state

    async def _async_switch_and_verify(self, enabled: bool) -> int:
        await self._async_set_state(enabled)
        return await self._async_verify_state(enabled)

    async def async_run_diagnostic(self, vehicle_connected: bool):
        async with self._lock:
            if self.running:
                raise RuntimeError("Eine Diagnose läuft bereits")
            self.running = True
            enable_attempted = False
            disabled_confirmed = False
            primary_error: BaseException | None = None
            try:
                # Mark before writing: a timeout can occur after the command
                # reached the EVSE, so even an ambiguous enable failure needs cleanup.
                enable_attempted = True
                await self._async_switch_and_verify(True)
                first = await self._async_read_all()

                await self._async_switch_and_verify(False)
                disabled_confirmed = True
                second = await self._async_read_all()

                result = {
                    "timestamp": _now().isoformat(),
                    "vehicle_selection": "eingesteckt" if vehicle_connected else "nicht_eingesteckt",
                    "enabled_registers": first,
                    "disabled_registers": second,
                    "differences": {
                        key: {"enabled": first.get(key), "disabled": second.get(key)}
                        for key in sorted(set(first) | set(second))
                        if first.get(key) != second.get(key)
                    },
                    "status": "complete",
                }
                await self.hass.async_add_executor_job(self._append_csv, result)
                self.last_result = result
                self._publish()
                return result
            except BaseException as err:
                primary_error = err
                self.last_result = {
                    "status": "error",
                    "error": str(err),
                    "timestamp": _now().isoformat(),
                }
                self._publish()
                raise
            finally:
                # Retry/ensure Disabled on every path after an enable attempt,
                # unless a Disabled read-back has already been positively seen.
                recovery_error: Exception | None = None
                try:
                    if enable_attempted and not disabled_confirmed:
                        try:
                            await self._async_switch_and_verify(False)
                        except Exception as cleanup_err:
                            self.comm_state = "offline"
                            cleanup_message = (
                                "SICHERHEITSFEHLER: Disabled konnte nach dem Diagnosefehler "
                                f"nicht bestätigt werden: {type(cleanup_err).__name__}: {cleanup_err}"
                            )
                            self.last_error = cleanup_message
                            if self.last_result:
                                self.last_result["disable_recovery_error"] = cleanup_message
                            self._publish()
                            _LOGGER.error("%s", cleanup_message, exc_info=True)
                            recovery_error = cleanup_err
                            # Preserve the original failure/cancellation. If the
                            # workflow otherwise succeeded, fail it due to unsafe state.
                            if primary_error is None:
                                self.last_result = {
                                    "status": "error",
                                    "error": cleanup_message,
                                    "timestamp": _now().isoformat(),
                                }
                                self._publish()
                finally:
                    self.running = False
                if recovery_error is not None and primary_error is None:
                    raise RuntimeError(cleanup_message) from recovery_error

    def _append_csv(self, result):
        exists = self.history_file.exists()
        with self.history_file.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=[
                "timestamp", "vehicle_selection", "status",
                "enabled_registers_json", "disabled_registers_json", "differences_json",
            ])
            if not exists:
                writer.writeheader()
            writer.writerow({
                "timestamp": result["timestamp"],
                "vehicle_selection": result["vehicle_selection"],
                "status": result["status"],
                "enabled_registers_json": json.dumps(result.get("enabled_registers", {}), ensure_ascii=False),
                "disabled_registers_json": json.dumps(result.get("disabled_registers", {}), ensure_ascii=False),
                "differences_json": json.dumps(result.get("differences", {}), ensure_ascii=False),
            })
