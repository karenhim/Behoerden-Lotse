---
status: testing
phase: 02-brief-beh-rde-ziel-und-karte
source: [02-VERIFICATION.md]
started: 2026-12-30T10:23:44.751Z
updated: 2026-12-30T10:23:44.751Z
---

## Current Test

number: 1
name: Offline-App mit neuer, leerer Datenbank starten (`python app.py --offline --db <neuer Pfad außerhalb des Projekts>`, Netz aus, ohne API-Schlüssel) und beide Fälle (April, Mai) getrennt im Browser durchgehen. Deckt auch den human-check aus 02-08 ab; Ergebnis in der Phasen-UAT festhalten.
expected: |
  Upload zeigt Prüfansicht mit KI-Kennzeichnung und beiden Zitaten; ein bewusster Klick auf „Zusammenfassung und Zuordnung bestätigen“ erzeugt genau eine Karte; Übersicht zeigt Behörde, Ziel, Meilenstein, Karte mit Aufgabe, Frist und Belegen; Kalenderlink liefert eine .ics. Ohne --db würde in data/lotse.db geschrieben (IN-02).
awaiting: user response

## Tests

### 1. Offline-App mit neuer, leerer Datenbank starten (`python app.py --offline --db <neuer Pfad außerhalb des Projekts>`, Netz aus, ohne API-Schlüssel) und beide Fälle (April, Mai) getrennt im Browser durchgehen. Deckt auch den human-check aus 02-08 ab; Ergebnis in der Phasen-UAT festhalten.
expected: Upload zeigt Prüfansicht mit KI-Kennzeichnung und beiden Zitaten; ein bewusster Klick auf „Zusammenfassung und Zuordnung bestätigen“ erzeugt genau eine Karte; Übersicht zeigt Behörde, Ziel, Meilenstein, Karte mit Aufgabe, Frist und Belegen; Kalenderlink liefert eine .ics. Ohne --db würde in data/lotse.db geschrieben (IN-02).
result: [pending]

### 2. „Ändern“ und „Änderung übernehmen“ je Bereich, einmal mit Maus und einmal mit Tastatur (human-check aus 02-09, Aufgabe 2)
expected: In `/gsd-verify-work 2` mit einer leeren temporären Datenbank: Vor „Ändern“ ist in jedem Bereich nur „Ändern“ sichtbar, danach nur „Änderung übernehmen“, nach dem Übernehmen wieder nur „Ändern“. „Name des neuen Antrags“ erscheint nur bei „Neuen Antrag anlegen“. Einmal mit Maus, einmal mit Tastatur. Zusätzlich: Fokus springt nach „Ändern“ ins erste Feld; beobachten, wo der Fokus nach „Änderung übernehmen“ bleibt (IN-08).
result: [pending]

### 3. Behörde wechseln im Prüfschritt
expected: Eingaben in den anderen Bereichen bleiben, der Antragsbereich bietet nur Anträge der neuen Behörde an und behält eine noch nicht übernommene Auswahl oder einen neuen Namen; „Name des neuen Antrags“ nur bei „Neuen Antrag anlegen“.
result: [pending]

### 4. Zweiter Browsertab bestätigt abweichend, dann Bestätigung im ersten Tab (409)
expected: Ansicht wird durch den aktuellen Stand ersetzt, Fokus liegt auf der Meldung beziehungsweise auf „Bestätigt“.
result: [pending]

### 5. Gemeinsamen Bestätigungsknopf wirklich anklicken, auch zweimal schnell
expected: Genau eine Karte, drei Lernereignisse bei gespeicherter Lernfreigabe; Knopf nach dem ersten Klick gesperrt; danach Übersicht und Kalenderlink öffnen.
result: [pending]

### 6. Einen Altbestand-Brief im Browser prüfen und bestätigen, auf einer Kopie: App beenden, data/lotse.db (samt lotse.db-wal, falls vorhanden) in einen Ordner außerhalb des Projekts kopieren, mit --db auf die Kopie starten, in der Übersicht „Prüfen“ wählen
expected: Das Formular lässt sich bestätigen. Nennt der Brief kein Ziel, erscheint zuerst eine Meldung und der Bereich Zusammenfassung öffnet sich; nach Eingabe des Ziels entsteht genau eine Karte. Keine Meldung „Ungültige Anfrage.“.
result: [pending]

### 7. .ics im Browser herunterladen und in einer Kalender-App öffnen
expected: Ganztägiger Termin am Fristtag (29.04.2027 bzw. 24.05.2027), Erinnerung drei Tage vorher; Beleg-Beschreibung wird nicht abgeschnitten (IN-06: Zeilen sind nicht gefaltet).
result: [pending]

### 8. <details>-Blöcke („KI-Anteile“, „Ursprünglicher KI-Vorschlag“, „Wofür ist welche Stelle zuständig?“) mit Maus und Tastatur
expected: Auf- und zuklappbar, lesbar.
result: [pending]

### 9. Nur den zweiten Brief hochladen, dann den ersten über „Brief vom 8. April hinzufügen“ nachreichen
expected: Hinweis „Du fügst einen Brief zum Antrag … hinzu“, Antrag im Prüfschritt vorgewählt; nach Bestätigung Frist, beide Zitate, Kalenderlink.
result: [pending]

### 10. App beenden und mit derselben --db neu starten
expected: Übersicht zeigt Karte, Frist, Zitate und erledigten Nachweis unverändert.
result: [pending]

### 11. Fachliche Zweitprüfung M1 bis M8: ist die prüfende Person („Karen“, 2026-12-25) tatsächlich eine zweite Person gegenüber der Autorin der Vorlage?
expected: Eine vom Autor verschiedene Person hat die Einträge gegen die amtlichen Quellen gelesen; sonst Freigabe auf „pending“ setzen und nachholen.
result: [pending]

### 12. Die vier Verbote aus 02-09 bestätigen (ohne Prüfstufe, als unverified markiert): data/lotse.db weder öffnen noch beschreiben; Öffnen von /pruefung/<id> bestätigt und wählt nichts und legt keinen Entwurf an; Annahmeregel für draft_id nicht gelockert; Fehlerantwort ohne Brieftext, Typ, Meldung, Pfad und mit Konsoleneintrag
expected: Zustimmung je Verbot. Einschätzung des Verifiers (nicht bindend): alle vier eingehalten; das vierte gilt nur für GET-Routen, do_POST zeigt bei Status 500 weiter Ausnahmetyp und Meldung.
result: [pending]

## Summary

total: 12
passed: 0
issues: 0
pending: 12
skipped: 0
blocked: 0

## Gaps
