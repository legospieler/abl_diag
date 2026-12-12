"""One-shot ABL eMH1 diagnostics with a complete, persistent event log."""
from __future__ import annotations

import asyncio
import csv
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import CMD_DISABLE, CMD_WAITING, CONTROL_REGISTER, DOMAIN, READ_BLOCKS
from .serial_protocol import AblSerial

_LOGGER = logging.getLogger(__name__)
_DISABLED_STATE = 0xE0
_ENABLED_STATES = {0xA1, 0xB1, 0xB2, 0xC2, 0xC3, 0xC4, 0xF7}
_STATE_REGISTER_BLOCK = 0x002E
_STATE_REGISTER_COUNT = 5
_VISIBLE_EVENT_LIMIT = 200


def _now() -> datetime:
    return datetime.now(timezone.utc)


class AblDiagCoordinator(DataUpdateCoordinator):
    """No polling; all diagnostics are triggered by the two user buttons."""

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
        self.event_file = Path(hass.config.path("abl_diag_events.jsonl"))
        self.event_log: list[dict[str, Any]] = []
        self._lock = asyncio.Lock()
        self._restore_event_log()

    def _restore_event_log(self) -> None:
        """Restore recent events and the last completed result after HA restart."""
        if not self.event_file.exists():
            return
        try:
            with self.event_file.open(encoding="utf-8") as file:
                for line in file:
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    self.event_log.append(event)
                    if event.get("event") == "Messung beendet" and isinstance(event.get("result"), dict):
                        self.last_result = event["result"]
            self.event_log = self.event_log[-_VISIBLE_EVENT_LIMIT:]
            for event in reversed(self.event_log):
                if self.last_success is None and event.get("event") == "RS485-Zugriff erfolgreich":
                    self.last_success = datetime.fromisoformat(event["timestamp"])
                if self.last_error is None and event.get("event") == "RS485-Zugriff fehlgeschlagen":
                    self.last_error = event.get("error")
                if self.comm_state == "unknown" and event.get("communication") in ("online", "offline"):
                    self.comm_state = event["communication"]
                if self.last_success is not None and self.last_error is not None and self.comm_state != "unknown":
                    break
        except OSError:
            _LOGGER.exception("ABL-Diagnoseprotokoll konnte nicht wiederhergestellt werden")

    def _publish(self) -> None:
        self.async_set_updated_data({
            "result": self.last_result,
            "communication": self.comm_state,
            "last_success": self.last_success,
            "last_error": self.last_error,
            "events": getattr(self, "event_log", [])[-_VISIBLE_EVENT_LIMIT:],
            "running": getattr(self, "running", False),
        })

    def _append_event_jsonl(self, event: dict[str, Any]) -> None:
        self.event_file.parent.mkdir(parents=True, exist_ok=True)
        with self.event_file.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False, default=str) + "\n")

    async def _record_event(self, event: str, **details: Any) -> None:
        """Keep a live event list and append every event to durable JSONL storage."""
        item = {"timestamp": _now().isoformat(), "event": event, **details}
        if not hasattr(self, "event_log"):
            self.event_log = []
        self.event_log.append(item)
        self.event_log = self.event_log[-_VISIBLE_EVENT_LIMIT:]
        try:
            if hasattr(self, "event_file"):
                await self.hass.async_add_executor_job(self._append_event_jsonl, item)
        except Exception:
            # Logging must never prevent the safety cleanup from disabling the EVSE.
            _LOGGER.exception("ABL-Ereignis konnte nicht dauerhaft gespeichert werden: %s", event)
        self._publish()

    async def _async_io(self, function: Callable, *args):
        """Log each actual serial transaction, including raw response or error."""
        operation = getattr(function, "__name__", repr(function))
        details: dict[str, Any] = {"operation": operation}
        if args:
            details["arguments"] = [f"0x{x:04X}" if isinstance(x, int) else str(x) for x in args]
        started = time.monotonic()
        try:
            result = await self.hass.async_add_executor_job(function, *args)
        except Exception as err:
            self.comm_state = "offline"
            self.last_error = f"{type(err).__name__}: {err}"
            await self._record_event(
                "RS485-Zugriff fehlgeschlagen", **details,
                duration_ms=round((time.monotonic() - started) * 1000, 1),
                error=self.last_error, communication=self.comm_state,
            )
            raise
        self.comm_state = "online"
        self.last_success = _now()
        if isinstance(result, (list, tuple)):
            details["raw_response"] = [f"0x{x:04X}" if isinstance(x, int) else str(x) for x in result]
        elif result is not None:
            details["response"] = str(result)
        await self._record_event(
            "RS485-Zugriff erfolgreich", **details,
            duration_ms=round((time.monotonic() - started) * 1000, 1),
            communication=self.comm_state,
        )
        return result

    async def _async_read_all(self) -> dict[str, str]:
        values: dict[str, str] = {}
        errors: dict[str, str] = {}
        for start, count in READ_BLOCKS:
            try:
                words = await self._async_io(self.client.read_registers, start, count)
                values.update({f"0x{start+i:04X}": f"0x{word:04X}"
                               for i, word in enumerate(words)})
                await self._record_event(
                    "Registerblock gelesen", start=f"0x{start:04X}", count=count,
                    registers={f"0x{start+i:04X}": f"0x{word:04X}"
                               for i, word in enumerate(words)},
                    outcome="success",
                )
            except Exception as err:
                errors[f"0x{start:04X}"] = f"{type(err).__name__}: {err}"
                await self._record_event(
                    "Registerblock fehlgeschlagen", start=f"0x{start:04X}",
                    count=count, outcome="error", error=errors[f"0x{start:04X}"],
                )
        if errors:
            self.comm_state = "offline"
            self.last_error = f"Register-Lesefehler: {json.dumps(errors, ensure_ascii=False)}"
            await self._record_event("Registerlesen unvollständig", errors=errors,
                                     communication=self.comm_state)
            raise RuntimeError(self.last_error)
        return values

    async def _async_set_state(self, enabled: bool) -> None:
        # A1A1 requests the enabled waiting state. E2E2 only enters setup mode.
        command = CMD_WAITING if enabled else CMD_DISABLE
        await self._record_event("Schaltbefehl wird gesendet",
                                 requested_state="Enabled" if enabled else "Disabled",
                                 register=f"0x{CONTROL_REGISTER:04X}", value=f"0x{command:04X}")
        await self._async_io(self.client.write_register, CONTROL_REGISTER, command)

    async def _async_verify_state(self, enabled: bool) -> int:
        """Verify state with bounded retries while the EVSE processes the command."""
        requested = "Enabled" if enabled else "Disabled"
        last_state: int | None = None
        last_timeout: TimeoutError | None = None
        for attempt in range(1, 6):
            try:
                words = await self._async_io(
                    self.client.read_registers, _STATE_REGISTER_BLOCK, _STATE_REGISTER_COUNT
                )
                if len(words) != _STATE_REGISTER_COUNT:
                    raise RuntimeError(
                        f"Zustandsrückmeldung unvollständig: {len(words)} statt "
                        f"{_STATE_REGISTER_COUNT} Register"
                    )
                state = words[0] & 0xFF
                last_state = state
                matches = state in _ENABLED_STATES if enabled else state == _DISABLED_STATE
                if matches:
                    await self._record_event(
                        "Zustand bestätigt", requested_state=requested,
                        reported_state=f"0x{state:02X}", attempt=attempt, outcome="success"
                    )
                    return state
                await self._record_event(
                    "Zustandswechsel noch nicht bestätigt", requested_state=requested,
                    reported_state=f"0x{state:02X}", attempt=attempt,
                    max_attempts=5, retry_in_seconds=0.5, outcome="retry"
                )
            except TimeoutError as err:
                last_timeout = err
                await self._record_event(
                    "Zustandsrückmeldung ohne Antwort", requested_state=requested,
                    attempt=attempt, max_attempts=5, error=str(err),
                    retry_in_seconds=0.5, outcome="retry"
                )
            if attempt < 5:
                await asyncio.sleep(0.5)

        if last_state is not None:
            raise RuntimeError(
                f"Wallbox wurde nicht als {requested} bestätigt "
                f"(letzter Status 0x{last_state:02X}, 5 Prüfungen)"
            )
        raise RuntimeError(
            f"Keine Zustandsrückmeldung für {requested} nach 5 Prüfungen: {last_timeout}"
        ) from last_timeout

    async def _async_switch_and_verify(self, enabled: bool) -> int:
        await self._async_set_state(enabled)
        return await self._async_verify_state(enabled)

    async def async_run_diagnostic(self, vehicle_connected: bool):
        async with self._lock:
            if self.running:
                raise RuntimeError("Eine Diagnose läuft bereits")
            self.running = True
            self._publish()
            enable_attempted = False
            disabled_confirmed = False
            primary_error: BaseException | None = None
            self.last_result = {
                "status": "running",
                "timestamp": _now().isoformat(),
                "vehicle_selection": "eingesteckt" if vehicle_connected else "nicht_eingesteckt",
                "enabled_registers": {},
                "disabled_registers": {},
                "differences": {},
            }
            await self._record_event("Messung gestartet",
                                     vehicle_selection=self.last_result["vehicle_selection"],
                                     port=self.entry.data["port"],
                                     address=self.entry.data["address"],
                                     baudrate=self.entry.data["baudrate"])
            try:
                enable_attempted = True
                await self._record_event("Schritt gestartet", step="Wallbox auf Enabled schalten")
                await self._async_switch_and_verify(True)
                await self._record_event("Schritt gestartet", step="Register im Enabled-Zustand lesen")
                first = await self._async_read_all()
                self.last_result["enabled_registers"] = first

                await self._record_event("Schritt gestartet", step="Wallbox auf Disabled schalten")
                await self._async_switch_and_verify(False)
                disabled_confirmed = True
                await self._record_event("Schritt gestartet", step="Register im Disabled-Zustand lesen")
                second = await self._async_read_all()
                self.last_result["disabled_registers"] = second

                differences = {
                    key: {"enabled": first.get(key), "disabled": second.get(key)}
                    for key in sorted(set(first) | set(second))
                    if first.get(key) != second.get(key)
                }
                self.last_result.update({
                    "differences": differences,
                    "status": "complete",
                    "completed_at": _now().isoformat(),
                })
                return self.last_result
            except BaseException as err:
                primary_error = err
                self.last_result.update({
                    "status": "error",
                    "error": f"{type(err).__name__}: {err}",
                    "failed_at": _now().isoformat(),
                })
                await self._record_event("Messung fehlgeschlagen",
                                         error=self.last_result["error"])
                raise
            finally:
                recovery_error: Exception | None = None
                try:
                    if enable_attempted and not disabled_confirmed:
                        await self._record_event("Sicherheitsmaßnahme gestartet",
                                                 action="Disabled erneut setzen und verifizieren")
                        try:
                            await self._async_switch_and_verify(False)
                            disabled_confirmed = True
                            await self._record_event("Sicherheitsmaßnahme erfolgreich",
                                                     confirmed_state="Disabled")
                        except Exception as cleanup_err:
                            self.comm_state = "offline"
                            cleanup_message = (
                                "SICHERHEITSFEHLER: Disabled konnte nach dem Diagnosefehler "
                                f"nicht bestätigt werden: {type(cleanup_err).__name__}: {cleanup_err}"
                            )
                            self.last_error = cleanup_message
                            self.last_result["disable_recovery_error"] = cleanup_message
                            await self._record_event("SICHERHEITSFEHLER",
                                                     error=cleanup_message,
                                                     communication=self.comm_state)
                            _LOGGER.error("%s", cleanup_message, exc_info=True)
                            recovery_error = cleanup_err
                            if primary_error is None:
                                self.last_result.update({
                                    "status": "error", "error": cleanup_message,
                                    "failed_at": _now().isoformat(),
                                })
                finally:
                    self.running = False
                    self.last_result["communication"] = self.comm_state
                    self.last_result["last_success"] = (
                        self.last_success.isoformat() if self.last_success else None
                    )
                    self.last_result["last_error"] = self.last_error
                    final_event = {
                        "timestamp": _now().isoformat(),
                        "event": "Messung beendet",
                        "status": self.last_result.get("status"),
                        "communication": self.comm_state,
                        "last_success": self.last_success.isoformat() if self.last_success else None,
                        "last_error": self.last_error,
                        "disabled_confirmed": disabled_confirmed,
                        "result": dict(self.last_result),
                    }
                    self.event_log.append(final_event)
                    self.event_log = self.event_log[-_VISIBLE_EVENT_LIMIT:]
                    try:
                        await self.hass.async_add_executor_job(self._append_event_jsonl, final_event)
                    except Exception:
                        _LOGGER.exception("Abschluss des ABL-Messprotokolls konnte nicht gespeichert werden")
                    try:
                        if hasattr(self, "history_file"):
                            await self.hass.async_add_executor_job(self._append_csv, self.last_result)
                    except Exception:
                        _LOGGER.exception("ABL-Messhistorie konnte nicht gespeichert werden")
                    self.last_result["events"] = list(self.event_log)
                    self._publish()
                if recovery_error is not None and primary_error is None:
                    raise RuntimeError(cleanup_message) from recovery_error

    def _append_csv(self, result):
        exists = self.history_file.exists()
        with self.history_file.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=[
                "timestamp", "vehicle_selection", "status", "error",
                "enabled_registers_json", "disabled_registers_json", "differences_json",
            ])
            if not exists:
                writer.writeheader()
            writer.writerow({
                "timestamp": result.get("timestamp"),
                "vehicle_selection": result.get("vehicle_selection"),
                "status": result.get("status"),
                "error": result.get("error") or result.get("disable_recovery_error"),
                "enabled_registers_json": json.dumps(result.get("enabled_registers", {}), ensure_ascii=False),
                "disabled_registers_json": json.dumps(result.get("disabled_registers", {}), ensure_ascii=False),
                "differences_json": json.dumps(result.get("differences", {}), ensure_ascii=False),
            })
