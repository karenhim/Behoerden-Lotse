---
phase: 01-fundament
plan: 04
subsystem: database
tags: [sqlite, migrations, import, usage-log, core, tdd, mutation-testing]
status: complete

requires:
  - phase: 01-fundament
    provides: "Plan 01-02: db.py, 001_init.sql, core.Lotse; Plan 01-03: Korrektur über den Kern; Plan 01-08: Architekturwächter"
provides:
  - "tests/test_db.py: neun Tests für Migration (idempotent, atomar inkl. user_version), Pragmas, db.tx, Cascade, Trigger, Pfadauflösung zur Aufrufzeit"
  - "core.Lotse.import_legacy(source_path, dry_run=False): Altbestand als origin='legacy', eine Transaktion, Quelle nur mode=ro"
  - "import_memory.py: dünnes CLI (--source, --target, --dry-run)"
  - "core.record_usage, Lotse.record_usage, _insert_usage; llm.usage_record, store_usage, LLM(on_usage=...)"
  - "analysis.weekly_cost(conn=None, now=None) und budget_warning(conn=None) aus der Tabelle usage"
affects: [01-06, 01-07, 01-09]

actuals:
  tokens: 7900
  tasks: 3
  commits: 3
plan_head_before: 6e8faac28cee7b34074439c5d87eab64c0020061
plan_head_after: 10ff193744620e7f8ebbc57f1394c26c7d3c3179
commits: 3

tech-stack:
  added: []
  patterns:
    - "Kostenzeile in eigener kurzer Transaktion nach der Modellantwort; Brief-Speichern danach scheitert getrennt (D-28)"
    - "LLM bekommt von core.Lotse einen Schreib-Callback (on_usage); ohne Kern greift der Standard store_usage -> core.record_usage"
    - "Import: executemany mit ON CONFLICT(source_id, field) DO NOTHING in genau einer db.tx; inserted aus Zeilenzahl vorher/nachher"

key-files:
  created:
    - tests/test_db.py
    - tests/test_import.py
    - tests/test_usage.py
    - import_memory.py
  modified:
    - core.py
    - llm.py
    - analysis.py
    - seed_memory.py
    - tests/conftest.py
    - README.md

key-decisions:
  - "Echter Import auf data/ nicht ausgeführt (Datensicherheitsregel des Auftrags: dort nur --dry-run); die Idempotenz auf dem echten Bestand wurde an einer Kopie von data/memory.db unter tmp belegt"
  - "Der Trockenlauf zählt (source_id, field)-Paare, die noch nicht in corrections stehen; Zeilen mit source_id NULL zählen immer als neu, weil der eindeutige Index NULLs nicht gleichsetzt"
  - "Eine Quelle ohne Tabelle corrections ergibt CoreError mit klarer Meldung statt rohem sqlite3-Fehler"
  - "README-Zeile zum Kostenprotokoll auf die Tabelle usage umgestellt (Doku-Konsistenz)"

patterns-established:
  - "Mutationsläufe: jeder sofort grüne Sicherungstest wurde durch gezielte Mutation rot gesehen, Mutation danach zurückgenommen"

requirements-completed: [FUND-03, FUND-04, FUND-02]

duration: 17min
completed: 2026-12-19
---

# Phase 1 Plan 04: Datenbankschicht abgesichert, Altbestand importierbar, Kostenprotokoll in lotse.db Summary

**Migrationen und Transaktionen mit Rollback-Tests belegt, `Lotse.import_legacy` als idempotenter, atomarer Kernimport mit dünnem CLI, und `llm.py` schreibt keine Datei mehr: jede Modellanfrage ist eine Zeile in `usage` von `data/lotse.db`.**

## Ergebnis

