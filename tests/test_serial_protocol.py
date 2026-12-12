"""Unit tests for Modbus-ASCII response validation."""
from __future__ import annotations

import pytest

from custom_components.abl_diag.serial_protocol import AblProtocolError, _decode


def response(payload: bytes) -> bytes:
    lrc = (-sum(payload)) & 0xFF
    return b">" + (payload + bytes([lrc])).hex().upper().encode() + b"\r\n"


def test_valid_read_response_is_decoded():
    # slave 1, function 3, byte count 2, register 0x1234
    assert _decode(response(bytes.fromhex("0103021234")), 1, 3) == bytes.fromhex("021234")


def test_timeout_empty_response_is_not_a_valid_frame():
    with pytest.raises(AblProtocolError, match="beginnt nicht"):
        _decode(b"", 1, 3)


def test_wrong_start_character_is_rejected():
    with pytest.raises(AblProtocolError, match="beginnt nicht"):
        _decode(b":0103021234B4", 1, 3)


def test_bad_lrc_is_rejected():
    frame = response(bytes.fromhex("0103021234"))
    damaged = frame[:-4] + b"00\r\n"
    with pytest.raises(AblProtocolError, match="LRC"):
        _decode(damaged, 1, 3)


def test_wrong_slave_address_is_rejected():
    with pytest.raises(AblProtocolError, match="Geräteadresse"):
        _decode(response(bytes.fromhex("0203021234")), 1, 3)


def test_modbus_exception_response_is_reported():
    with pytest.raises(AblProtocolError, match="Ausnahme 0x02"):
        _decode(response(bytes.fromhex("018302")), 1, 3)


def test_unexpected_function_is_rejected():
    with pytest.raises(AblProtocolError, match="Funktionscode"):
        _decode(response(bytes.fromhex("0104021234")), 1, 3)
