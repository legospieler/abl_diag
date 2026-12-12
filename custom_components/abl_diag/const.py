"""Constants for the ABL eMH1 diagnostic integration."""
from datetime import timedelta

DOMAIN = "abl_diag"
DEFAULT_PORT = "/dev/ttyUSB0"
DEFAULT_ADDRESS = 1
DEFAULT_BAUDRATE = 38400
SERIAL_TIMEOUT = 1.0
CONF_PORT = "port"
CONF_ADDRESS = "address"
CONF_BAUDRATE = "baudrate"
PLATFORMS = ["button", "sensor"]
SCAN_INTERVAL = timedelta(days=3650)  # No polling; coordinator updates only on a user action.

# Registers explicitly documented as readable by ABL document 05 0015 20 Rev. B.
READ_BLOCKS = ((0x0001, 2), (0x0003, 1), (0x0006, 2), (0x002E, 5), (0x0033, 3))
STATE_REGISTER = 0x0004  # Not part of the published subset; do not assume it is readable.
CONTROL_REGISTER = 0x0005
CMD_DISABLE = 0xE0E0
CMD_WAITING = 0xA1A1  # Enabled: waiting for vehicle / EVCC
