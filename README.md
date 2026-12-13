# ABL eMH1 – Home Assistant Integration

This repository is being rebuilt as a Home Assistant integration for the ABL eMH1 wallbox.

## Target functionality

- Direct RS485 communication with the wallbox.
- Wallbox sensors and charging-current control.
- Separate logical EVCC enable/current request and physical wallbox charging enable.
- Actual IEC A/B/C/D state decoded from wallbox feedback, never synthesized from EVCC state.
- Optional 1-phase/3-phase switching with an external HA control entity and an independent confirmation entity.
- Verified writes, timeouts, communication diagnostics and fail-safe behavior.

## Current development status

The current PR establishes a Home Assistant-compatible integration bootstrap. It does not yet contain a working serial protocol driver. The config entry and platforms can be loaded by Home Assistant, but device-value and control entities remain unavailable until protocol reads and writes have been verified.

The integration deliberately sends no serial bytes. No register addresses, framing, checksums or write commands are guessed. The physical **Wallbox-Ladefreigabe** entity is disabled by default in the entity registry.

The options flow does not yet expose phase-switching settings because no phase-switching behavior is implemented. This avoids saving settings that currently have no effect.

## Setup

Install through HACS as a custom integration, restart Home Assistant, then add ABL eMH1 through Devices & Services. Select the serial adapter path and a baud rate verified for the connected RS485 interface.

## Roadmap

1. Validate the RS485 physical layer and protocol against authoritative documentation and captured bus traffic.
2. Implement read-only communication and state decoding with protocol tests.
3. Add measured electrical sensors and actual IEC A/B/C/D state.
4. Add verified current control and separate physical enable/disable.
5. Add EVCC command retention and feedback.
6. Add optional confirmation-gated phase switching.
7. Complete hardware-in-the-loop, Home Assistant and HACS validation before a stable release.

## Safety

Do not connect this bootstrap to a live charging installation expecting control functionality. It intentionally performs no serial writes.
