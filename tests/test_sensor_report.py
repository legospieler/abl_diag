"""Tests for the single copyable diagnostic report sensor."""
from datetime import datetime, timezone
from types import SimpleNamespace

from custom_components.abl_diag.sensor import AblDiagnosticSensor


def test_diagnostic_report_contains_result_and_all_available_events():
    coordinator = SimpleNamespace(
        running=False,
        last_result={"status": "error", "error": "TimeoutError: keine Antwort"},
        event_log=[
            {
                "timestamp": "2026-12-12T21:30:43+00:00",
                "event": "Messung gestartet",
                "vehicle_selection": "eingesteckt",
            },
            {
                "timestamp": "2026-12-12T21:30:46+00:00",
                "event": "RS485-Zugriff fehlgeschlagen",
                "error": "TimeoutError: keine Antwort",
                "raw_response": [],
            },
        ],
        comm_state="offline",
        entry=SimpleNamespace(data={"port": "/dev/ttyUSB0"}),
        last_success=datetime(2026, 12, 12, 21, 30, tzinfo=timezone.utc),
        last_error="TimeoutError: keine Antwort",
        async_add_listener=lambda callback: lambda: None,
    )
    sensor = object.__new__(AblDiagnosticSensor)
    sensor.coordinator = coordinator

    attributes = sensor.extra_state_attributes
    report = attributes["diagnosebericht"]

    assert attributes["ereignisanzahl"] == 2
    assert attributes["ereignisse"] == coordinator.event_log
    assert "Status: error" in report
    assert "RS485: offline" in report
    assert "TimeoutError: keine Antwort" in report
    assert "Messung gestartet" in report
    assert "RS485-Zugriff fehlgeschlagen" in report
    assert "2026-12-12T21:30:46+00:00" in report
    assert "\n" in report
    assert "\\n" not in report
