---
status: complete
phase: 01-fundament
source: [01-VERIFICATION.md]
started: 2026-12-19T22:40:00Z
updated: 2026-12-20T16:36:09Z
---

## Current Test

Abnahme beendet.

## Tests

### 1. Altbestand im Lern-Dashboard sichtbar (Plan 01-11 human-check)
expected: python app.py starten, Reiter „Lern-Dashboard“: „Altbestand (importiert): 11“; Reiter „Behördenübersicht“: keine Zeile durch den Import
result: pass

### 2. Gestaltung gegen die Präsentation prüfen (Plan 01-05)
expected: python app.py --offline, http://127.0.0.1:8000: Schrift (Public Sans), Farben, Tab-Fokus immer sichtbar, bei Handybreite einspaltig und nichts abgeschnitten
result: pass

### 3. Einwilligungsdialog und Kamera bedienen (Plan 01-06)
expected: Ohne Häkchen erscheint die Meldung zum Senden; Lernen ist gesperrt, bis Speichern angekreuzt ist; Beispielbrief mit allen drei Häkchen, Frist korrigieren zeigt 'Gespeichert'; Foto-aufnehmen-Knopf öffnet auf dem Handy die Kamera
result: skipped
reason: "Deferred follow-up: Kamera später. sonst sind Tests grün. (Einwilligung, Lernsperre, Frist korrigieren am Laptop bestanden; Handy-Kamera nicht erreichbar, da Server nur an 127.0.0.1 gebunden, D-22)"

### 4. Drei Reiter durchklicken (Plan 01-07)
expected: Brief mit allen Einwilligungen und einen nur mit Senden prüfen; Behördenübersicht zeigt nur den gespeicherten Brief; Lern-Dashboard zeigt Zahlen, Altbestand und Baseline v0
result: pass

### 5. python sweep.py, python viewer.py, README lesen (Plan 01-09)
expected: Deutsche Baseline-Seite erscheint im Lern-Dashboard; README ist verständlich und die Schnellstart-Befehle laufen
evidence: 20.12.2026 unter Windows mit vorhandener Projektumgebung. `sweep.py` nutzte zwölf vorhandene Auswertungen (91,7 % gesamt). `viewer.py --no-open` erzeugte dashboard/index.html. App mit --offline --no-open und flüchtiger Datenbank gestartet. Startseite, /lernen und /baseline antworteten mit HTTP 200. Das Lern-Dashboard bettet /baseline ein, die Seite enthält die Überschrift „Behörden-Lotse: Auswertung (Baseline v0)“. Keine Neuinstallation oder visuelle Browserabnahme durchgeführt.
feedback: Die Nutzerin hat bestätigt, dass der README-Schnellstart verständlich genug ist, um die App selbst zu starten.
result: pass

## Summary

total: 5
passed: 4
issues: 0
pending: 0
skipped: 1
blocked: 0

## Gaps

## Deferred Follow-Ups

- test: 3
  idea: "Kamera später. sonst sind Tests grün. (Foto-aufnehmen-Knopf auf echtem Handy prüfen; erfordert Zugriff vom Handy auf den Laptop-Server, der laut D-22 nur an 127.0.0.1 bindet)"
  deferred_at: 2026-12-19
