# ABL eMH1 Diagnose für Home Assistant

Eigenständige Home-Assistant-Integration zur manuellen RS485-Diagnose einer ABL eMH1.

## Funktionsumfang dieses Entwicklungsstands

- Zwei manuelle Buttons: **Fahrzeug eingesteckt** und **Fahrzeug nicht eingesteckt**.
- Ein Tastendruck startet einen einmaligen Diagnoseablauf.
- Direkte Modbus-ASCII-Kommunikation über RS485.
- Registerstände vor/nach der Umschaltung werden als Rohwerte protokolliert.
- CSV-Messhistorie im Home-Assistant-Konfigurationsverzeichnis.
- Kein zyklisches Polling.

## Schnittstelle

Standardwerte: `/dev/ttyUSB0`, 38400 Baud, 8E1, Modbus ASCII, Geräteadresse 1. ABL verwendet als Antwort-Startzeichen `>` statt des üblichen Modbus-ASCII-Zeichens `:`.

## Registerumfang – wichtige Einschränkung

ABL-Dokument 05 0015 20 Rev. B bezeichnet sich ausdrücklich als **API subset** und dokumentiert folgende lesbare Blöcke:

- `0x0001–0x0002`: Geräte-ID, Firmware und Konfiguration
- `0x0003`: Modbus-Einstellungen
- `0x0006–0x0007`: Systemflags
- `0x002E–0x0032`: Status, CP-/Digitaleingänge, PWM und Phasenströme
- `0x0033–0x0035`: Status und Phasenströme

Das ist keine vollständige interne Registerliste der Wallbox. Nicht dokumentierte Adressen werden nicht blind gelesen. Das Steuerregister `0x0005` ist ein Schreibregister und wird nicht als Messregister behandelt.

## Sicherheit / Teststatus

Die Enabled-/Disabled-Umschaltung beeinflusst den Ladebetrieb und kann einen Ladevorgang unterbrechen. Die Integration darf erst nach Prüfung der Zustandsrückmeldung und des Fehler-/Abbruchverhaltens am konkreten Gerät produktiv verwendet werden.

**Dieser Entwicklungsstand ist nicht am realen Gerät validiert und noch nicht für den produktiven Einsatz freigegeben.** Vorher sind insbesondere Zustandsbestätigung, Wiederherstellung bei Kommunikationsfehlern, vollständige Tests und CSV-Download-Oberfläche zu vervollständigen.
