---
gsd_state_version: "1.0"
current_phase: 02
current_phase_name: Brief, Behörde, Ziel und Karte
current_plan: 9
status: executing
stopped_at: Plan 02-09 ausgeführt, Verifikation human_needed, UAT offen (02-UAT.md)
last_updated: "2026-12-30T09:57:35.712Z"
last_activity: 2026-12-30
last_activity_desc: Phase 02 execution started
state_head: f1d3712427b5d32f018a905b4100769543edeeb3
progress:
  total_phases: 4
  completed_phases: 1
  total_plans: 20
  completed_plans: 19
  percent: 47
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-12-18)

**Core value:** Ein Brief geht rein, und die Studierende bekommt einen richtigen, mit Quelle belegten nächsten Schritt in ihrem BAföG-Vorgang, von ihr bestätigt; jede Bestätigung macht den Agenten messbar besser.
**Current focus:** Phase 02 — Brief, Behörde, Ziel und Karte

## Current Position

Phase: 02 (Brief, Behörde, Ziel und Karte) — EXECUTING
Current Plan: 9
Total Plans in Phase: 9
Status: Verifikation human_needed, Browserprüfung offen
Last activity: 2026-12-30 — 02-09 ausgeführt und verifiziert

Progress: [█████░░░░░] 47%

## Performance Metrics

**Velocity:**
- Total plans completed: 11
- Average duration: - min
- Total execution time: 0.0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01 | 11 | - | - |

**Recent Trend:**
- Last 5 plans: -
- Trend: -

*Updated after each plan completion*
**Per-Plan Metrics:**

| Plan | Duration | Tasks | Files |
|------|----------|-------|-------|
| Phase 1 P01 | mehrere Sitzungen | 3 tasks | 6 files |
| Phase 01 P02 | 15min | 1 tasks | 9 files |
| Phase 01 P03 | 45min | 3 tasks | 12 files |
| Phase 01 P05 | 12min | 2 tasks | 8 files |
| Phase 01 P08 | 14 min | 2 tasks | 1 files |
| Phase 01 P04 | 17min | 3 tasks | 10 files |
| Phase 01 P06 | 25min | 2 tasks | 5 files |
| Phase 01 P07 | 20min | 2 tasks | 8 files |
| Phase 01 P09 | 20min | 2 tasks | 3 files |
| Phase 01 P10 | 4min | 2 tasks | 2 files |
| Phase 01 P11 | 9h32m (Checkpoint-Wartezeit) | 3 tasks | 1 files |
| Phase 02 P03 | mehrere Sitzungen (Checkpoint 22.–25.12.) | 3 tasks | 6 files |
| Phase 02 P04 | 18min | 3 tasks | 13 files |
| Phase 02 P05 | 22min | 2 tasks | 11 files |
| Phase 02 P06 | 27min | 3 tasks | 13 files |
| Phase 02 P07 | 35min | 2 tasks | 9 files |
| Phase 02 P08 | 40min | 2 tasks | 14 files |

## Accumulated Context

### Decisions

Vollständiges Protokoll in PROJECT.md (Wichtige Entscheidungen) und `.planning/feedback/2026-12-18-new-workflow.md`.
Aktuelle Entscheidungen für die Arbeit:

