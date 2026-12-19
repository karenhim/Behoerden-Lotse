---
phase: 01-fundament
plan: 03
subsystem: einwilligung
tags: [consent, privacy, corrections, atomic-transactions, cli, ics]
status: complete

requires:
  - phase: 01-fundament/01-02
    provides: core.Lotse, db.tx, Schema 001 mit CHECKs und Trigger, Fixtures lotse und web
provides:
  - tests/test_consent.py mit Matrix, Schema-Regeln, Byte-Test, Korrektur- und Rollback-Tests
  - Lotse.correct_letter, LEARN_REQUIRED_MESSAGE (nur mit Lern-Einwilligung, eine Transaktion, geschwärzter Wert)
  - Lotse.ics_for (Kalender bei Abruf aus gespeicherten Werten)
  - Lotse.pilot_stats (Korrekturquote aus der Datenbank, Schlüssel learn_consented neu)
  - correct.py als deutsches CLI über den Kern, pipeline.py ohne Dateien (--send/--store/--learn/--db)
  - Fixture letter_file, tests/test_core.py
affects: [01-04, 01-05, 01-07, 01-08]

actuals:
  tokens: 14000   # grob chars/4 über die geänderten Dateien (Schätzung)
  tasks: 3
  commits: 3

plan_head_before: 053be5ff9b2058c76ae77db9a40ddf8c1d96a65b
plan_head_after: 495952fbcc05c53e2bc165a382f8e88555cea247

tech-stack:
  added: []
  patterns:
    - "Einwilligung vor jedem Schreiben prüfen; Korrekturwerte werden vor dem Speichern geschwärzt"
    - "Sicherungstests werden per Mutation in einer Wegwerfkopie (git archive HEAD + Overlay) rot gesehen"

key-files:
  created:
    - tests/test_consent.py
    - tests/test_core.py
  modified:
    - core.py
    - correct.py
    - pipeline.py
    - analysis.py
    - ics.py
    - tests/conftest.py
    - tests/test_offline.py

key-decisions:
  - "Typisierte Korrekturwerte werden mit privacy.mask geschwärzt gespeichert (DATA-03)"
  - "Korrekturquote misst nur Briefe mit Lern-Einwilligung (Offene Frage 4)"
  - "Kalenderdatei nur für gespeicherte Briefe mit Frist (A11)"

requirements-completed: [DATA-01, DATA-02, DATA-03, FUND-02, FUND-04]
---

# Phase 01 Plan 03: Einwilligung durchgesetzt und belegt Summary

Einwilligung wird serverseitig durchgesetzt (Matrix aller 8 Kombinationen, Lernen nur mit Speichern, kein ungeschwärzter Text und kein Foto in der Datenbank), Korrekturen entstehen nur mit Lern-Einwilligung in genau einer Transaktion und ohne Gold-Schreiben, und es gibt keine Ergebnis- oder Kalenderdateien mehr.

## Umsetzung

- **Aufgabe 1** (a559972): `tests/test_consent.py` (8 Matrixfälle, D-23, drei Schema-Tests, Standard abgelehnt, Byte-Test mit und ohne Speichern, Foto-Marker), Fixture `letter_file`. Der Kern aus Plan 01-02 setzte alles schon um; es war keine Änderung an `core.py` nötig.
- **Aufgabe 2** (b13e2e7): `Lotse.correct_letter` und `LEARN_REQUIRED_MESSAGE`, deutsches `correct.py`-CLI, `test_correction_with_and_without_consent` umgeschrieben (Gold-Hash vorher gleich nachher).
- **Aufgabe 3** (495952f): `pipeline.process` und die Verzeichniskonstanten entfernt, deutsches `pipeline.py`-CLI und `format_card`, `Lotse.pilot_stats`, `Lotse.ics_for`, `analysis.pilot_stats(conn=None)` als dünner Aufruf, `ics._escape` mit CR-Normalisierung, UID `@behoerden-lotse`.

## Rote Läufe vor Grün (Superpowers TDD)

Aufgabe 2, vor `correct_letter` (`python -m pytest -q tests/test_consent.py tests/test_offline.py`):

