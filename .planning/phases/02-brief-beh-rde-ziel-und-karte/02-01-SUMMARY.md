---
phase: 02-brief-beh-rde-ziel-und-karte
plan: "01"
requirements-completed: [BRIEF-01, BRIEF-03, DATA-05]
---
# 02-01 · Belegte Vorschau für einen Einzelbrief

Der reguläre Upload liefert neben den bisherigen Feldern Belege mit Wert, Rolle, Start, exklusivem Ende und Zitat aus dem geschwärzten Brief. Eine nicht belegte Frist überschreibt keine belegte Frist einer anderen Aufgabe. Einwilligungs- und Uploadtests decken gespeicherte und flüchtige Ergebnisse sowie PDF-, Scan- und Fotopfade mit nachgebildeter Modellgrenze ab. Der erste Umsetzungscommit ist 8325662.

## Prüfung
Der Executor meldete 37 bestandene Beleg- und Einwilligungstests. Nach der Übergabe prüfte der Orchestrator die vollständige Offline-Suite frisch mit ` .\.venv\Scripts\python.exe -m pytest -q tests `: 167 passed in 52.18s. Ein nachträglich separat prüfbares Rot-Protokoll lag für den zweiten Schritt nicht vor. Die briefübergreifende Zuordnung ist Gegenstand von 02-06.