- Aufgabe 1 (`1bd8d34`): `tests/test_db.py` mit 9 Tests. `db.py` blieb unverändert, es gab keinen Fehlerfund.
- Aufgabe 2 (`fc043f8`): `import_legacy` im Kern, `import_memory.py`, `seed_memory.py` markiert seine Korrekturen als `legacy`, `tests/test_import.py` mit 8 Tests.
- Aufgabe 3 (`10ff193`): Kostenprotokoll in der Datenbank, `analysis.weekly_cost` aus `usage`, `tests/test_usage.py` mit 7 Tests, Fixture `isolated` leitet `db.DB_PATH` um.

## Offener Punkt: echter Import auf data/ nicht ausgeführt

Der Auftrag verbot auf `data/` jeden schreibenden Lauf (nur `--dry-run`). Deshalb ist der einmalige echte Import (D-10) **noch zu tun**. Folge: das zweite `<automated>`-Kommando von Aufgabe 2 (`... --dry-run` mit `grep '"inserted": 0'`) schlägt derzeit absichtlich fehl, weil der Bestand noch nicht importiert ist:

```
$ python import_memory.py --source data/memory.db --target data/lotse.db --dry-run
{"read": 11, "inserted": 11, "skipped": 0, "dry_run": true}
grep exit=1
```

Zu tun (einmalig, vom Nutzer oder nach Freigabe): `python import_memory.py`, danach muss `python import_memory.py --dry-run` `"inserted": 0` melden. Die Quelle `data/memory.db` hat vorher und nachher den SHA-256 `bb29ddb8...6798e44` (unverändert, mehrfach geprüft).

Die drei Importausgaben, an einer **Kopie** der echten `data/memory.db` mit Ziel unter tmp (gleicher Code, gleicher Bestand: 11 Zeilen aus 8 Briefen):

```
$ python import_memory.py --source <tmp>/memory_copy.db --target <tmp>/probe.db --dry-run
{"read": 11, "inserted": 11, "skipped": 0, "dry_run": true}
$ python import_memory.py --source <tmp>/memory_copy.db --target <tmp>/probe.db
{"read": 11, "inserted": 11, "skipped": 0, "dry_run": false}
$ python import_memory.py --source <tmp>/memory_copy.db --target <tmp>/probe.db --dry-run
{"read": 11, "inserted": 0, "skipped": 11, "dry_run": true}
$ python import_memory.py --source <tmp>/memory_copy.db --target <tmp>/probe.db      # zweiter echter Lauf
{"read": 11, "inserted": 0, "skipped": 11, "dry_run": false}
```

Zielinhalt danach: `[('legacy', 11, 0 mit letter_id, 8 verschiedene source_id, created_at 2026-12-08T11:12:47 bis 2026-12-08T11:23:04)]`.

## Rote Läufe vor Grün

Aufgabe 1: `db.py` existierte schon, die Tests waren sofort grün; stattdessen Mutationsläufe (unten).

Aufgabe 2 (Rot): `tests/test_import.py` vor der Umsetzung:
```
ModuleNotFoundError: No module named 'import_memory'    -> 1 error during collection
```
Nach Umsetzung von `core.import_legacy` und `import_memory.py` blieb genau ein Test rot, aus dem erwarteten Grund (seed_memory setzte noch kein `origin='legacy'`):
```
FAILED tests/test_import.py::test_seed_memory_marks_corrections_as_legacy
AssertionError: assert ['user'] == ['legacy']        -> 1 failed, 7 passed
```
Danach `origin="legacy"` in `seed_memory.seed`: 8 passed.

Aufgabe 3 (Rot): `tests/test_usage.py` vor der Umsetzung: `7 failed in 2.50s`, u. a.
```
test_usage_row_per_model_call:            assert [] == ['extraction', 'explainer']    (usage blieb leer)
test_letter_run_writes_no_jsonl:          Schnappschuss ungleich (usage.jsonl unter tmp_path angelegt)
test_default_sink_goes_through_core:      assert [] == ['judge']
test_usage_file_path_removed:             assert 'USAGE_PATH' not in ['USAGE_PATH', ...]
test_weekly_cost_from_db:                 AttributeError: 'Lotse' object has no attribute 'record_usage'
test_failed_letter_save_is_rolled_back_usage_remains: assert [] == ['extraction', 'explainer']
test_no_jsonl_path_outside_evaluation_tool: Fundstelle in llm.py (Pfadkonstante)
```
Nach Umsetzung: `7 passed`. Das echte `data/usage.jsonl` blieb unberührt (18003 Bytes vom 08.12.).

