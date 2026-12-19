---
phase: 01-fundament
plan: 02
subsystem: core
tags: [walking-skeleton, sqlite, migrations, jinja2, consent, core]
status: complete

requires:
  - phase: 01-fundament/01-01
    provides: Pilot entfernt, jinja2 3.1.6 installiert, 22 grüne Tests
provides:
  - db.py mit connect, tx, migrate, DB_PATH, MIGRATIONS (eine Datei data/lotse.db, user_version)
  - migrations/001_init.sql mit letter, corrections, usage, Index, Trigger und CHECKs für Einwilligungen
  - core.py mit Lotse, normalize_consent, CoreError, ConsentError, NotFound
  - pipeline.analyze (rein, ohne Dateischreiben)
  - Memory auf geteilter Verbindung, Upsert statt Dubletten
  - neues schlankes app.py (POST /api/letters, Jinja2 mit Autoescape, Sicherheitsheader, 127.0.0.1)
  - web/templates/_result.html (deutsches Ergebnis-Fragment mit KI-Kennzeichnung)
  - Fixtures lotse und web, WebClient (tests/conftest.py), tests/test_web.py
affects: [01-03, 01-04, 01-05, 01-06, 01-07, 01-08]

actuals:
  tokens: 6000   # grob chars/4 über die geänderten Dateien (Schätzung, nicht gemessen)
  tasks: 1
  commits: 1

plan_head_before: 302924d22994f9b8d69ed1536fbec913dd118143
plan_head_after: e2cdebca88dfb54ebbfb1a4b41c31e6231460b92

tech-stack:
  added: []
  patterns:
    - "Kern = einzige Schreibstelle (db.tx), Modellaufruf nie in einer offenen Transaktion"
    - "Einwilligung vor Körper, Temp-Datei und Modellaufruf prüfen; fehlend = abgelehnt"
    - "Ergebnis nur über Jinja2-Vorlage mit select_autoescape, nie HTML-Strings in app.py"

key-files:
  created:
    - db.py
    - core.py
    - migrations/001_init.sql
    - web/templates/_result.html
    - tests/test_web.py
  modified:
    - app.py
    - memory.py
    - pipeline.py
    - tests/conftest.py

key-decisions:
  - "Schema 001 enthält letter, corrections und usage; ohne Speichern sind alle Inhaltsspalten per CHECK NULL (D-04, D-26)"
  - "Memory.add schreibt ohne eigenes commit; die Verbindung läuft im Autocommit-Modus (isolation_level=None), Kern-Schreibwege nutzen db.tx"
  - "pipeline.process bleibt vorläufig nur für das CLI, Entfernung in Plan 01-03"

patterns-established:
  - "db.connect liest DB_PATH zur Aufrufzeit (monkeypatchbar), migriert beim Verbinden"
  - "WebClient.request(..., lotse_header=True) für spätere Header-Ablehnungstests (Plan 01-06)"

requirements-completed: [FUND-02, FUND-03, FUND-04, FUND-05, FUND-07]

duration: ca. 15 min
completed: 2026-12-19
---

# Phase 1 Plan 02: Walking Skeleton Summary

**Ein Brief geht über POST /api/letters durch core.Lotse in genau eine Zeile von data/lotse.db (SQLite, Migration 001, user_version 1) und kommt als automatisch escaptes deutsches Jinja2-Fragment mit KI-Kennzeichnung zurück.**

## Aufgabe 1 (Tracer): Brief hochladen → Kern → lotse.db → Ergebnis-Fragment

Commit: `e2cdebc` (`feat(01-02): Walking Skeleton Kern, lotse.db und deutsches Ergebnis`).

Berührt jede Schicht einmal: HTTP-Route (`app.py`), Kern (`core.py`), Pipeline (`pipeline.analyze`), Gedächtnis (`memory.py`), Datenbank und Migration (`db.py`, `001_init.sql`), Vorlage (`_result.html`), Test (`tests/test_web.py`).

### Rot vor Grün (superpowers:test-driven-development)

Fixtures `lotse` und `web` sowie die zwei Tests wurden vor jeder Implementierung geschrieben. Roter Lauf:

