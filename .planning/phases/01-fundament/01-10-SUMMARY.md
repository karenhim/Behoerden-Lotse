---
phase: 01-fundament
plan: 10
subsystem: web-static
tags: [security, path-traversal, unc, windows, cr-01, gap-closure]
status: complete

requires:
  - phase: 01-fundament
    provides: "Plan 01-05: Handler._static mit is_relative_to-Prüfung und STATIC_TYPES; Fixture web in tests/conftest.py"
provides:
  - "Handler._static lehnt leere Pfade, führenden /, Doppelpunkt und Segmente . und .. vor jedem Dateisystemzugriff mit 404 ab (CR-01)"
  - "tests/test_design.py: Rekorder _record_fs_calls, test_static_recorder_sees_inside_calls, test_static_rejects_before_filesystem_access (10 Fälle)"
affects: []

actuals:
  tokens: 1050
  tasks: 2
  commits: 2
plan_head_before: fdb8db35de41bb07970753517f2faf86e257b753
plan_head_after: cc1c223c5370e844a7b7914fe0fb158b0d0dd869
commits: 2

tech-stack:
  added: []
  patterns:
    - "Pfadprüfung rein lexikalisch auf Segmenten vor jedem Path.resolve(); Enthaltenseins-Prüfung bleibt als zweite Linie"
    - "Test-Rekorder ersetzt pathlib.Path.resolve/stat/is_file/read_bytes per monkeypatch.context() um genau eine Anfrage und blockiert Außenpfade, bevor die Originalmethode läuft"

key-files:
  created: []
  modified:
    - app.py
    - tests/test_design.py

key-decisions:
  - "Abgelehnte /static-Pfade dürfen gar keinen Dateisystemaufruf auslösen (strenger als nur keiner außerhalb von STATIC); gilt so auch unter Linux"
  - "/static/./app.css liefert jetzt 404 statt 200 (Fix-Skizze aus 01-REVIEW.md); keine Vorlage verweist auf ./-Pfade"

metrics:
  duration: 4min
  started: 2026-12-19T12:28:13Z
  completed: 2026-12-19T12:32:11Z
---

# Phase 01 Plan 10: CR-01 – sichere Segmentprüfung für /static Summary

`Handler._static` prüft den Pfad jetzt Segment für Segment, bevor irgendein Dateisystemzugriff passiert: UNC- (`//host/share`), absolute, Laufwerks- und Datenstrom-Pfade (`:`), leere Pfade sowie `.`/`..`-Segmente enden sofort mit 404. Damit baut `resolve()` unter Windows keine SMB-Verbindung zu einem fremden Rechner mehr auf. Gültige Dateien werden weiter ausgeliefert. Ein Test-Rekorder belegt, dass bei abgelehnten Pfaden kein einziger Dateisystemaufruf erfolgt.

## Aufgaben

| Aufgabe | Name | Commit | Dateien |
|---|---|---|---|
| 1 (Tracer) | UNC- und absolute Pfade vor `resolve()` ablehnen | fef7e53 | app.py, tests/test_design.py |
| 2 | Segmentprüfung vollständig: Laufwerk, `:`, `.`/`..`, leerer Pfad | cc1c223 | app.py, tests/test_design.py |

## Änderungen

- `app.py`, `Handler._static`: `parts = [p for p in rel.split("/") if p]`; eine einzige Abweisung vor dem `try`-Block bei `not parts`, `rel.startswith("/")`, `":" in rel` oder einem Segment in `(".", "..")`. Das Ziel wird aus `STATIC / Path(*parts)` gebildet, statt aus `STATIC` und dem rohen Rest. `is_relative_to(STATIC.resolve())`, `STATIC_TYPES`, `is_file()` und `except (OSError, ValueError)` bleiben unverändert stehen. Der Docstring ist um einen englischen Satz zu CR-01 ergänzt.
- `tests/test_design.py`: Importe `os` und `pathlib`; Hilfsfunktion `_record_fs_calls(m)`; Kontrolltest `test_static_recorder_sees_inside_calls`; parametrisierter Test `test_static_rejects_before_filesystem_access` mit 10 Fällen. `test_static_traversal_is_blocked` ist unverändert.

## TDD-Belege (Rot vor Grün)

### Aufgabe 1: Rot

`python -m pytest -q tests/test_design.py -k "before_filesystem_access or recorder_sees_inside_calls"` (vor der Änderung in `app.py`):

```
E       AssertionError: [('resolve', '\\\\host\\share\\x.css', False)]
...
E         Left contains one more item: ('resolve', '\\\\host\\share\\x.css', False)
  "GET /static/%5c%5chost%5cshare%5cx.css HTTP/1.1" 404 -
...
E       AssertionError: [('resolve', 'C:\\x.css', False)]
  "GET /static//x.css HTTP/1.1" 404 -
FAILED tests/test_design.py::test_static_rejects_before_filesystem_access[/static///host/share/x.css]
FAILED tests/test_design.py::test_static_rejects_before_filesystem_access[/static/%5c%5chost%5cshare%5cx.css]
FAILED tests/test_design.py::test_static_rejects_before_filesystem_access[/static//x.css]
3 failed, 1 passed, 16 deselected in 2.99s
```

Der Kontrolltest lief schon vorher grün: Der Rekorder sieht die Aufrufe aus dem Server-Thread. Die UNC-Fälle zeichneten vor der Änderung `resolve` auf `\\host\share\x.css` auf. Die Hülle des Rekorders hat diesen Aufruf blockiert, deshalb gab es keinen echten SMB-Zugriff.

