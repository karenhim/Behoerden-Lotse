---
status: testing
phase: 01-fundament
source: [01-VERIFICATION.md]
started: 2026-12-19T22:40:00Z
updated: 2026-12-19T22:40:00Z
---

## Current Test

number: 1
name: Altbestand im Lern-Dashboard sichtbar (Plan 01-11 human-check)
expected: |
  python app.py starten, Reiter „Lern-Dashboard“: „Altbestand (importiert): 11“; Reiter „Behördenübersicht“: keine Zeile durch den Import
awaiting: user response

## Tests

### 1. Altbestand im Lern-Dashboard sichtbar (Plan 01-11 human-check)
expected: python app.py starten, Reiter „Lern-Dashboard“: „Altbestand (importiert): 11“; Reiter „Behördenübersicht“: keine Zeile durch den Import
result: [pending]

### 2. Gestaltung gegen die Präsentation prüfen (Plan 01-05)
expected: python app.py --offline, http://127.0.0.1:8000: Schrift (Public Sans), Farben, Tab-Fokus immer sichtbar, bei Handybreite einspaltig und nichts abgeschnitten
result: [pending]

### 3. Einwilligungsdialog und Kamera bedienen (Plan 01-06)
expected: Ohne Häkchen erscheint die Meldung zum Senden; Lernen ist gesperrt, bis Speichern angekreuzt ist; Beispielbrief mit allen drei Häkchen, Frist korrigieren zeigt 'Gespeichert'; Foto-aufnehmen-Knopf öffnet auf dem Handy die Kamera
result: [pending]

### 4. Drei Reiter durchklicken (Plan 01-07)
expected: Brief mit allen Einwilligungen und einen nur mit Senden prüfen; Behördenübersicht zeigt nur den gespeicherten Brief; Lern-Dashboard zeigt Zahlen, Altbestand und Baseline v0
result: [pending]

### 5. python sweep.py, python viewer.py, README lesen (Plan 01-09)
expected: Deutsche Baseline-Seite erscheint im Lern-Dashboard; README ist verständlich und die Schnellstart-Befehle laufen
result: [pending]

## Summary

total: 5
passed: 0
issues: 0
pending: 5
skipped: 0
blocked: 0

## Gaps
