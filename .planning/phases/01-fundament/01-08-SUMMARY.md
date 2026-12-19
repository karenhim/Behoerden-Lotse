---
phase: 01-fundament
plan: 08
subsystem: testing
tags: [architecture-tests, ast, sqlite-transactions, jinja2-autoescape, mutation-testing]

requires:
  - phase: 01-fundament
    provides: "Plan 01-02: core.Lotse, db.tx, app.ENV, Fixtures lotse/web; Plan 01-03: Korrekturquote im Kern; Plan 01-05: app.py mit statischen Dateien"
provides:
  - "tests/test_architecture.py: zehn Wächter für Routenschicht, Transaktionsregel, Briefdaten nur über den Kern, Bindung, Brieftypen, Escaping, Kern ohne Server, Transaktionsgrenzen"
  - "Hilfsfunktionen tx_violations(source, name) und letter_sql_violations(source, name), jeweils mit Selbsttest gegen Leerlauf"
affects: [01-04, 01-06]

actuals:
  tokens: 2100
  tasks: 2
  commits: 2
plan_head_before: 25086503a190736faf8f4e557b6f23e8fe54b3cb
plan_head_after: d4bb08ab123f5263bd7d118b0d9553ace0b9cc93
commits: 2

tech-stack:
  added: []
  patterns:
    - "ast-Wächter über sorted(ROOT.glob('*.py')) ohne feste Ausnahmeliste: neue Wurzelmodule werden automatisch geprüft"
    - "Jeder Detektor hat einen Selbsttest mit positiven und harmlosen synthetischen Quelltexten (kein leerlaufender Wächter)"
    - "Mutationsläufe nur in einer Wegwerfkopie aus git archive HEAD, nie im Arbeitsbaum"

key-files:
  created:
    - tests/test_architecture.py
  modified: []

key-decisions:
  - "Ausnahmen sind zwei Konstanten (TX_OWNERS = core.py, db.py; LETTER_DATA_LAYER = core.py, db.py, memory.py), keine Einzelfall-Liste"
  - "Der Transaktions-Detektor meldet jeden Aufruf eines Attributs tx auf dem Namen db sowie .commit/.rollback/.executescript und reine Transaktionsanweisungen als Zeichenkette; BEGIN:VCALENDAR bleibt unbeanstandet"
  - "Der Docstring-Ausschluss im Briefdaten-Wächter erfolgt über die ast-Knoten-ID der ersten Anweisung von Modul, Funktion und Klasse"

patterns-established:
  - "Architekturregeln als ast-Tests mit Selbsttest in tests/test_architecture.py; weitere Regeln werden dort ergänzt"

requirements-completed: [FUND-07, FUND-04, FUND-05]

duration: 14min
completed: 2026-12-19
status: complete
---

# Phase 01 Plan 08: Architekturwächter Summary

**Zehn Architekturtests (ast + Regex, Verhalten mit FakeLLM), die Transaktionen nur im Kern, Briefdaten-SQL nur in core/db/memory, app.py ohne Fachlogik, Bindung an 127.0.0.1, Jinja2-Escaping und Modellaufrufe außerhalb von Transaktionen absichern; jeder Wächter ist durch einen Mutationslauf als rotfähig belegt.**

## Performance

- **Duration:** 14 min
- **Tasks:** 2
- **Files modified:** 1 (nur `tests/test_architecture.py`)
- **Commits:** b6581dc (Aufgabe 1), d4bb08a (Aufgabe 2)

## Accomplishments

- Aufgabe 1: sieben statische Wächter. Der Bestand ist sauber: kein echter Verstoß, keine Ausnahme eingetragen.
- Aufgabe 2: drei Verhaltenswächter (Kern ohne `app`, Kern und Web liefern dieselben Spalten, kein Modellaufruf in einer Transaktion).
- Beide Selbsttests wurden vor der Implementierung rot gesehen (siehe unten).
- Im Arbeitsbaum wurde außer der Testdatei nichts geändert; beide Commits enthalten genau `tests/test_architecture.py`.

## RED: Selbsttests ohne Hilfsfunktionen

Kommando: `python -m pytest -q tests/test_architecture.py` (Datei nur mit den zwei Selbsttests, Hilfsfunktionen fehlten)

```
E       NameError: name 'tx_violations' is not defined
E       NameError: name 'letter_sql_violations' is not defined
FAILED tests/test_architecture.py::test_tx_detector_self_check - NameError: n...
FAILED tests/test_architecture.py::test_letter_data_only_through_core - NameE...
2 failed in 0.22s
```

Danach (Hilfsfunktionen und fünf weitere Tests): `7 passed in 0.32s`.

## Mutationsläufe (Wegwerfkopie aus `git archive HEAD`, je Kopie frisch, danach gelöscht)

