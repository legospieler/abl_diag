# ABL eMH1 – Home Assistant Integration

This repository is being rebuilt as a complete Home Assistant integration for the ABL eMH1 wallbox.

## Target functionality
- Direct RS485 communication with the wallbox.
- Wallbox sensors and charging-current control.
- Separate logical EVCC enable/current request and physical wallbox charging enable.
- Actual IEC A/B/C/D state decoded from wallbox feedback, never synthesized from EVCC state.
- Optional 1-phase/3-phase switching configured in the integration, with an external HA control entity and an independent confirmation entity.
- Verified writes, timeouts, communication diagnostics and fail-safe behavior.

## Bootstrap status
This PR establishes the new integration structure and config flow only. It is not yet a functional wallbox driver. The protocol/register map, serial framing, checksum, polling and write commands must be validated before control entities are made available. Current control entities are deliberately unavailable and cannot transmit commands. The physical Wallbox-Ladefreigabe switch is disabled in the entity registry by default.

No guessed register addresses or unverified write commands are included.

## Setup
Install through HACS as a custom integration, restart Home Assistant, then add ABL eMH1 through Devices & Services. Select the serial adapter path and the baud rate confirmed for the specific RS485 interface.

## Roadmap
1. Validate RS485 physical layer and protocol against authoritative documentation and bus captures.
2. Implement read-only communication and state decoding with protocol tests.
3. Add measured electrical sensors and IEC A/B/C/D state.
4. Add verified current control and separate physical enable/disable.
5. Add EVCC command retention and feedback.
6. Add optional confirmation-gated phase switching.
7. Complete hardware-in-the-loop, Home Assistant and HACS validation before stable release.

## Safety
Do not connect this bootstrap to a live charging installation expecting control functionality. It intentionally performs no serial writes.
