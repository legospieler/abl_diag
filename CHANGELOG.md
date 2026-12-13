# Changelog

## 0.3.0-dev1

- Replaced the diagnostic-only implementation with a clean ABL eMH1 integration bootstrap.
- Added a Home Assistant config flow and entity platforms with stable unique IDs.
- Separated physical wallbox enable, logical EVCC enable and actual IEC feedback concepts.
- Kept physical and logical control entities unavailable until the protocol and state machine are verified.
- Removed the non-functional phase-switching option placeholder.
- Added Home Assistant config-entry loading tests and expanded lint/format CI checks.

This is a development foundation, not a functional wallbox driver. No serial commands are sent.
