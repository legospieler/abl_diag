# Changelog

## 0.2.0 – vorbereitet

### Behoben
- Enable fordert jetzt mit `0xA1A1` den freigegebenen Wartezustand (A1) an.
- `0xE2E2` wird nicht mehr als Enable-Befehl verwendet, da es den Setup-Modus anfordert.
- Der Status E2 wird bei der Enabled-Rückmeldung ausdrücklich abgelehnt.

### Sicherheit und Tests
- Disabled bleibt an den bestätigten Status E0 und den Befehl `0xE0E0` gebunden.
- Tests prüfen die Enable-/Disable-Schreibbefehle, unerwartete Statuswerte und die Sicherheitsrückschaltung.
- Der Nach-Merge-Pytest-Lauf #52 auf `main` war erfolgreich.

### Bekannte Einschränkungen
- Die Kommunikation wurde noch nicht kontrolliert am realen Ladegerät validiert.
- Die CSV-Download-Oberfläche ist noch nicht umgesetzt.
- Die HACS-Validierung meldet weiterhin ausschließlich fehlende Repository-Topics; diese Prüfung ist noch offen.

> Dies ist die vorbereitete Release-Dokumentation. Ein Git-Tag und ein veröffentlichtes GitHub-Release sind damit noch nicht erstellt.
