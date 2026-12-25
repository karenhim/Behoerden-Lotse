---
phase: 02-brief-beh-rde-ziel-und-karte
plan: "03"
status: complete
subsystem: resources
tags: [bafoeg, meilensteine, quellen, fachpruefung]
requires: []
provides: [Acht freigegebene Berliner BAföG-Schritte M1–M8, Datierte Quellenauszüge, An den Inhalt gebundene Fachfreigabe]
affects: [02-06, 02-08]
tech-stack:
  added: []
  patterns: [Fachfreigabe über SHA-256 je Schritt und Quelle]
key-files:
  created: [resources/bafoeg/milestones.json, resources/bafoeg/source_excerpts.json, resources/bafoeg/review.json, tests/test_bafoeg_sources.py, tests/check_bafoeg_approval.py, .planning/phases/02-brief-beh-rde-ziel-und-karte/02-03-ZWEITPRUEFUNG.md]
  modified: []
key-decisions:
  - "Karen hat M1–M8 am 2026-12-25 gegen die amtlichen Quellen geprüft und freigegeben."
  - "M2: Der Text passt zum direkten Link auf BAföG Digital (Variante A statt Umweg über die Seite des studierendenWERKs)."
  - "M7: Die Empfehlung „am besten zwei Monate vor Ablauf des Bewilligungszeitraums“ aus der Quelle wird wiedergegeben. Das ist eine allgemeine Empfehlung, keine persönliche Frist."
duration: mehrere Sitzungen (Checkpoint-Wartezeit 22.–25.12.2026)
completed: 2026-12-25
plan_head_before: d8b8e7de0731d675d6a438669f5e32c17effcb9d
plan_head_after: 55d0ec937dc93290b7266e22b3d3eaa3acef9367
actuals:
  tasks: 3
  commits: 5
---

# Phase 2, Plan 03 – Acht belegte Berliner BAföG-Schritte

M1 bis M8 beschreiben den BAföG-Weg in Berlin von der Zuständigkeit bis zur Rückzahlung. Jeder Schritt hat eine amtliche URL, ein Abrufdatum und ein wörtliches Zitat aus dem lokal gesicherten Auszug. M2, M3 und M7 führen zu einem Portal: BAföG Digital oder das Berliner Upload-Portal. `review.json` bindet die Freigabe je Schritt an einen SHA-256 über Schritt und Quelle. Jede spätere Änderung hebt die Freigabe des betroffenen Schritts auf.

| Aufgabe | Rot | Grün |
|---|---|---|
| Acht Schritte mit Quellen und Portalwegen | `44eaa96` | `c22a700` |
| Freigabe an den geprüften Inhalt binden | `843488b` | `30b69c5` |
| Fachliche Zweitprüfung (Checkpoint) mit Korrektur von M2 und M7 | Test im Commit `55d0ec9`, vorher rot gesehen | `55d0ec9` |

Die Aufgaben 1 und 2 hat Codex ausgeführt. Den Checkpoint hat Claude Code nach dem Sitzungsstart-Review abgeschlossen, das keinen Änderungsbedarf am Code ergab.

## Fachprüfung

- Prüferin: Karen, Prüfdatum 2026-12-25, alle acht Schritte einschließlich der Portalwege geprüft.
- Zwei Korrekturen vor der Freigabe:
  - M2: „Öffne das Antragsportal über den Link des Berliner Amts.“ wurde zu „Das Berliner BAföG-Amt verweist auf dieses Portal.“
  - M7: „vor Ablauf des Zeitraums“ wurde zu „am besten zwei Monate vor Ablauf des Bewilligungszeitraums“.
- Die korrigierten Texte hat Karen vorher wörtlich gesehen und gewählt.

## Prüfergebnisse

| Prüfung | Kommando | Ergebnis |
|---|---|---|
| Checkpoint, Rot | `.\.venv\Scripts\python.exe -m pytest -q tests/test_bafoeg_sources.py` | 1 fehlgeschlagen (`test_reviewed_wording_for_application_steps`, alter Wortlaut), 8 bestanden |
| Freigabe | `.\.venv\Scripts\python.exe -m pytest -q tests/check_bafoeg_approval.py` | 1 bestanden (vorher fehlgeschlagen mit „Fachliche Zweitprüfung ausstehend“) |
| Offline-Suite laut Plan | `.\.venv\Scripts\python.exe -m pytest -q tests` | 182 bestanden in 63,71 s |
| Gesamtlauf ohne Pfad | `.\.venv\Scripts\python.exe -m pytest -q` | 187 bestanden in 51,21 s |

## Abweichungen

- Die Rot- und Grünausgaben der Aufgaben 1 und 2 stehen nicht in dieser SUMMARY, weil die Codex-Sitzung vor dem Schreiben der SUMMARY am Checkpoint anhielt. Die Commitfolge Test vor Umsetzung ist oben belegt.
- Abschluss nach dem Safe-Resume-Gate über „close out manually“. Es wurde kein neuer Executor gestartet.

## Self-Check: PASSED

Alle Dateien aus `key-files` vorhanden. Fünf Plancommits im aktuellen Branch nachgewiesen. MEIL-01 ist inhaltlich freigegeben, die Produktansicht folgt in 02-06.
