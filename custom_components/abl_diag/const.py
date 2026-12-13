"""Integration constants."""

from typing import Final

DOMAIN: Final = "abl_diag"
PLATFORMS: Final = ["sensor", "number", "switch", "binary_sensor"]

CONF_SERIAL_PORT: Final = "serial_port"
CONF_BAUDRATE: Final = "baudrate"

DEFAULT_NAME: Final = "ABL eMH1"
DEFAULT_BAUDRATE: Final = 19200
SUPPORTED_BAUDRATES: Final = (9600, 19200, 38400, 57600, 115200)

STATE_UNKNOWN: Final = "unknown"
