# ABL eMH1 Diagnose für Home Assistant

**Vorbereiteter Release: 0.2.0** · Noch nicht als GitHub-Release veröffentlicht.

Eigenständige Home-Assistant-Integration zur manuellen RS485-Diagnose einer ABL eMH1.

Die Änderungen dieser Version sind in [CHANGELOG.md](CHANGELOG.md) dokumentiert.

## Funktionsumfang dieses Entwicklungsstands

- Zwei manuelle Buttons: **Fahrzeug eingesteckt** und **Fahrzeug nicht eingesteckt**.
- Ein Tastendruck startet einen einmaligen Diagnoseablauf.
- Direkte Modbus-ASCII-Kommunikation über RS485.
- Registerstände vor/nach der Umschaltung werden als Rohwerte protokolliert.
- CSV-Messhistorie im Home-Assistant-Konfigurationsverzeichnis.
- RS485-Statussensoren: letzter Zugriff (online/offline/unknown), Zeitpunkt des letzten erfolgreichen Zugriffs und letzter Fehler.
- Kommunikation wird ausschließlich durch echte Diagnose-I/O aktualisiert; kein zyklisches Polling oder künstlicher Verbindungstest.

## RS485-Status verstehen

Der Status **online** bedeutet, dass die letzte tatsächliche Modbus-Transaktion erfolgreich war. **offline** bedeutet, dass die letzte Transaktion fehlgeschlagen ist. Vor dem ersten Zugriff ist der Status **unknown**. Da absichtlich kein Hintergrund-Polling stattfindet, ist dies kein Echtzeit-Ping und kann nach einer Unterbrechung veraltet sein, bis der nächste Button eine Kommunikation auslöst.

Der letzte erfolgreiche Zugriff bleibt als Zeitstempel erhalten. Der letzte Fehler bleibt als Diagnoseinformation erhalten, auch wenn spätere Zugriffe wieder funktionieren.

## Schnittstelle

Standardwerte: `/dev/ttyUSB0`, 38400 Baud, 8E1, Modbus ASCII, Geräteadresse 1. ABL verwendet als Antwort-Startzeichen `>` statt des üblichen Modbus-ASCII-Zeichens `:`.

## Registerumfang – wichtige Einschränkung

ABL-Dokument 05 0015 20 Rev. B bezeichnet sich ausdrücklich als **API subset** und dokumentiert folgende lesbare Blöcke:

- `0x0001–0x0002`: Geräte-ID, Firmware und Konfiguration
- `0x0003`: Modbus-Einstellungen
- `0x0006–0x0007`: Systemflags
- `0x002E–0x0032`: Status, CP-/Digitaleingänge, PWM und Phasenströme
- `0x0033–0x0035`: Status und Phasenströme

Das ist keine vollständige interne Registerliste der Wallbox. Nicht dokumentierte Adressen werden nicht blind gelesen. Das Steuerregister `0x0005` ist ein Schreibregister und wird nicht als Messregister behandelt. Für die Zustandssteuerung gilt: `0xA1A1` fordert den freigegebenen Wartezustand an, `0xE0E0` deaktiviert; `0xE2E2` führt in den Setup-Modus und wird von dieser Diagnose nicht als Enable-Befehl verwendet.

## Sicherheit / Teststatus

Die Enabled-/Disabled-Umschaltung beeinflusst den Ladebetrieb und kann einen Ladevorgang unterbrechen. Nach jedem Schaltbefehl wird der dokumentierte Statusblock ab `0x002E` erneut gelesen:

- **Enabled** wird mit `0xA1A1` angefordert und gilt bei A1 (Warten auf Fahrzeug/EVCC) sowie den bekannten aktiven Ladezuständen B1, B2, C2, C3, C4 und F7 als bestätigt. `0xE2` ist ausschließlich Setup-Modus und wird ausdrücklich nicht als Enabled akzeptiert.
- **Disabled** gilt ausschließlich bei Zustand E0 als bestätigt.
- Fehlende, unvollständige oder unerwartete Rückmeldungen brechen die Diagnose ab.

Sobald ein Enable-Befehl versucht wurde, führt jeder Fehlerpfad einen bestmöglichen Rückschaltversuch auf Disabled einschließlich erneuter Zustandsprüfung aus. Das gilt auch bei einem Timeout beim Enable-Schreibbefehl, weil der Befehl die Wallbox trotz fehlender Antwort erreicht haben könnte. Scheitert die Rückschaltung, wird ein deutlich gekennzeichneter Sicherheitsfehler gespeichert und der ursprüngliche Diagnosefehler bleibt als auslösender Fehler erhalten. Ein erfolgreich abgeschlossener Messdatensatz wird in diesem Fall nicht erzeugt.

**Wichtiger Hinweis:** Dieser Entwicklungsstand ist nicht am realen Gerät validiert und noch nicht für den produktiven Einsatz freigegeben. Die CI-Tests prüfen die simulierten Modbus-Abläufe; anschließend sind insbesondere die Statuscodes und das Rückschaltverhalten am konkreten Gerät kontrolliert zu verifizieren. Die CSV-Download-Oberfläche ist weiterhin offen.