## Mutationsläufe (Aufgabe 1 und 2, Mutation nach dem Lauf zurückgenommen)

| Mutation | Test | Ergebnis |
|---|---|---|
| `db.migrate`: `ROLLBACK` entfernt | test_failed_migration_rolls_back_including_user_version | 1 failed |
| `PRAGMA foreign_keys=ON` entfernt | test_pragmas_on_fresh_connection | 1 failed |
| `PRAGMA busy_timeout=5000` entfernt | test_pragmas_on_fresh_connection | 1 passed (Mutant gleichwertig: `sqlite3.connect` setzt den Standard 5.0 s selbst) |
| `PRAGMA busy_timeout=1000` statt 5000 | test_pragmas_on_fresh_connection | 1 failed (`assert 1000 == 5000`) |
| `PRAGMA journal_mode=WAL` entfernt | test_pragmas_on_fresh_connection | 1 failed |
| `db.tx`: `COMMIT` statt `ROLLBACK` im Fehlerfall | test_tx_rolls_back_on_error | 1 failed |
| `db.tx`: `ROLLBACK` statt `COMMIT` im Erfolgsfall | test_tx_commits_visible_to_second_connection | 1 failed |
| `def connect(path=DB_PATH)` (beim Import gebunden) | test_default_path_resolved_at_call_time | 1 failed |
| `migrate` ignoriert `user_version` (`current = 0`) | test_migrate_twice_is_noop | 1 failed |
| `PRAGMA user_version = {number + 1}` | test_fresh_db_has_schema_version_1 | 1 failed |
| `ON DELETE CASCADE` aus `001_init.sql` entfernt | test_corrections_reference_letter_with_cascade | 1 failed |
| Trigger ohne `RAISE` | test_trigger_blocks_correction_without_learning_consent | 1 failed |
| Import: `origin` `'user'` statt `'legacy'` | test_import_copies_rows_as_legacy | 1 failed |
| Import ohne `ON CONFLICT ... DO NOTHING` | test_second_import_changes_nothing | 1 failed |
| Quelle schreibbar geöffnet (`mode=rwc`, `journal_mode=WAL`) | test_import_does_not_modify_source | 1 failed |
| Import ohne `db.tx` | test_import_is_atomic | 1 failed |
| Existenzprüfung der Quelle entfernt | test_missing_source_fails_clearly | 1 failed |
| Trockenlauf-Zweig deaktiviert (schreibt) | test_cli_dry_run_counts_without_writing | 1 failed |
| `import sqlite3` in `import_memory.py` | test_cli_only_calls_core | 1 failed |

`test_seed_memory_marks_corrections_as_legacy` wurde vor der Änderung natürlich rot gesehen (siehe oben).

## Frisch ausgeführte Prüfkommandos (verification-before-completion)

```
$ python -m pytest -q tests/test_db.py
9 passed in 0.32s
$ python -m pytest -q tests/test_import.py tests/test_architecture.py
18 passed in 1.60s           (8 aus test_import.py, 10 Architekturwächter)
$ python -m pytest -q tests/test_usage.py
7 passed in 2.23s
$ python -m pytest -q
104 passed in 15.35s         (Basis vorher: 80 passed; +24 neue Tests)
```