### Aufgabe 1: Grün

```
$ python -m pytest -q tests/test_design.py -k "before_filesystem_access or recorder_sees_inside_calls"
4 passed, 16 deselected in 2.68s
$ python -m pytest -q tests/test_design.py
20 passed in 8.35s
$ python -m pytest -q "tests/test_design.py::test_static_traversal_is_blocked"
4 passed in 2.49s
```

Tracer-Prüfung: Die `<verify>`-Kommandos wurden nach dem Commit-Stand erneut ausgeführt (siehe oben); erst danach kam die Erweiterung in Aufgabe 2.

### Aufgabe 2: Rot

`python -m pytest -q tests/test_design.py -k before_filesystem_access` (sieben neue Fälle, `app.py` noch auf dem Stand nach Aufgabe 1):

```
E       AssertionError: [('resolve', 'C:\\Users\\karen\\.vscode\\BriefBuddy\\web\\static\\Windows\\win.ini', True), ('resolve', 'C:\\Users\\karen\\.vscode\\BriefBuddy\\web\\static', True)]
E       AssertionError: (200, [('resolve', '...\\web\\static\\app.css', True), ('resolve', '...\\web\\static\\app.css', True), ('read_bytes', '...\\web\\static\\app.css', True)])
E       assert 200 == 404
E       AssertionError: [('resolve', '...\\web\\static', True), ('resolve', '...\\web\\static', True)]
E       AssertionError: [('resolve', '...\\web\\static\\..\\app.py', False)]
E       AssertionError: [('resolve', '...\\web\\static\\..\\app.py', False)]
E       AssertionError: [('resolve', '...\\web\\static\\fonts\\..\\..\\app.py', False)]
E       AssertionError: [('resolve', '...\\web\\static\\..\\app.py', False)]
FAILED tests/test_design.py::test_static_rejects_before_filesystem_access[/static/C:/Windows/win.ini]
FAILED tests/test_design.py::test_static_rejects_before_filesystem_access[/static/./app.css]
FAILED tests/test_design.py::test_static_rejects_before_filesystem_access[/static/]
FAILED tests/test_design.py::test_static_rejects_before_filesystem_access[/static/../app.py]
FAILED tests/test_design.py::test_static_rejects_before_filesystem_access[/static/%2e%2e/app.py]
FAILED tests/test_design.py::test_static_rejects_before_filesystem_access[/static/fonts/../../app.py]
FAILED tests/test_design.py::test_static_rejects_before_filesystem_access[/static/..%5capp.py]
7 failed, 3 passed, 17 deselected in 5.83s
```

`/static/./app.css` lieferte 200. `C:/Windows/win.ini` wurde nach Aufgabe 1 über `Path("C:", "Windows", "win.ini")` zu einem laufwerksrelativen Pfad und landete innerhalb von STATIC; trotzdem gab es einen `resolve`-Aufruf. Genau das schließt die `:`-Bedingung.

### Aufgabe 2: Grün

```
$ python -m pytest -q tests/test_design.py -k before_filesystem_access
10 passed, 17 deselected in 5.80s
$ python -m pytest -q "tests/test_design.py::test_static_traversal_is_blocked"
4 passed in 2.54s
$ python -m pytest -q tests/test_design.py
27 passed in 12.00s
$ python -m pytest -q
154 passed in 45.93s
```

Nach dem Commit cc1c223 noch einmal frisch: `python -m pytest -q` → `154 passed in 44.93s`, Exit-Code 0 (vorher 143 passed).

### Akzeptanz-Greps

| Prüfung | Ergebnis | Erwartung |
|---|---|---|
| `grep -c "host/share/x.css" tests/test_design.py` | 1 | ≥ 1 |
| `grep -c '"/static//x.css"' tests/test_design.py` | 1 | ≥ 1 |
| `grep -c "_record_fs_calls" tests/test_design.py` | 3 | ≥ 2 |
| `grep -v '^\s*#' app.py \| grep -c 'startswith("/")'` | 1 | ≥ 1 |
| `grep -c "C:/Windows/win.ini" tests/test_design.py` | 1 | ≥ 1 |
| `grep -c "STATIC / rel" app.py` | 0 | = 0 |
| `grep -v '^\s*#' app.py \| grep -c 'Path(\*parts)'` | 1 | ≥ 1 |
| `grep -v '^\s*#' app.py \| grep -c 'is_relative_to'` | 2 | ≥ 1 |

## Deviations from Plan

None - plan executed exactly as written.

## Threat Model

- T-01-42 (UNC/absolut): umgesetzt. Abweisung bei führendem `/` und bei `:` vor jedem Dateisystemzugriff; der Rekorder-Test belegt null Aufrufe.
- T-01-43 (Traversal): umgesetzt. Segmentprüfung auf `.`/`..` nach Umwandlung von `\` in `/`; `is_relative_to` bleibt als zweite Linie.
- T-01-44 (Gerätenamen): wie geplant akzeptiert, nicht geändert.

Keine neue Angriffsfläche über das Bedrohungsmodell hinaus.

## Known Stubs

Keine.

## Self-Check: PASSED

- FOUND: app.py, tests/test_design.py (geändert)
- FOUND: fef7e53, cc1c223 (Vorfahren von HEAD)