- [Roadmap]: 4 Phasen; Phase 1 und 2 demo-kritisch, Phase 3 zuerst kürzen, Phase 4 in der Demo nur erste Zahlen
- [Roadmap]: DEMO-01 und DEMO-02 liegen in Phase 2 (schließen den Schnitt ab), nicht in Phase 4
- [Roadmap]: Phase 4 hängt nur an Phase 2 und darf bei Zeitnot vor Phase 3 laufen
- [Roadmap]: Oberfläche mit Jinja2 und kleinem `app.js`; flaches Modul-Layout; `service.berlin.de` und `berlin.de` nicht in der Allowlist
- [Phase 1]: D-16: pypdf>=7.4,<8 beibehalten (installiert 7.4.2, Suite grün); kein Rückfall auf >=7.2
- [Phase 1]: Commits direkt auf main erlaubt (git.allow_default_branch_commits=true, Nutzerentscheidung)
- [Phase 01]: 01-02: Schema 001 mit letter, corrections, usage; ohne Speichern sind Inhaltsspalten per CHECK NULL (D-04, D-26)
- [Phase 01]: 01-02: Verbindung im Autocommit-Modus, Schreibwege des Kerns nur über db.tx; Memory.add ohne eigenes commit
- [Phase 01]: 01-03: Korrekturwerte werden geschwärzt gespeichert; Korrekturquote nur über Briefe mit Lern-Einwilligung; .ics nur für gespeicherte Briefe
- [Phase 01]: 01-05: Rosa nur als Fläche mit dunkler Schrift, Rot als Text nur auf Hell (Kontrast per WCAG-Test); STATIC zur Laufzeit gelesen
- [Phase 01]: 01-08: Architekturwächter prüfen alle Wurzelmodule dynamisch; Ausnahmen nur TX_OWNERS (core, db) und LETTER_DATA_LAYER (core, db, memory)
- [Phase 01]: 01-04: Echter Import auf data/ noch offen (nur Trockenlauf wegen Datensicherheitsregel); Idempotenz an Kopie von memory.db belegt: 11 Zeilen aus 8 Briefen
- [Phase 01]: 01-04: Kostenzeile in eigener Transaktion über core (LLM.on_usage, Standard store_usage); bleibt bei gescheitertem Brief-Speichern stehen (D-28)
- [Phase 01]: Lernen-Kästchen im Browser gesperrt ohne Speichern; Server erzwingt dasselbe (01-06, D-23)
- [Phase 01]: Beispielbriefe über X-Sample ohne Körper und Temp-Datei; Prüfreihenfolge Guard, Einwilligung, Sample, Endung, Länge fest (01-06, D-22)
- [Phase 01]: 01-07: Altbestand im Lern-Dashboard nur als Zahl, nie in der Behördenübersicht (D-10)
- [Phase 01]: 01-07: GET /baseline mit eigener Sandbox-CSP, _send ersetzt gleichnamige Sicherheitsheader statt sie zu doppeln
- [Phase 01]: 01-09: Baseline-Seite zeigt Dezimalkomma; README nennt den API-Schlüssel nur als Umgebungsvariable (llm.py)
- [Phase 01]: 01-10: Abgelehnte /static-Pfade lösen gar keinen Dateisystemaufruf aus (Segmentprüfung vor resolve(), CR-01)
- [Phase 01]: 01-10: /static/./app.css liefert 404 statt 200 (Fix-Skizze 01-REVIEW.md)
- [Phase 01]: 01-11: Den schreibenden Altbestand-Import führt die Nutzerin selbst aus; der Executor ruft import_memory.py nur mit --dry-run auf (D-10)
- [Phase 01]: 01-11: Sicherung von data/lotse.db über sqlite3-Sicherungs-API mit Original per URI mode=ro, danach journal_mode=DELETE
- [Phase 02]: 02-03: Karen hat M1–M8 am 2026-12-25 fachlich freigegeben; M2 an direkten BAföG-Digital-Link angepasst, M7 mit Empfehlung zwei Monate vor Ablauf — Fachliche Zweitprüfung laut Plan 02-03
- [Phase 02]: 02-04: Speicher additiv (Migration 002, Altbestand als legacy_unreviewed abgeleitet, Bestätigung atomar in einer Transaktion) — Entscheidung Karen 2026-12-25
- [Phase 02]: 02-05: Behörde aus fester Liste (5 Einträge), Antragsname mit Semester nur bei eindeutigem Beleg, widersprüchliches Datum wird abgewiesen statt unbelegt gespeichert — Umsetzung der Phase-2-Entscheidungen
- [Phase 02]: 02-06: Übersicht zeigt offene Aufgabe, Frist und beide Briefzitate; Quellen nur bei passender Freigabe-SHA; Kalender nur aus bestätigten, belegten Fristen — USP Phase 2
- [Phase 02]: Keine Migration 003: Nachträglich aktualisierte Frist bleibt ohne gezieltes Hinzufügen ein unbestätigter Vorschlag; Folgeaufgabe nach Phase 2 — Entscheidung Karen 2026-12-25, demo-sicher, keine weitere Einbahnstraßen-Änderung
- [Phase 02]: 02-07: Drei Lernereignisse je Bestätigung (Zusammenfassung, Behörde, Ziel) nur mit Lernfreigabe und nicht für den eingefrorenen Testteil; atomar mit der Karte — LERN-01/02
- [Phase 02]: Altbestand mit consent_learn=1 erzeugt bei neuer Bestätigung Lernereignisse; die alte Korrektur selbst gilt nicht als Bestätigung — Entscheidung Karen 2026-12-26

### Pending Todos

None yet.

### Blockers/Concerns

- [Phase 1] Vor der Pilot-Entfernung Branch `pilot/residence` anlegen; nicht eingecheckte Änderungen an `README.md`, `ics.py`, `viewer.py` und `app.py` vorher auf Pilot-Anteil prüfen
- ~~[Phase 1] Drei getrennte Einwilligungen oder eine~~ erledigt: D-01 (drei getrennte Einwilligungen)
- [Phase 2] Inhalte sind der Engpass: wer prüft die BAföG-Vorlage M1 bis M8 fachlich; Zugang zu anonymisierten echten Briefen offen
- [Phase 3] Nutzungsbedingungen von bafög.de und studierendenWERK BERLIN klären (Teamentscheidung); wer gibt Quellenänderungen fachlich frei
- [Phase 4] Aufbewahrung beim Modellanbieter bestätigen; AI-Act-Fristen vor jeder Nennung auf EUR-Lex prüfen
- [Dokumente] REQUIREMENTS.md und das gemeinsame Gedächtnis nannten 41 v1-Anforderungen, tatsächlich sind es 40 (7 + 5 + 5 + 4 + 4 + 6 + 7 + 2); in REQUIREMENTS.md korrigiert

### Quick Tasks Completed

| # | Description | Date | Commit | Directory |
|---|-------------|------|--------|-----------|
| 261220-w7x | Zweiter synthetischer BAföG-Vergleichsfall | 2026-12-20 | 7e171ae | [261220-w7x-zweiter-synthetischer-bafoeg-vergleichsf](./quick/261220-w7x-zweiter-synthetischer-bafoeg-vergleichsf/) |

## Deferred Items

Items acknowledged and deferred at milestone close, most recent first:

| Category | Item | Status | Deferred At | Milestone |
|----------|------|--------|-------------|-----------|
| *(none)* | | | | |

## Session Continuity

Last session: 2026-12-26T18:40:01.150Z
Stopped at: Plan 02-09 ausgeführt, Verifikation human_needed, UAT offen (02-UAT.md)
Resume file: None
