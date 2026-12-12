"""Tests for the RS485 communication state and failure handling."""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.abl_diag.coordinator import AblDiagCoordinator


def make_coordinator():
    coordinator = object.__new__(AblDiagCoordinator)
    coordinator.hass = SimpleNamespace(
        async_add_executor_job=AsyncMock(side_effect=lambda func, *args: func(*args))
    )
    coordinator.comm_state = "unknown"
    coordinator.last_success = None
    coordinator.last_error = None
    coordinator.last_result = {}
    coordinator.entry = SimpleNamespace(data={"port": "/dev/ttyUSB0"})
    coordinator.async_set_updated_data = lambda data: setattr(coordinator, "_published", data)
    return coordinator


@pytest.mark.asyncio
async def test_successful_transaction_sets_online_and_timestamp():
    coordinator = make_coordinator()
    result = await coordinator._async_io(lambda: 42)

    assert result == 42
    assert coordinator.comm_state == "online"
    assert isinstance(coordinator.last_success, datetime)
    assert coordinator.last_success.tzinfo == timezone.utc
    assert coordinator.last_error is None
    assert coordinator._published["communication"] == "online"


@pytest.mark.asyncio
async def test_failed_transaction_sets_offline_and_keeps_last_success():
    coordinator = make_coordinator()
    previous_success = datetime(2026, 1, 1, tzinfo=timezone.utc)
    coordinator.last_success = previous_success

    def fail():
        raise TimeoutError("keine Antwort")

    with pytest.raises(TimeoutError, match="keine Antwort"):
        await coordinator._async_io(fail)

    assert coordinator.comm_state == "offline"
    assert coordinator.last_success is previous_success
    assert "TimeoutError" in coordinator.last_error
    assert "keine Antwort" in coordinator.last_error
    assert coordinator._published["communication"] == "offline"


@pytest.mark.asyncio
async def test_success_after_failure_recovers_online_but_retains_last_error():
    coordinator = make_coordinator()

    def fail():
        raise OSError("Port nicht verfügbar")

    with pytest.raises(OSError):
        await coordinator._async_io(fail)
    original_error = coordinator.last_error

    assert await coordinator._async_io(lambda: "ok") == "ok"
    assert coordinator.comm_state == "online"
    assert coordinator.last_success is not None
    # "Last error" means the last error observed, not merely the current state.
    assert coordinator.last_error == original_error


@pytest.mark.asyncio
async def test_read_all_attempts_remaining_blocks_after_one_block_fails(monkeypatch):
    coordinator = make_coordinator()
    attempted = []

    def read(start, count):
        attempted.append(start)
        if start == 0x0003:
            raise TimeoutError("block timeout")
        return [start + offset for offset in range(count)]

    coordinator.client = SimpleNamespace(read_registers=read)
    monkeypatch.setattr(
        "custom_components.abl_diag.coordinator.READ_BLOCKS",
        ((0x0001, 2), (0x0003, 1), (0x0006, 2)),
    )

    with pytest.raises(RuntimeError, match="Register-Lesefehler"):
        await coordinator._async_read_all()

    assert attempted == [0x0001, 0x0003, 0x0006]
    assert coordinator.comm_state == "offline"
    assert "0x0003" in coordinator.last_error


@pytest.mark.asyncio
async def test_no_background_polling_is_configured():
    # The coordinator is constructed with update_interval=None; communication
    # status changes only when _async_io is called from an explicit operation.
    from unittest.mock import patch

    with patch("custom_components.abl_diag.coordinator.DataUpdateCoordinator.__init__") as init:
        # Assert the implementation explicitly disables periodic coordinator updates.
        import inspect
        source = inspect.getsource(AblDiagCoordinator.__init__)
        assert "update_interval=None" in source
