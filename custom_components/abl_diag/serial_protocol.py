"""Small Modbus-ASCII transport for the ABL EVCC2/3 dialect.

ABL uses '>' as response start instead of the standard Modbus-ASCII ':'.
"""
from __future__ import annotations

import serial


class AblProtocolError(Exception):
    """Invalid or unexpected ABL response."""


def _lrc(payload: bytes) -> int:
    return (-sum(payload)) & 0xFF


def _frame(payload: bytes, start: bytes) -> bytes:
    return start + payload.hex().upper().encode() + f"{_lrc(payload):02X}".encode() + b"\r\n"


def _decode(line: bytes, expected_id: int, expected_function: int) -> bytes:
    line = line.strip()
    if not line.startswith(b">"):
        raise AblProtocolError("Antwort beginnt nicht mit '>'")
    try:
        raw = bytes.fromhex(line[1:].decode("ascii"))
    except (ValueError, UnicodeDecodeError) as err:
        raise AblProtocolError("Ungültige ASCII-Hex-Antwort") from err
    if len(raw) < 3 or sum(raw) & 0xFF:
        raise AblProtocolError("LRC-Prüfung fehlgeschlagen")
    if raw[0] != expected_id:
        raise AblProtocolError("Falsche Modbus-Geräteadresse")
    if raw[1] == (expected_function | 0x80):
        raise AblProtocolError(f"Modbus-Ausnahme 0x{raw[2]:02X}")
    if raw[1] != expected_function:
        raise AblProtocolError("Unerwarteter Funktionscode")
    return raw[2:-1]


class AblSerial:
    """Synchronous serial client; callers execute it in HA's executor."""

    def __init__(self, port: str, address: int, baudrate: int, timeout: float = 2.0):
        self.port, self.address, self.baudrate, self.timeout = port, address, baudrate, timeout

    def _exchange(self, payload: bytes, function: int) -> bytes:
        with serial.Serial(self.port, self.baudrate, bytesize=8, parity=serial.PARITY_EVEN,
                           stopbits=1, timeout=self.timeout, write_timeout=self.timeout) as connection:
            connection.reset_input_buffer()
            connection.write(_frame(payload, b":"))
            connection.flush()
            line = connection.read_until(b"\n")
        if not line:
            raise TimeoutError(f"Keine Antwort von der ABL eMH1 innerhalb von {self.timeout:g} s")
        return _decode(line, self.address, function)

    def read_registers(self, start: int, count: int) -> list[int]:
        payload = bytes([self.address, 0x03, start >> 8, start & 0xFF, count >> 8, count & 0xFF])
        data = self._exchange(payload, 0x03)
        if len(data) != 1 + count * 2 or data[0] != count * 2:
            raise AblProtocolError("Antwortlänge passt nicht zur Registerabfrage")
        return [int.from_bytes(data[i:i+2], "big") for i in range(1, len(data), 2)]

    def write_register(self, address: int, value: int) -> None:
        payload = bytes([self.address, 0x10, address >> 8, address & 0xFF, 0, 1, 2,
                         value >> 8, value & 0xFF])
        data = self._exchange(payload, 0x10)
        if data != bytes([address >> 8, address & 0xFF, 0, 1]):
            raise AblProtocolError("Schreibbestätigung stimmt nicht überein")