```
FAILED tests/test_consent.py::test_correct_without_learn_consent_stores_nothing
FAILED tests/test_consent.py::test_correct_with_consent_stores_one_row - Attr...
FAILED tests/test_consent.py::test_correction_value_is_masked - AttributeErro...
FAILED tests/test_consent.py::test_correct_unknown_letter_raises_not_found - ...
FAILED tests/test_consent.py::test_correct_rejects_unknown_field - AttributeE...
FAILED tests/test_consent.py::test_failed_save_is_rolled_back - AttributeErro...
FAILED tests/test_consent.py::test_correct_cli_uses_stored_consent - TypeErro...
FAILED tests/test_offline.py::test_correction_with_and_without_consent - Attr...
8 failed, 32 passed in 5.45s
```

Aufgabe 2, `correct_letter` zuerst ohne `privacy.mask` (roter Lauf vor dem Einbau der Schwärzung):

```
>           assert "[NAME]" in value and "[IBAN]" in value
E           AssertionError: assert ('[NAME]' in 'Herrn J...rgen M...ller, IBAN DE12 1001 0010 0123 4567 89')
FAILED tests/test_consent.py::test_correction_value_is_masked - AssertionErro...
1 failed, 39 passed in 5.65s
```

Aufgabe 3, vor der Umsetzung (`python -m pytest -q tests/test_core.py tests/test_offline.py`):

```
FAILED tests/test_core.py::test_file_paths_removed - AssertionError: assert n...
FAILED tests/test_core.py::test_pipeline_cli_requires_send - TypeError: main(...
FAILED tests/test_core.py::test_pilot_stats_from_db - AttributeError: 'Lotse'...
FAILED tests/test_core.py::test_ics_for_stored_letter - AttributeError: 'Lots...
FAILED tests/test_offline.py::test_ics_no_injection - assert not True
5 failed, 17 passed in 4.88s
```

## Mutationsläufe für sofort grüne Tests

Alle Mutationen liefen in einer Wegwerfkopie (`git archive HEAD` plus Overlay der eigenen Dateien, Kopie vorher ohne Mutation grün), nie im Arbeitsbaum. Danach: `git status --porcelain -- migrations db.py` leer.

Aufgabe 1 (`tests/test_consent.py`, Basislauf der Kopie je 16 passed):

| Mutation | Roter Lauf |
|---|---|
| `normalize_consent`: `learn = bool(learn)` (ohne `store`) | `2 failed, 14 passed` (`test_consent_matrix[1-0-1]`, `test_learn_without_store_is_forced_off`, IntegrityError) |
| `if not send:` zu `if False:` | `5 failed, 11 passed` (`test_consent_matrix[0-*-*]` DID NOT RAISE, `test_missing_consent_defaults_to_refused`) |
| Standard `send=False` zu `send=True` | `1 failed, 15 passed` (`test_missing_consent_defaults_to_refused`) |
| `keep = True` (Text auch ohne Speichern) | `4 failed, 12 passed` (`test_consent_matrix[1-0-0]`, `[1-0-1]`, `test_learn_without_store_is_forced_off`, `test_no_unmasked_text_in_db_bytes[False]`) |
| Foto-Bytes an `masked_text` gehängt | `2 failed, 14 passed` (`test_no_unmasked_text_in_db_bytes[True]`, `test_photo_bytes_never_stored`) |
| `privacy.mask` als Identität | `1 failed, 15 passed` (`test_no_unmasked_text_in_db_bytes[True]`) |
| Schema: CHECK `consent_learn = 0 OR consent_store = 1` entfernt | `1 failed, 15 passed` (`test_schema_rejects_learn_without_store`) |
| Schema: CHECK Inhalte-NULL-ohne-store entfernt | `1 failed, 15 passed` (`test_schema_rejects_text_without_store`) |
| Schema: `CHECK (consent_send = 1)` aufgeweicht | `1 failed, 15 passed` (`test_schema_rejects_letter_without_send`) |

Hinweis: der erste Versuch der Schema-Mutation „Inhalte ohne store“ scheiterte an einem fehlerhaften Regex (Kopie blieb unverändert, Lauf `16 passed`); die Mutation wurde mit korrigiertem Muster und einer `assert s2 != s`-Absicherung wiederholt (Tabelle oben).