Abnahmekriterien Aufgabe 3 per `grep`: `usage.jsonl` in `llm.py`/`analysis.py`/`tests/conftest.py` (ohne Kommentarzeilen) 0; `on_usage` in `llm.py` 3; `def record_usage` in `core.py` 2; `FROM usage` in `analysis.py` 1; `D-25` in `tests/test_usage.py` 1. Aufgabe 2: `def import_legacy`, `mode=ro`, `ON CONFLICT(source_id, field) DO NOTHING` je >= 1 in `core.py`; `import_legacy` in `import_memory.py`.

Der Architekturwächter bleibt grün: `test_only_core_opens_write_transactions`, `test_letter_data_only_through_core`, `test_model_never_called_inside_transaction` (alle in den 18 passed oben).

## Deviations from Plan

**1. [Rule 3 - Blocking, Auftragsregel] Echter Import auf `data/` nicht ausgeführt**
- **Grund:** Datensicherheitsregel im Ausführungsauftrag (nur `--dry-run` auf echten Daten).
- **Ersatz:** gleicher Ablauf an einer Kopie von `data/memory.db` unter tmp (Ausgaben oben).
- **Folge:** zweites `<automated>`-Kommando von Aufgabe 2 ist rot, bis der Import einmal echt gelaufen ist.

**2. [Rule 1 - Prozessfehler, behoben] Mutationslauf erzeugte leere `data/lotse.db`**
- **Gefunden bei:** Mutation `connect(path=DB_PATH)` in Aufgabe 1. Dieser Mutant bindet den echten Pfad, der Test schlug wie vorgesehen fehl, aber `connect()` legte dabei `data/lotse.db` an.
- **Zustand:** Datei ist leer (user_version 1, 0 Zeilen in `letter`, `corrections`, `usage`), enthält keine Nutzerdaten; sie wurde nicht gelöscht (Regel des Auftrags) und ist genau das, was der erste echte Importlauf ohnehin angelegt hätte. Der echte Import kann direkt darauf laufen. Künftig solche Mutationen in einer Wegwerfkopie fahren (so wie Plan 01-08).

**3. [Rule 2 - Doku] README-Zeile zum Kostenprotokoll** (`data/usage.jsonl` -> Tabelle `usage`), sonst widersprüchlich zur Umstellung.

Sonst: Plan wie geschrieben ausgeführt. Kein Fehler in `db.py` gefunden (Pitfall 1: nach einem Migrationsfehler bleibt keine Transaktion offen, belegt durch `test_failed_migration_rolls_back_including_user_version`).

## Annahmen und Ausnahmen (unverändert gültig)

- A14: Die alte `data/usage.jsonl` (Einträge vom 08.12.2026) wird weder übernommen noch gelöscht.
- D-25: `sweep.py`, `reflection.py`, `viewer.py` bleiben die dokumentierte JSONL-Ausnahme; `test_no_jsonl_path_outside_evaluation_tool` hält sie als Konstante `EVALUATION_TOOL` fest.
- D-27: `data/results` und `data/ics` werden weder importiert noch gelöscht.
- D-28: Kostenzeilen bleiben stehen, wenn das Speichern des Briefs scheitert (`test_failed_letter_save_is_rolled_back_usage_remains`).
- D-10: Tatsächlicher Bestand laut Trockenlauf: `read` = 11 Korrekturen aus 8 Briefen.

## Known Stubs

Keine.

## Threat Flags

Keine neue Angriffsfläche über den Threat-Plan hinaus. T-01-14 (Quelle nur `mode=ro`), T-01-15 (eine Transaktion, `DO NOTHING`), T-01-16 (`origin='legacy'`, `created_at` aus der Quelle), T-01-30 (nur Kernfunktionen), T-01-31 (nur Zahlenspalten in `usage`, Spaltenliste getestet) sind durch Tests belegt.

## Self-Check: PASSED

Dateien vorhanden: `tests/test_db.py`, `tests/test_import.py`, `tests/test_usage.py`, `import_memory.py`; Commits `1bd8d34`, `fc043f8`, `10ff193` liegen auf `main`; `git rev-list --count 6e8faac..HEAD` = 3.
