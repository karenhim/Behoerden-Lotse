---
phase: 01-fundament
plan: 09
subsystem: ui-docs
tags: [viewer, german-ui, readme, script-escape, mutation-testing]

requires:
  - phase: 01-fundament
    provides: "Plan 01-04: import_memory.py; Plan 01-06: Einwilligung und Kostenprotokoll; Plan 01-07: drei Reiter, Lern-Dashboard mit eingebetteter Baseline"
provides:
  - "viewer.py erzeugt die Baseline-Seite auf Deutsch (lang=de, Behörden-Lotse, Auswertung Baseline v0)"
  - "tests/test_viewer.py: test_viewer_page_is_german, test_viewer_escapes_script_end_in_data"
  - "README.md vollständig auf Deutsch für den Behörden-Lotsen (Start, drei Reiter, Einwilligung, Daten, Import, Evaluationswerkzeug-Ausnahme, Pilot, Entwicklungsweise)"
affects: []

actuals:
  tokens: 4500
  tasks: 2
  commits: 2
plan_head_before: f9e3bec62dcf244a0bfbdef1c2a95634199e15c7
plan_head_after: bbfa69e56bb2238d6debf3295ea3d4872ef626ff
commits: 2

tech-stack:
  added: []
  patterns:
    - "Skript-Einbettung escapt </ als <\\/ und ist durch einen Test mit Mutationslauf gesichert"

key-files:
  created:
    - tests/test_viewer.py
  modified:
    - viewer.py
    - README.md

key-decisions:
  - "Prozentwerte und Punktdifferenzen der Baseline-Seite zeigen Dezimalkomma (reine Darstellung im JavaScript, Datenlogik unverändert)"
  - "README nennt den API-Schlüssel nur als Umgebungsvariable ANTHROPIC_API_KEY, weil llm.py ihn nur von dort liest; config.yaml enthält keine Schlüssel"
  - "Mutationslauf in einer Wegwerfkopie aus git archive HEAD statt im Arbeitsbaum (Datensicherheit)"

requirements-completed: [FUND-06]

duration: 20min
completed: 2026-12-19
status: complete
---

# Phase 01 Plan 09: Deutsche Baseline-Seite und README Summary

**Die Baseline-Seite von `viewer.py` ist deutsch und heißt Behörden-Lotse, die Skript-Einbettung der Lauf-Daten ist per Test mit Mutationslauf gesichert, und die README beschreibt den BAföG-Lotsen vollständig auf Deutsch.**

## Performance

- **Duration:** ca. 20 min
- **Tasks:** 2
- **Files modified:** 3 (`viewer.py`, `tests/test_viewer.py` neu, `README.md`)
- **Commits:** 3d5237b (Aufgabe 1), bbfa69e (Aufgabe 2)

## Accomplishments

- `viewer.py`: Modul-Docstring, `<html lang="de">`, Titel, Überschrift, Untertitel, Karten, Kacheln (inklusive „Kosten pro Brief“), Serien, Tabellenköpfe, Tooltips, leere Zustände und die Ausgabe „geschrieben nach <pfad>“ sind deutsch. Datenlogik, Farben, Diagrammaufbau und Escape-Funktionen blieben unverändert.
- `tests/test_viewer.py`: zwei Tests, Aufbau wie `tests/test_offline.py` (`tmp_path`, `monkeypatch`).
- `README.md`: neu auf Deutsch in der Reihenfolge des Plans; Reiter und Lern-Dashboard nach `base.html`, `upload.html`, `_result.html`, `overview.html`, `learn.html` beschrieben; alle Befehle vorher mit `--help` geprüft; Abschnitt „Entwicklungsweise: GSD × Superpowers“ nach `.planning/PROJECT.md`.

## RED: test_viewer_page_is_german vor der Übersetzung

Kommando: `python -m pytest -q tests/test_viewer.py` (Testdatei neu, `viewer.py` noch englisch)

```
E       assert '<html lang="de">' in '<!DOCTYPE html>\n<html lang="en"><head>...
tests\test_viewer.py:17: AssertionError
FAILED tests/test_viewer.py::test_viewer_page_is_german - assert '<html lang=...
1 failed, 1 passed in 0.36s
```

Der zweite Test war erwartungsgemäß schon grün (er sichert vorhandenes Verhalten), siehe Mutationslauf.

## Mutationslauf: test_viewer_escapes_script_end_in_data

Wegwerfkopie aus `git archive HEAD` (plus `tests/test_viewer.py`), dort `json.dumps(runs).replace("</", "<\\/")` zu `json.dumps(runs)` verkürzt. Der Arbeitsbaum wurde nicht verändert, die Kopie danach gelöscht.

