---
phase: 01-fundament
plan: 01
subsystem: infra
tags: [pilot-removal, jinja2, pypdf, pytest, git]
status: complete

requires: []
provides:
  - Pilot Wohnsitz-Anmeldung aus main entfernt, auf pilot/residence (e12b7d6) erhalten
  - Umbenennung Behörden-Lotse in ics.py und viewer.py auf main
  - .planning/research/MCP.md (MCP-Erkenntnisse des Pilots, Deutsch)
  - jinja2 3.1.6 und pypdf 7.4.2 installiert, requirements.txt aktualisiert
  - Test test_pdf_text_layer_read_locally (Text-PDF ohne Modellaufruf)
affects: [01-02, 01-09]

actuals:
  tokens: 2475
  tasks: 3
  commits: 2

plan_head_before: 67b477e3fef2e92e9ca46f8e2c0929cc914ddca3
plan_head_after: ebcecfaf4535e5051955a1af98e211a9edecba6b

tech-stack:
  added: [jinja2>=3.1.6,<4, pypdf>=7.4,<8]
  patterns: [Mutationslauf für sofort grüne Sicherungstests]

key-files:
  created: [tests/test_pilot_removed.py, .planning/research/MCP.md]
  modified: [ics.py, viewer.py, requirements.txt, tests/test_offline.py]

key-decisions:
  - "D-16: pypdf>=7.4,<8 beibehalten (installiert 7.4.2, Suite grün); kein Rückfall auf >=7.2 nötig"
  - "Commits direkt auf main erlaubt (git.allow_default_branch_commits=true, Entscheidung der Nutzerin)"

requirements-completed: [FUND-01]
duration: mehrere Sitzungen (Checkpoint dazwischen)
completed: 2026-12-19
---

# Phase 1 Plan 01: Pilot entfernen, Paketprüfung, jinja2 Summary

Der Pilot liegt nur noch auf `pilot/residence`, `main` trägt die Umbenennung, `jinja2` 3.1.6 und `pypdf` 7.4.2 sind nach menschlicher Paketprüfung installiert, und die Suite ist mit 22 Tests grün.

## Ergebnis je Aufgabe

| Aufgabe | Ergebnis | Commit |
|---|---|---|
| 1 Pilot entfernen, MCP.md, Umbenennung | erledigt | `f939897` |
| 2 Paketprüfung (Checkpoint) | Antwort der Nutzerin: „freigegeben“ (jinja2, markupsafe, pypdf 7.4.x) | kein Commit |
| 3 requirements.txt, Installation, PDF-Test | erledigt | `ebcecfa` |

## Nachweise (verification-before-completion)

### Aufgabe 1

- Vorbedingung: `git cat-file -e pilot/residence:services.py` und `...:mcp_server.py` Exit 0.
- Hash-Abgleich aller sieben Dateien gegen `pilot/residence` (`git hash-object` gegen `git rev-parse pilot/residence:<datei>`) lief zweimal, alle gleich (T-01-01 erfüllt). `pilot/residence` ist unverändert `e12b7d66c6e6f53906f4bddb9f6f7b980f18696b`.
- ROT (Hauptarbeitsbaum), `python -m pytest -q tests/test_pilot_removed.py` ergab `3 failed, 3 passed in 1.26s`. Rot waren `test_pilot_files_absent`, `test_no_python_module_imports_pilot` (Verursacher `app.py: services`, +4) und `test_mcp_notes_exist`.
- GRÜN, `python -m pytest -q tests/test_pilot_removed.py` ergab `6 passed in 0.41s`; die ganze Suite damals `21 passed in 4.02s`.
- Frisch ausgeführt in dieser Sitzung (nach dem Commit):
  - `python -m pytest -q tests/test_pilot_removed.py` ergab `6 passed in 0.44s`
  - Status-Prüfung der drei Pilotdateien im Hauptarbeitsbaum (`git status --porcelain -- services.py mcp_server.py requirements-mcp.txt`, `test -z`) ergab Exit 0
  - `git show HEAD:ics.py | grep -c 'PRODID:-//Behoerden-Lotse//EN'` ergab `1`
  - `git show HEAD:viewer.py | grep -c 'Behörden-Lotse'` ergab `2`
  - `grep -c "pilot/residence" .planning/research/MCP.md` ergab mindestens 1 (Datei im Commit enthalten)
  - `git show --stat --format= f939897` listet genau `.planning/research/MCP.md`, `ics.py`, `tests/test_pilot_removed.py`, `viewer.py`, nichts aus `.claude/` oder `.codex/` (T-01-02 erfüllt)

### Aufgabe 3

- `python -m pip install -r requirements.txt` installierte `MarkupSafe-3.0.4 jinja2-3.1.6 pypdf-7.4.2` (pypdf 7.2.0 wurde ersetzt). `python -m pip show jinja2` ergab `Version: 3.1.6`.
- `python -c "import jinja2, markupsafe, pypdf; print(jinja2.__version__, pypdf.__version__)"` ergab `3.1.6 7.4.2`, Exit 0.
- `python -m pytest -q tests/test_offline.py::test_pdf_text_layer_read_locally` ergab `1 passed in 0.45s`.
- `python -m pytest -q` ergab `22 passed in 4.70s`.
- `grep -c "^jinja2>=3.1.6,<4$" requirements.txt` ergab `1`; `grep -cE "^pypdf>=7\.(4|2),<8$" requirements.txt` ergab `1` (Eintrag `pypdf>=7.4,<8`).
- Mutationslauf (Test läuft sofort grün, deshalb einmal rot gesehen): mit `monkeypatch.setattr(ocr, "MIN_PDF_TEXT", 10000)` in einer temporären Testdatei ergab `1 failed in 0.64s` mit `AssertionError: kein Modellaufruf erwartet`, weil das Text-PDF nun als gescannt gilt und der Modellaufruf ausgelöst wird. Die temporäre Datei wurde danach gelöscht und nicht committet.

## Abweichungen vom Plan

**1. [Rule 3 - Blocker] Schutz des Standardzweigs blockierte den Commit von Aufgabe 1**
- Gefunden bei: Aufgabe 1, Commit.
- Problem: Der GSD-Wächter für geschützte Zweige lehnte Commits auf `main` ab.
- Lösung: Die Nutzerin entschied, direkt auf `main` zu committen; der Orchestrator setzte `git.allow_default_branch_commits: true` in `.planning/config.json`. Diese Datei wurde von mir nicht angefasst und nicht committet.
- Commit: `f939897`

Sonst keine. Die D-16-Rückfalloption `pypdf>=7.2,<8` wurde nicht benötigt: Die Prüfung wurde freigegeben und die Suite ist mit pypdf 7.4.2 grün.

## Bekannte Stubs

Keine.

## Bedrohungs-Flags

Keine neue Angriffsfläche. T-01-SC durch den Checkpoint (Aufgabe 2) vor der Installation abgedeckt.

## Hinweis

`.planning/PROJECT.md` war während der Ausführung vom Orchestrator verändert und wurde von diesem Plan nicht gestaget. `.planning/config.json`, `.planning/state.json`, `.claude/`, `.codex/` blieben unberührt.

## Self-Check: PASSED

- Dateien vorhanden: `tests/test_pilot_removed.py`, `.planning/research/MCP.md`, `requirements.txt`, `tests/test_offline.py` (geprüft per `git show --stat`).
- Commits vorhanden: `f939897`, `ebcecfa` (auf main, `git rev-list --count 67b477e..HEAD` = 2).