Aufgabe 2:

| Mutation | Roter Lauf |
|---|---|
| `db.tx` ohne `ROLLBACK` im Fehlerzweig (nur Kopie, `db.py` gehört nicht zu diesem Plan) | `2 failed` (`test_failed_letter_save_is_rolled_back`, `test_failed_save_is_rolled_back`) |
| `start_letter` verschluckt `sqlite3.Error` (`contextlib.suppress` um `db.tx`) | `1 failed` (`test_failed_letter_save_is_rolled_back`: Failed: DID NOT RAISE) |
| `privacy.mask` im `correct_letter` entfernt | `1 failed` (`test_correction_value_is_masked`) |
| Lern-Prüfung in `correct_letter` entfernt | `3 failed, 22 passed` (`test_correct_without_learn_consent_stores_nothing`, `test_correct_cli_uses_stored_consent`, `test_correction_with_and_without_consent`) |

Aufgabe 3 (Basislauf der Kopie je grün):

| Mutation | Roter Lauf |
|---|---|
| `start_letter` schreibt `ergebnis.json` neben den Brief | `test_no_result_files_written` failed |
| `start_letter` schreibt `data/results/x.json` | `test_no_result_files_written` failed |
| `start_letter` hängt an `gold/letters.jsonl` an | `test_no_result_files_written` failed |
| `RESULTS_DIR` und `process` wieder in `pipeline.py` | `test_file_paths_removed` failed |
| `analysis.py` enthält `FROM letter` | `test_pilot_stats_from_db` failed |
| `_escape` ohne CR-Normalisierung | `test_ics_no_injection` failed (`assert not True`) |

## Verifikation (frisch ausgeführt, verification-before-completion)

```
$ python -m pytest -q tests/test_consent.py
24 passed in 3.87s
$ python -m pytest -q tests/test_consent.py tests/test_offline.py::test_correction_with_and_without_consent
25 passed in 4.02s
$ python -m pytest -q tests/test_core.py tests/test_offline.py
22 passed in 4.39s
$ python -m pytest -q -x tests/test_consent.py tests/test_core.py
29 passed in 4.16s
$ python -m pytest -q
54 passed in 6.82s
```

Akzeptanzkriterien: `grep -c "def process" pipeline.py` = 0, `grep -c "def correct_letter" core.py` = 1, `grep -c "def apply_correction" correct.py` = 0, `grep -c "write_text" correct.py` = 0, `grep -c "def ics_for" core.py` = 1, `grep -c "def pilot_stats" core.py` = 1, `grep -c learn_consented core.py` = 3, `grep -c "@behoerden-lotse" ics.py` = 1, `grep -c "Jürgen Müller" tests/test_consent.py` = 2, `grep -c "wal_checkpoint(TRUNCATE)" tests/test_consent.py` = 1. `python pipeline.py gold/samples/finanzamt_01.txt` (ohne `--send`) gibt „Ohne Senden kann der Lotse den Brief nicht lesen. Mit --send senden.“ aus. Basislauf zu Beginn: 24 passed; jetzt 54 passed.

## Deviations from Plan

None - plan executed as written. Kleine Abweichungen ohne Regelcharakter: Der Byte-Test ist über `store` parametrisiert (zwei statt ein Testfall), daher meldet `tests/test_consent.py` 24 statt der Mindestzahl 15 Tests (8 Matrix + 8 Einzeltests + 8 Korrektur-/Rollback-Tests). `test_failed_letter_save_is_rolled_back` Teil (b) zählt nach (a) genau eine Zeile (die Zeile aus dem erfolgreichen Speichern nach `DROP TRIGGER`).

## Known Stubs

Keine.

## Threat Flags

Keine neue Angriffsfläche über den Plan hinaus. Das CLI `pipeline.py` verweist in der Ergebniskarte auf `http://localhost:8000/ics/<id>`; die zugehörige Route kommt in einem späteren Plan (bis dahin ein Hinweis, kein Endpunkt).

## Self-Check: PASSED

- `tests/test_consent.py`, `tests/test_core.py`, `correct.py`, `core.py` vorhanden.
- Commits a559972, b13e2e7, 495952f liegen auf `main` (`git merge-base --is-ancestor`).