```
>       assert "<\\/script><script>alert(1)<\\/script>" in html
E       assert '<\\/script><script>alert(1)<\\/script>' in '<!DOCTYPE html>\n<html lang="en">...
tests\test_viewer.py:32: AssertionError
FAILED tests/test_viewer.py::test_viewer_page_is_german - assert '<html lang=...
FAILED tests/test_viewer.py::test_viewer_escapes_script_end_in_data - assert ...
2 failed in 0.56s
```

Der Escape-Test wird ohne das Ersetzen von `</` rot (der erste Fehlschlag in der Kopie kommt vom damals noch englischen HEAD). Mit dem echten Code: `2 passed`.

## Frisch ausgeführte `<automated>`-Kommandos (nach dem letzten Commit)

```
$ python -m pytest -q tests/test_viewer.py
..                                                                       [100%]
2 passed in 0.19s

$ grep -c 'lang="de"' viewer.py
1

$ test "$(grep -c 'BAföG' README.md)" -ge 1 && test "$(grep -c 'lotse.db' README.md)" -ge 1 \
  && test "$(grep -c 'pilot/residence' README.md)" -ge 1 && test "$(grep -c 'Kostenprotokoll' README.md)" -ge 1 \
  && test "$(grep -c 'Evaluationswerkzeug' README.md)" -ge 1 && echo README_OK
README_OK                      (exit 0; zusätzlich import_memory.py: 3, Lern-Dashboard: 3)

$ python -m pytest -q
143 passed in 36.51s           (Basis vor dem Plan: 141 passed)
```

Weitere Prüfungen: `node --check` auf dem aus `viewer.build` erzeugten Skript endete mit Rückgabewert 0; `grep -n "sk-ant" README.md` fand nichts.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Korrektheit der Doku] API-Schlüssel in der README**
- **Found during:** Aufgabe 2 (Lesen von `llm.py`, `config.example.yaml`)
- **Issue:** Der Plan nennt „config.yaml bzw. Umgebungsvariable“. Der Code liest den Schlüssel nur aus `ANTHROPIC_API_KEY` (`llm.py`, Anthropic-Client); `config.yaml` enthält nur Einstellungen.
- **Fix:** README beschreibt nur die Umgebungsvariable und `config.yaml` als optionale Einstellungsdatei, ohne Schlüsselwert (T-01-39).
- **Files modified:** README.md
- **Commit:** bbfa69e

**2. [Rule 2 - Vollständigkeit der Übersetzung] Kachel „Cost per letter“ und Dezimalkomma**
- **Found during:** Aufgabe 1
- **Issue:** Der Plan listet die Kachel „Kosten“ nicht, sie wäre englisch geblieben; Prozentwerte mit Punkt wirken in einer deutschen Seite fremd.
- **Fix:** „Kosten pro Brief“, „Tokens (Extraktion)“, „€/Brief“; `pct` und die Punktdifferenzen ersetzen `.` durch `,` (nur Darstellung).
- **Files modified:** viewer.py
- **Commit:** 3d5237b

**Total deviations:** 2 (beide klein, kein Eingriff in Datenlogik). **Impact:** keiner auf andere Pläne.

## Issues Encountered

- `viewer.py` und `sweep.py` wurden nicht gegen die echten Daten ausgeführt (Datensicherheit); die Seite wurde nur per `viewer.build(out=<Temp-Pfad>)` erzeugt und mit `node --check` auf Syntax geprüft. Der Durchlauf `python sweep.py` danach `python viewer.py` gehört zum `<human-check>` am Phasenende.
- README: `harnesses/` und `rules/` existieren im Arbeitsbaum nicht (entstehen erst bei der Reflexion) und stehen daher nicht im Projektaufbau.

## Known Stubs

Keine.

## Threat Flags

Keine neue Angriffsfläche. T-01-38 (Skript-Einbettung) ist durch `test_viewer_escapes_script_end_in_data` mit Mutationslauf gesichert, T-01-39 (Schlüssel in der README) durch Verweis auf die Umgebungsvariable ohne Wert.

## Next Phase Readiness

Plan 09 ist der letzte Plan von Phase 01. Offen am Phasenende: der `<human-check>` (README lesen, Schnellstart ausführen, nach `python sweep.py` und `python viewer.py` die deutsche Baseline im Lern-Dashboard ansehen) und die Phasenverifikation.

## Self-Check: PASSED

- `tests/test_viewer.py`, `viewer.py` und `README.md` vorhanden; Commits 3d5237b und bbfa69e sind Vorfahren von HEAD; `python -m pytest -q` ohne `failed`/`error`.