| Test | Mutation (nur in der Kopie) | Ohne Mutation | Mit Mutation |
|---|---|---|---|
| test_app_has_no_sql_and_no_domain_imports | `import sqlite3` in app.py | 1 passed | `AssertionError: assert {'sqlite3'} == set()`, 1 failed |
| test_only_core_opens_write_transactions | `self.db.commit()` am Ende von `Memory.add` | 1 passed | `Left contains one more item: 'memory.py:37: Aufruf .commit()'`, 1 failed |
| test_letter_data_only_through_core | Funktion mit `conn.execute("SELECT id FROM letter")` in analysis.py | 1 passed | `Left contains one more item: 'analysis.py:134: SQL auf letter/corrections'`, 1 failed |
| test_server_binds_localhost | Bindung in app.py auf `0.0.0.0` | 1 passed | `FAILED ... test_server_binds_localhost - assert 'HTTP...`, 1 failed |
| test_letter_types_unchanged | `"bafoeg"` an `LETTER_TYPES` angehängt | 1 passed | `Left contains one more item: 'bafoeg'`, 1 failed |
| test_jinja_autoescape_contexts | `autoescape=False` in `app.ENV` | 1 passed | `assert '&lt;script&gt;' in '<p><script>alert(1)</script></p><a title="" onmouseover="x">z</a>'`, 1 failed |
| test_core_runs_without_server | `import app` am Anfang von core.py | 1 passed | `AssertionError: assert 'True' == 'False'`, 1 failed |
| test_core_matches_web | `store=flag("store")` durch `store=False` in app.py (siehe Abweichung 1) | 1 passed | `assert [('{"sender":...Two. Three.')] == [(None, None, None, None)]`, 1 failed |
| test_model_never_called_inside_transaction | `pipeline.analyze` in den Block `with db.tx(self.conn):` verschoben | 1 passed | `AssertionError: Modellaufruf innerhalb einer Transaktion` (`in_transaction` war wahr), 1 failed |

## Frisch ausgeführte `<automated>`-Kommandos (nach dem letzten Commit)

```
$ python -m pytest -q tests/test_architecture.py
..........                                                               [100%]
10 passed in 1.24s

$ python -m pytest -q tests/test_architecture.py::test_model_never_called_inside_transaction
.                                                                        [100%]
1 passed in 0.11s

$ python -m pytest -q
80 passed in 12.59s        (Basis vor dem Plan: 70 passed)

$ python -m pytest -q tests/test_architecture.py::test_only_core_opens_write_transactions tests/test_architecture.py::test_tx_detector_self_check tests/test_architecture.py::test_letter_data_only_through_core
3 passed in 0.14s          (nach Aufgabe 1)

$ grep -c "def tx_violations" / "def letter_sql_violations" / "VCALENDAR" / "in_transaction" tests/test_architecture.py
1 / 1 / 1 / 1

$ test "$(git show --name-only --format= HEAD)" = "tests/test_architecture.py"
exit 0 nach beiden Commits (b6581dc, d4bb08a)
```

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Test design] Mutation für test_core_matches_web ersetzt**
- **Found during:** Aufgabe 2, Mutationslauf
- **Issue:** Die im Plan vorgeschlagene Mutation (`lang="en"` fest in `app.py`) ließ den Test grün (`1 passed in 0.79s`), weil `FakeLLM` die Erklärung unabhängig von `lang` liefert (`"One. Two. Three."`). Der Plan nahm an, `explanation_text` ändere sich.
- **Fix:** Mutation ersetzt durch `store=flag("store")` -> `store=False` in `app.py`: der Webweg speichert dann keine Inhalte, die verglichenen Spalten sind NULL und der Test wird rot (siehe Tabelle). Der Test selbst blieb unverändert; es wurde nichts abgeschwächt.
- **Files modified:** keine (nur Wegwerfkopie)
- **Commit:** d4bb08a (Test)

**Total deviations:** 1 (Mutationswahl, kein Produktionscode). **Impact:** keiner auf den Bestand; als Hinweis bleibt: der Wächter erkennt eine abweichende Sprache zwischen Web und Kern mit `FakeLLM` nicht, weil der Fake die Sprache nicht auswertet.

## Issues Encountered

- Während der Ausführung war `web/static/app.css` im Arbeitsbaum als geändert sichtbar (Arbeit eines anderen Plans der Welle); sie wurde nicht angefasst und nicht committet.

## Known Stubs

Keine.

## Threat Flags

Keine neue Angriffsfläche; der Plan fügt nur Tests hinzu und mildert T-01-33 bis T-01-37, T-01-40, T-01-41.

## Next Phase Readiness

Die Wächter stehen. Plan 01-04 (`import_memory.py`) und 01-06 (Kostenprotokoll) werden automatisch geprüft: ein eigenes `db.tx`, `.commit()` oder SQL auf `letter`/`corrections` dort lässt `test_only_core_opens_write_transactions` bzw. `test_letter_data_only_through_core` rot werden.

## Self-Check: PASSED

- `tests/test_architecture.py` vorhanden; Commits b6581dc und d4bb08a sind Vorfahren von HEAD; beide enthalten genau diese Datei; `python -m pytest -q` ohne `failed`/`error`.
