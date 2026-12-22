---
phase: "02"
slug: brief-beh-rde-ziel-und-karte
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-21
---

# Prüfstrategie für Phase 2

Die dritte Spalte der Anforderungstabelle bildet alle 16 IDs auf überprüfbare Ergebnisse ab. Für neue pytest-Fälle die folgenden **vorgeschlagenen** Dateinamen in den Plänen verbindlich zuordnen. Alle Befehle ab Projektwurzel in PowerShell ausführen.

| Vorgeschlagene Suite / Kommando | Zuständigkeit |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_evidence.py` | BRIEF-01, BRIEF-03, D-01–04. Foto/Text-PDF/Scan, zwei offene Handlungen, fehlender oder falscher Referenzbrief, nachgelieferter früherer Brief. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_review.py` | BRIEF-02, BRIEF-04, ZUORD-01–04, LERN-01–02, D-05–12. Atomarer Commit, Rollback, wiederholte Übermittlung, abweichender Zweitabschluss, drei unabhängige Lernereignisse. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_consent.py tests/test_db.py` | Einwilligungsmatrix und Migration mit Altbestand, Zweitlauf und leeren Inhaltsfeldern erweitern. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_bafoeg_sources.py tests/test_gold_split.py` | BRIEF-05, MEIL-01, LERN-04. Acht Zitate in den Quellkopien, reale Freigabe manuell; Manifestintegrität und Trennung der Verbraucher technisch prüfen. |
| `.\.venv\Scripts\python.exe -m pytest -q tests/test_bafoeg_e2e.py` | DEMO-01–02, DATA-05, ZUORD-04. Reale HTTP-Strecke mit gesperrtem externem Netz, leere Temp-DB, zwei Uploads, bewusste Bestätigung, erneuter GET der Übersicht, beide Briefdaten, Fristenexport. Beide Testfälle, zusätzlich fehlendes erstes Schreiben. |

**Welle 0:** Quellkopien und Freigabeprozess, versionierter Test-Split und getrennte Replays, negative Netzwerkprobe mit erlaubtem Loopback, temporäre Datenbank mit Altbestand. Pro Aufgabe zuerst gezielten roten Test protokollieren. Pro Welle und zum Phasenende `.\.venv\Scripts\python.exe -m pytest -q tests`. Zusätzlich echten Browserablauf mit lokaler Offline-App durchführen, insbesondere Fokus, Formularzustand beim Amtswechsel und Klick auf „Bestätigen“. Falls der automatische E2E-Test als reiner HTTP-Client realisiert wird, deckt er diese DOM-Interaktionen nicht ab. [VERIFIED: tests/conftest.py:54-118]