```
$ python -m pytest -q tests/test_web.py -x
E       ModuleNotFoundError: No module named 'core'
tests\conftest.py:94: ModuleNotFoundError
ERROR tests/test_web.py::test_upload_stores_letter_and_renders_german_result
1 error in 0.57s
```

Der Fehler hat die erwartete Ursache (Kern fehlt), kein Tippfehler. Danach Umsetzung bis grün.

### Verifikation (superpowers:verification-before-completion), frisch nach dem Commit

```
$ python -m pytest -q tests/test_web.py -x
..                                                                       [100%]
2 passed in 1.34s          (Exit 0)

$ python -m pytest -q
........................                                                 [100%]
24 passed in 6.38s         (Exit 0)
```

`<fails_when>` geprüft: Exit 0, kein „failed“/„error“, 2 bzw. 24 passed (Baseline 22 + 2 neue).

Akzeptanzkriterien (`grep -c`, jeweils mindestens 1 gefordert):

| Muster | Datei | Treffer |
|---|---|---|
| `CREATE TABLE letter` | migrations/001_init.sql | 1 |
| `CREATE TABLE usage` | migrations/001_init.sql | 1 |
| `trg_corrections_need_consent` | migrations/001_init.sql | 1 |
| `consent_learn = 0 OR consent_store = 1` | migrations/001_init.sql | 1 |
| `select_autoescape` | app.py | 2 |
| `HTTPServer(("127.0.0.1"` | app.py | 1 |
| `def analyze` | pipeline.py | 1 |

Zusätzlich per Prüfskript (nicht eingecheckt, Wächtertests folgen in Plan 01-08) belegt:
- `PRAGMA user_version` = 1 nach dem ersten Verbinden.
- Schema lehnt ab: `consent_learn=1` bei `consent_store=0`, Inhalt bei `consent_store=0`, `consent_send=0`; nimmt `consent_store=1` mit Inhalt an.
- Trigger `trg_corrections_need_consent` bricht mit „learning consent missing“ ab, wenn der Brief kein Lernen erlaubt.
- `db.tx` rollt bei Ausnahme zurück (usage-Zeilen danach: 0).
- Vorlage escaptet `<script>` und `<b>` (`&lt;script&gt;`, `&lt;b&gt;`).

## Deviations from Plan

None - plan executed exactly as written.

Hinweise ohne Abweichung:
- `process` wurde so umgebaut, dass es `analyze` aufruft und `corrected`, `ics` sowie die Dateischreibvorgänge für das CLI behält (wie im Plan vorgesehen).
- `tests/test_offline.py` blieb unverändert und läuft grün gegen die neue `Memory` (Memory-Tests mit `Memory(tmp_path / "m.db")`).

## Known Stubs

- `app.py` `do_GET`: beantwortet jede GET-Anfrage mit 404 (`{"error": "Nicht gefunden"}`). Absichtlich; Startseite `GET /` und statische Dateien kommen in Plan 01-05. Kein Hindernis für das Planziel.
- `X-Lotse`-Header wird noch nicht erzwungen; die Pflicht samt Ablehnungstest folgt in Plan 01-06 (der Testclient sendet ihn bereits).

## Threat Flags

Keine neuen sicherheitsrelevanten Flächen über das Bedrohungsmodell des Plans hinaus. Umgesetzt: T-01-03 (Autoescape, CSP), T-01-04 (Einwilligung nur bei `1`, vor Körper und Modellaufruf, Schema-CHECK), T-01-05 (nur parametrisierte SQL), T-01-06 (nur Endung geprüft, Pfad von `mkstemp`), T-01-07 (`os.unlink` in `finally`), T-01-08 (413 ab 15 MB ohne Lesen des Körpers). T-01-SC: nichts installiert.

Hinweis: Der Test für 413 und das Verhalten bei Temp-Datei-Bereinigung ist noch nicht automatisiert (Wächter in Plan 01-08).

## Self-Check: PASSED

- FOUND: db.py, core.py, migrations/001_init.sql, web/templates/_result.html, tests/test_web.py, app.py, memory.py, pipeline.py, tests/conftest.py
- FOUND: Commit e2cdebc ist Vorfahre von HEAD
- 24 passed in frischem Gesamtlauf
