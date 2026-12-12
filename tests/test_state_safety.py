"""Safety tests for EVSE state verification and fail-safe disable recovery."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.abl_diag.coordinator import AblDiagCoordinator


def make_coordinator():
    coordinator = object.__new__(AblDiagCoordinator)
    coordinator.hass = SimpleNamespace(
        async_add_executor_job=AsyncMock(side_effect=lambda fn, *args: fn(*args))
    )
    coordinator.client = SimpleNamespace(read_registers=AsyncMock(), write_register=AsyncMock())
    coordinator.entry = SimpleNamespace(data={"port": "/dev/ttyUSB0", "address": 1, "baudrate": 38400})
    coordinator.event_log = []
    coordinator.running = False
    coordinator.last_result = {}
    coordinator.comm_state = "unknown"
    coordinator.last_success = None
    coordinator.last_error = None
    coordinator._lock = asyncio.Lock()
    coordinator.async_set_updated_data = lambda data: setattr(coordinator, "_published", data)
    coordinator._append_csv = lambda result: None
    return coordinator


@pytest.mark.asyncio
@pytest.mark.parametrize("state", [0xA1, 0xB1, 0xB2, 0xC2, 0xC3, 0xC4, 0xF7])
async def test_enabled_state_is_verified_from_documented_register_block(state):
    coordinator = make_coordinator()
    coordinator.client.read_registers.return_value = [0x2E00 | state, 0, 0, 0, 0]

    async def io(fn, *args):
        return await fn(*args)

    coordinator._async_io = io
    assert await coordinator._async_verify_state(True) == state
    coordinator.client.read_registers.assert_awaited_once_with(0x002E, 5)


@pytest.mark.asyncio
async def test_enable_command_uses_a1_waiting_not_e2_setup_mode():
    coordinator = make_coordinator()
    calls = []

    async def io(function, *args):
        calls.append(args)
        return None

    coordinator._async_io = io
    coordinator._record_event = AsyncMock()

    await coordinator._async_set_state(True)

    assert calls == [(0x0005, 0xA1A1)]


@pytest.mark.asyncio
async def test_disable_command_remains_e0():
    coordinator = make_coordinator()
    calls = []

    async def io(function, *args):
        calls.append(args)
        return None

    coordinator._async_io = io
    coordinator._record_event = AsyncMock()

    await coordinator._async_set_state(False)

    assert calls == [(0x0005, 0xE0E0)]


@pytest.mark.asyncio
async def test_disabled_state_requires_exact_e0_readback():
    coordinator = make_coordinator()
    coordinator.client.read_registers.return_value = [0x2EE0, 0, 0, 0, 0]

    async def io(fn, *args):
        return await fn(*args)

    coordinator._async_io = io
    assert await coordinator._async_verify_state(False) == 0xE0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("enabled", "state"),
    [(True, 0xE0), (True, 0x00), (True, 0xE2), (False, 0xA1), (False, 0xC2)],
)
async def test_wrong_state_readback_is_rejected(enabled, state, monkeypatch):
    monkeypatch.setattr("custom_components.abl_diag.coordinator.asyncio.sleep", AsyncMock())
    coordinator = make_coordinator()
    coordinator.client.read_registers.return_value = [0x2E00 | state, 0, 0, 0, 0]

    async def io(fn, *args):
        return await fn(*args)

    coordinator._async_io = io
    with pytest.raises(RuntimeError, match="nicht als"):
        await coordinator._async_verify_state(enabled)



@pytest.mark.asyncio
async def test_state_verification_retries_transient_old_state(monkeypatch):
    coordinator = make_coordinator()
    responses = iter([[0x2EE0, 0, 0, 0, 0], [0x2EA1, 0, 0, 0, 0]])
    calls = []

    async def io(fn, *args):
        calls.append(args)
        return next(responses)

    coordinator._async_io = io
    coordinator._record_event = AsyncMock()
    monkeypatch.setattr("custom_components.abl_diag.coordinator.asyncio.sleep", AsyncMock())

    assert await coordinator._async_verify_state(True) == 0xA1
    assert len(calls) == 2
    assert any(call.args[0] == "Zustandswechsel noch nicht bestätigt"
               for call in coordinator._record_event.await_args_list)
    assert coordinator._record_event.await_args.args[0] == "Zustand bestätigt"


@pytest.mark.asyncio
async def test_state_verification_retries_serial_timeout(monkeypatch):
    coordinator = make_coordinator()
    attempts = 0

    async def io(fn, *args):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise TimeoutError("Antwort zu spät")
        return [0x2EA1, 0, 0, 0, 0]

    coordinator._async_io = io
    coordinator._record_event = AsyncMock()
    monkeypatch.setattr("custom_components.abl_diag.coordinator.asyncio.sleep", AsyncMock())

    assert await coordinator._async_verify_state(True) == 0xA1
    assert attempts == 2
    assert coordinator._record_event.await_args.args[0] == "Zustand bestätigt"


@pytest.mark.asyncio
async def test_state_verification_fails_after_all_attempts(monkeypatch):
    coordinator = make_coordinator()

    async def io(fn, *args):
        return [0x2EE0, 0, 0, 0, 0]

    coordinator._async_io = io
    coordinator._record_event = AsyncMock()
    monkeypatch.setattr("custom_components.abl_diag.coordinator.asyncio.sleep", AsyncMock())

    with pytest.raises(RuntimeError, match="5 Prüfungen"):
        await coordinator._async_verify_state(True)
    assert sum(1 for call in coordinator._record_event.await_args_list
               if call.args[0] == "Zustandswechsel noch nicht bestätigt") == 5


@pytest.mark.asyncio
async def test_incomplete_state_readback_is_rejected():
    coordinator = make_coordinator()
    coordinator.client.read_registers.return_value = [0x2EA1]

    async def io(fn, *args):
        return await fn(*args)

    coordinator._async_io = io
    with pytest.raises(RuntimeError, match="unvollständig"):
        await coordinator._async_verify_state(True)


@pytest.mark.asyncio
async def test_failure_after_enable_attempt_triggers_disable_and_verification():
    coordinator = make_coordinator()
    calls = []

    async def switch(enabled):
        calls.append(("switch", enabled))
        return 0xA1 if enabled else 0xE0

    async def read_all():
        calls.append(("read", "enabled"))
        raise TimeoutError("register timeout")

    coordinator._async_switch_and_verify = switch
    coordinator._async_read_all = read_all

    with pytest.raises(TimeoutError, match="register timeout"):
        await coordinator.async_run_diagnostic(True)

    assert calls == [
        ("switch", True),
        ("read", "enabled"),
        ("switch", False),
    ]
    assert coordinator.last_result["status"] == "error"
    assert coordinator.running is False


@pytest.mark.asyncio
async def test_disable_recovery_failure_is_reported_without_masking_primary_error():
    coordinator = make_coordinator()
    calls = []

    async def switch(enabled):
        calls.append(enabled)
        if enabled:
            return 0xA1
        raise TimeoutError("disable command timeout")

    async def read_all():
        raise OSError("read failure")

    coordinator._async_switch_and_verify = switch
    coordinator._async_read_all = read_all

    with pytest.raises(OSError, match="read failure"):
        await coordinator.async_run_diagnostic(False)

    assert calls == [True, False]
    assert "SICHERHEITSFEHLER" in coordinator.last_error
    assert "disable_recovery_error" in coordinator.last_result
    assert coordinator.running is False


@pytest.mark.asyncio
async def test_successful_diagnostic_disables_before_disabled_snapshot():
    coordinator = make_coordinator()
    calls = []
    states = iter([0xA1, 0xE0])

    async def switch(enabled):
        calls.append(("switch", enabled))
        return next(states)

    async def read_all():
        calls.append(("read", len([x for x in calls if x[0] == "read"])))
        return {"0x002E": "0x2EA1"}

    coordinator._async_switch_and_verify = switch
    coordinator._async_read_all = read_all

    result = await coordinator.async_run_diagnostic(True)

    assert result["status"] == "complete"
    assert calls == [
        ("switch", True),
        ("read", 0),
        ("switch", False),
        ("read", 1),
    ]
    assert coordinator.running is False


@pytest.mark.asyncio
async def test_enable_write_timeout_still_attempts_disable():
    coordinator = make_coordinator()
    calls = []

    async def switch(enabled):
        calls.append(enabled)
        if enabled:
            raise TimeoutError("enable ack timeout")
        return 0xE0

    coordinator._async_switch_and_verify = switch

    with pytest.raises(TimeoutError, match="enable ack timeout"):
        await coordinator.async_run_diagnostic(True)

    assert calls == [True, False]
    assert coordinator.running is False


@pytest.mark.asyncio
async def test_failed_normal_disable_verification_is_retried_in_finally():
    coordinator = make_coordinator()
    calls = []

    async def switch(enabled):
        calls.append(enabled)
        # Enable verified; first disable attempt fails its read-back;
        # cleanup's second disable attempt succeeds.
        if enabled:
            return 0xA1
        if calls.count(False) == 1:
            raise RuntimeError("Disabled status not confirmed")
        return 0xE0

    async def read_all():
        return {"0x002E": "0x2EA1"}

    coordinator._async_switch_and_verify = switch
    coordinator._async_read_all = read_all

    with pytest.raises(RuntimeError, match="Disabled status not confirmed"):
        await coordinator.async_run_diagnostic(False)

    assert calls == [True, False, False]
    assert coordinator.last_result["status"] == "error"
    assert coordinator.running is False
