---
phase: quick
plan: 261220-w7x
status: complete
---

# Zweiter erfundener Vergleichsfall

Zwei Schreiben mit Vorgang DEMO-27-B und eine separate Musterlösung liegen in `testfaelle/bafoeg/02-nachforderung/`. Wie bei Fall 1 belegt Brief 2 die offene Aufgabe und verweist für deren Frist auf Brief 1. Geändert wurden Nachweise, Aktenzeichen, Daten und die Reihenfolge der bestätigten Unterlage.

## Prüfergebnisse

- Vor der Erstellung meldete die Existenzprüfung aus PLAN.md „Fehlt: 01-brief.txt“. Der Leseversuch für die Lösung ergab `PathNotFound`. Beide Prüfungen endeten mit Exitcode 1.
- Nach der Erstellung wurden alle drei Dateien mit `Get-Content -Raw -Encoding utf8 -ErrorAction Stop` eingelesen. Die Zitate aus der Lösung wurden mit `[regex]::Matches($s,'„([^“]+)“')` extrahiert und mit `.Contains()` im jeweils zugeordneten Brief geprüft. Zusätzlich wurde der Datumsverweis auf den ersten Brief geprüft und das konkrete Fristdatum im zweiten ausgeschlossen.
- Ausgabe bei Exitcode 0: „Zwei Briefe, fünf korrekt zugeordnete Zitate, ein gemeinsamer Vorgang, Frist nur in Brief 1.“

Die Schreiben gehören zum manuellen App-/Chat-Vergleich außerhalb des Gold-Sets. Die Bearbeitungszeit und die von den Testerinnen erlebte Schwierigkeit werden beim lokalen Test erhoben.
