---
phase: 02-brief-beh-rde-ziel-und-karte
plan: "02"
status: complete
subsystem: evaluation
tags: [bafoeg, holdout, gold]
requires: []
provides: [Eingefrorener BAföG-Testteil, Inhaltsprüfung für Schreibpfade]
affects: [02-07, 02-08]
tech-stack:
  added: []
  patterns: [Vorgangsweise Trennung, Inhaltsprüfung über SHA-256]
key-files:
  created: [gold/bafoeg/letters.jsonl, gold/bafoeg/split.json, gold/bafoeg/README.md, tests/test_gold_split.py, bafoeg_holdout.py]
  modified: []
key-decisions:
  - "Neun Briefe aus sechs Vorgängen, ergänzt um eine Transkriptionsvariante."
duration: 9 min
completed: 2026-12-22
plan_head_before: 948cd563266c58a2f4f634b6e49e61e03434f0ac
plan_head_after: f8019fdb83670834b9f064bb8e2a4411e7e8d0d2
actuals:
  tokens: 4627
  tasks: 2
  commits: 4
---

# Phase 2, Plan 02 – Eingefrorener Berliner BAföG-Testteil

Commit `eeda78d` fixiert sechs Entwicklungstexte aus vier Vorgängen und vier reservierte Texte aus zwei Vorgängen. Die vier öffentlichen Teambriefe gehören zum Entwicklungsteil. Zwei der reservierten Texte sind Transkriptionen desselben Briefs. Die neun eigenständigen Schreiben umfassen unter anderem eine Bewilligung mit Zahlungsdatum ohne persönliche Frist.

| Aufgabe | Rot | Grün |
|---|---|---|
| Bestand, Beschriftungen und feste Vorgangszuordnung | `a5f2294` | `eeda78d` |
| Umbenannte Uploads und Transkriptionsvarianten erkennen | `0f1b503` | `f8019fd` |

Der Aufruf `bafoeg_holdout.is_holdout(masked_text)` prüft den vollständigen geschwärzten Inhalt. Die Vergleichsschlüssel stammen aus dem Manifest. Die späteren Schreibpfade in 02-07 und 02-08 können den Filter direkt aufrufen.

## Prüfergebnisse

Die gezielten Läufe verwendeten die Fixture `isolated` mit einem temporären Datenbankpfad. Die Inhaltsprüfung benötigt keine Datenbankverbindung.

| Prüfung | Kommando | Ergebnis |
|---|---|---|
| Aufgabe 1, Rot | `.\.venv\Scripts\python.exe -m pytest -q tests/test_gold_split.py --tb=line` | 5 fehlgeschlagen, eingefrorener Berliner Bestand fehlt |
| Aufgabe 1, Grün | `.\.venv\Scripts\python.exe -m pytest -q tests/test_gold_split.py` | 5 bestanden |
| Aufgabe 2, Rot | `.\.venv\Scripts\python.exe -m pytest -q tests/test_gold_split.py --tb=line` | 1 fehlgeschlagen, Produktfilter fehlt, 5 bestanden |
| Aufgabe 2, Grün | `.\.venv\Scripts\python.exe -m pytest -q tests/test_gold_split.py` | 6 bestanden |
| Gesamte Offline-Suite | `.\.venv\Scripts\python.exe -m pytest -q tests` | 173 bestanden in 54,03 s |

## Abweichungen

Keine. Der Freeze belegt den Stand vor Einbau der Lernereignisse. Eine Bewertung der Extraktionsqualität steht in dieser Aufgabe nicht an.

## Self-Check: PASSED

Fünf Dateien vorhanden, vier Aufgabencommits im aktuellen Branch nachgewiesen. `git diff --check` meldete keine Formatfehler.
