---
phase: 01-fundament
verified: 2026-12-19T23:30:00Z
status: human_needed
score: 8/8 must-haves verified
covered_files:
  - .planning/phases/01-fundament/01-01-PLAN.md
  - .planning/phases/01-fundament/01-01-SUMMARY.md
  - .planning/phases/01-fundament/01-02-PLAN.md
  - .planning/phases/01-fundament/01-02-SUMMARY.md
  - .planning/phases/01-fundament/01-03-PLAN.md
  - .planning/phases/01-fundament/01-03-SUMMARY.md
  - .planning/phases/01-fundament/01-04-PLAN.md
  - .planning/phases/01-fundament/01-04-SUMMARY.md
  - .planning/phases/01-fundament/01-05-PLAN.md
  - .planning/phases/01-fundament/01-05-SUMMARY.md
  - .planning/phases/01-fundament/01-06-PLAN.md
  - .planning/phases/01-fundament/01-06-SUMMARY.md
  - .planning/phases/01-fundament/01-07-PLAN.md
  - .planning/phases/01-fundament/01-07-SUMMARY.md
  - .planning/phases/01-fundament/01-08-PLAN.md
  - .planning/phases/01-fundament/01-08-SUMMARY.md
  - .planning/phases/01-fundament/01-09-PLAN.md
  - .planning/phases/01-fundament/01-09-SUMMARY.md
  - .planning/phases/01-fundament/01-10-PLAN.md
  - .planning/phases/01-fundament/01-10-SUMMARY.md
  - .planning/phases/01-fundament/01-11-PLAN.md
  - .planning/phases/01-fundament/01-11-SUMMARY.md
  - README.md
  - analysis.py
  - app.py
  - core.py
  - correct.py
  - db.py
  - ics.py
  - import_memory.py
  - llm.py
  - memory.py
  - migrations/001_init.sql
  - pipeline.py
  - requirements.txt
  - tests/test_design.py
  - viewer.py
  - web/static/app.css
  - web/static/app.js
  - web/templates/_result.html
  - web/templates/base.html
  - web/templates/learn.html
  - web/templates/overview.html
  - web/templates/upload.html
covered_digest: "v4:sha256:f2c053be30b5c22e1d5a40098f3248bb6269f9715bbc2c38647769d8aeeccfb4"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 5/7
  gaps_closed:
    - "Statische Dateien werden sicher ausgeliefert (Plan 01-05, D-22): kein Zugriff außerhalb von web/static, kein Dateisystemzugriff auf fremde Pfade (CR-01)"
    - "Der Bestand aus data/memory.db ist in data/lotse.db importiert; ein zweiter Lauf ändert nichts (Roadmap-Erfolgskriterium 3)"
  gaps_remaining: []
  regressions: []
advisory:
  - finding: "WR-10: Windows-Gerätenamen (NUL, COM1 ohne Endung) und Punkt/Leerzeichen am Segmentende erreichen resolve(); ein reiner Gerätename wird lexikalisch zu \\\\.\\NUL abgebildet"
    category: security
    reason: "Kein Ausbruch aus web/static, kein Netz- oder UNC-Zugriff, Antwort 404 (is_relative_to bzw. STATIC_TYPES lehnen ab). Im Plan 01-10 als T-01-44 bewusst akzeptiert. Behebung wäre eine positive Segmentliste oder ntpath.isreserved vor resolve(); Disposition in 01-REVIEW-DISPOSITION.md steht auf open."
    evidence_status: "reproduziert per ntpath.abspath (lexikalisch, ohne Dateisystemzugriff); kein Test rot"
  - finding: "IN-13/IN-14: zweite Verteidigungslinie is_relative_to ist nicht isoliert getestet; Test-Rekorder deckt nur vier Path-Methoden ab"
    category: other
    reason: "Testqualität, keine Funktionslücke; die Mutationsprüfung zeigt, dass die neuen Tests die erste Linie wirksam bewachen"
    evidence_status: "none provided"
  - finding: "Roadmap führt Phase 1 als Mode: mvp, das Phasenziel ist aber keine User Story (user-story.validate: valid=false)"
    category: other
    reason: "Pläne und erste Verifikation sind Standard-Phasen; verifiziert wurde zielrückwärts im Standardverfahren, ohne Abschnitt User Flow Coverage. Entweder den Modus in ROADMAP.md entfernen oder das Ziel per /gsd-mvp-phase 1 als User Story fassen."
    evidence_status: "gsd-tools query user-story.validate → valid: false"
human_verification:
  - test: "Altbestand im Lern-Dashboard sichtbar (Plan 01-11 human-check)"
    expected: "python app.py starten, Reiter „Lern-Dashboard“: „Altbestand (importiert): 11“; Reiter „Behördenübersicht“: keine Zeile durch den Import"
    why_human: "Sichtprüfung im Browser; die Daten selbst sind per Lesezugriff belegt (11 Zeilen origin='legacy', 0 Briefe)"
  - test: "Gestaltung gegen die Präsentation prüfen (Plan 01-05)"
    expected: "python app.py --offline, http://127.0.0.1:8000: Schrift (Public Sans), Farben, Tab-Fokus immer sichtbar, bei Handybreite einspaltig und nichts abgeschnitten"
    why_human: "Visueller Eindruck und Vergleich mit dem Folienentwurf lassen sich nicht per grep prüfen"
  - test: "Einwilligungsdialog und Kamera bedienen (Plan 01-06)"
    expected: "Ohne Häkchen erscheint die Meldung zum Senden; Lernen ist gesperrt, bis Speichern angekreuzt ist; Beispielbrief mit allen drei Häkchen, Frist korrigieren zeigt 'Gespeichert'; Foto-aufnehmen-Knopf öffnet auf dem Handy die Kamera"
    why_human: "Browserverhalten und Kamerazugriff (capture) sind ohne Gerät nicht testbar"
  - test: "Drei Reiter durchklicken (Plan 01-07)"
    expected: "Brief mit allen Einwilligungen und einen nur mit Senden prüfen; Behördenübersicht zeigt nur den gespeicherten Brief; Lern-Dashboard zeigt Zahlen, Altbestand und Baseline v0"
    why_human: "Ende-zu-Ende-Bedienung im Browser"
  - test: "python sweep.py, python viewer.py, README lesen (Plan 01-09)"
    expected: "Deutsche Baseline-Seite erscheint im Lern-Dashboard; README ist verständlich und die Schnellstart-Befehle laufen"
    why_human: "sweep.py ruft das Modell auf (Kosten, API-Schlüssel); Verständlichkeit der README ist Urteilssache"
---

# Phase 1: Fundament, Verifikationsbericht (Re-Verifikation)

**Phasenziel:** Die App läuft ohne Pilot auf einer einzigen SQLite-Datenbank und einer deutschen Oberfläche mit drei Reitern, der Einwilligungs-Fehler ist behoben, und alle Fachfunktionen liegen in einem gemeinsamen Kern, den Web-App und spätere Zugänge aufrufen.
**Verifiziert:** 2026-12-19
**Status:** human_needed
**Re-Verifikation:** Ja, nach den Lückenschluss-Plänen 01-10 (CR-01) und 01-11 (Altbestand-Import)

## Zusammenfassung

Beide Lücken aus der ersten Verifikation sind im Code bzw. in den echten Daten geschlossen. Ich habe das selbst geprüft und nicht aus den SUMMARYs übernommen:

1. **CR-01 geschlossen.** `Handler._static` (`app.py:168-191`) lehnt leere Pfade, führenden `/`, `:` und `.`/`..`-Segmente ab, bevor irgendein Dateisystemzugriff erfolgt. Das Ziel wird aus `STATIC / Path(*parts)` gebildet, `is_relative_to(STATIC.resolve())` bleibt als zweite Linie. Eine **Mutationsprüfung** in einer Wegwerfkopie (alte `app.py` von `18db779` mit den neuen Tests) ergab `10 failed, 5 passed`, HEAD ergibt `27 passed`. Die Tests bewachen den Fix also wirksam.
2. **Altbestand importiert.** Lesend (`mode=ro`) auf `data/lotse.db`: `corrections` = 11, alle `origin='legacy'`, `letter` = 0, `usage` = 0, `user_version` = 1. `python import_memory.py --dry-run` → `{"read": 11, "inserted": 0, "skipped": 11, "dry_run": true}`. SHA-256 von `memory.db` unverändert (`bb29ddb8…8e44`). Die Sicherung `data/backup/lotse-20261219-133551.db` und `import-baseline.json` (legacy 0, user 0, overview 0) liegen vor.

Keine Regression: Seit `18db779` haben sich unter `*.py`, `*.sql` und `web/` nur `app.py` und `tests/test_design.py` geändert (`git diff --stat`), und die ganze Suite ist frisch grün (**154 passed in 55.78s**).

Offen bleiben nur die fünf Sichtprüfungen im Browser (Mensch). Daher `human_needed`, nicht `passed`.

## Beobachtbare Wahrheiten

| # | Wahrheit | Status | Beleg |
|---|----------|--------|-------|
| 1 | SC1: App startet, alle Tests grün; Pilot ist aus main entfernt und auf eigenem Branch erhalten | ✓ VERIFIZIERT (Regression ok) | `python -m pytest -q` frisch: **154 passed**. `services.py`, `mcp_server.py`, `requirements-mcp.txt` fehlen im Arbeitsbaum; `git ls-tree pilot/residence` enthält alle drei; `pilot/residence` = `e12b7d6`. Grep nach services/fastmcp/mcp_server in `*.py`: Treffer nur in `.venv` und im Wächtertest `tests/test_pilot_removed.py`. |
| 2 | SC2: Deutsche Oberfläche mit drei Reitern; HTML/Skript im Brief erscheint als Text | ✓ VERIFIZIERT (Regression ok; Sichtprüfung offen) | `base.html`: `lang="de"`, Reiter „Brief hochladen“, „Behördenübersicht“, „Lern-Dashboard“; `select_autoescape(["html"])` in `app.py:47`; kein `\|safe`/`Markup` in `web/` oder `*.py`. Escape-Tests in der grünen Suite. Vorlagen seit `18db779` unverändert. |
| 3a | SC3 (Teil 1): Alle Daten in `data/lotse.db`; keine Ergebnis-JSON/JSONL der App; Speichern atomar | ✓ VERIFIZIERT (Regression ok) | `core.py`, `db.py`, `migrations/001_init.sql` seit `18db779` unverändert; `test_no_result_files_written`, `test_failed_save_is_rolled_back`, `test_model_never_called_inside_transaction` u. a. in der grünen Suite. |
| 3b | SC3 (Teil 2): Bestand aus `memory.db` ist importiert; zweiter Lauf ändert nichts | ✓ VERIFIZIERT (vorher ⚠️ offen) | Lesend (`sqlite3` URI `mode=ro`): `corrections 11`, `by origin [('legacy', 11)]`, `letter 0`, `usage 0`, `user_version 1`. Trockenlauf frisch: `{"read": 11, "inserted": 0, "skipped": 11, "dry_run": true}`, Exit 0. `sha256sum data/memory.db` = `bb29ddb81524d3ee9c8feb9804e8efa0d23c8419fbd494152c6ff361a6798e44`. `import-baseline.json` = legacy 0 / user 0 / overview 0, also vor dem Import erstellt; live user 0 und overview 0 (Altbestand weder Nutzerkorrektur noch in der Übersicht, D-10). `core.dashboard()` zählt `origin = 'legacy'` (`core.py:189`), `learn.html:37` zeigt den Wert an. |
| 4 | SC4: Drei getrennte Einwilligungen; Ablehnung wirkt; nie Foto oder Klartext in der DB | ✓ VERIFIZIERT (Regression ok) | Code unverändert seit der ersten Verifikation (dort mit Mutationsprüfung belegt); `test_consent_matrix`, `test_correct_without_learn_consent_stores_nothing`, `test_no_unmasked_text_in_db_bytes` in der grünen Suite. |
| 5 | SC5: Kernfunktion ohne Webserver aufrufbar, gleiches Ergebnis wie Web-App; `app.py` ohne SQL und Fachlogik | ✓ VERIFIZIERT (Regression ok) | `app.py` importiert für Fachlogik nur `core`; kein SQL-Schlüsselwort (einziger Grep-Treffer `sys.path.insert` in Z. 282). Der neue Code in `_static` enthält keine Fachlogik. Architekturwächter-Tests grün. |
| 6 | Plan 01-05 / D-22 / 01-10: Statische Dateien werden sicher ausgeliefert; UNC-, absolute, Laufwerks-, leere und `.`/`..`-Pfade enden mit 404 ohne Dateisystemaufruf; gültige Dateien weiter mit 200 | ✓ VERIFIZIERT (vorher ✗) | `app.py:174-180`: Abweisung vor dem `try`-Block bei `not parts`, `rel.startswith("/")`, `":" in rel`, Segment in `(".", "..")`; danach `STATIC / Path(*parts)`, `is_relative_to(STATIC.resolve())` als zweite Linie. `test_static_rejects_before_filesystem_access` (10 Fälle inkl. `///host/share/x.css`, `%5c%5chost…`, `//x.css`, `C:/Windows/win.ini`) prüft per Rekorder `calls == []`; Kontrolltest `test_static_recorder_sees_inside_calls` belegt, dass der Rekorder Aufrufe aus dem Server-Thread sieht. `test_static_traversal_is_blocked` unverändert (Diff seit `18db779` enthält keine entfernte Zeile in `tests/test_design.py`). **Mutation:** alte `app.py` → 10 failed; HEAD → 27 passed. Restbefund WR-10 (Gerätenamen erreichen `resolve()`, lokal, kein Ausbruch) ist als Warnung eingeordnet, siehe unten. |
| 7 | FUND-03: Nummerierte Migrationen über `PRAGMA user_version` | ✓ VERIFIZIERT (Regression ok) | `db.py` unverändert; echte DB `user_version 1`; Migrationstests grün. |

**Punktestand:** 8/8 Wahrheiten verifiziert (Zeilen 1, 2, 3a, 3b, 4, 5, 6, 7), 0 verhaltensunbelegt. Die verhaltensabhängigen Wahrheiten (Ablehnung vor Dateisystemzugriff, Einwilligungs-Ablehnung, Rollback) haben je einen ausgeführten Test. Für Wahrheit 6 ist zusätzlich per Mutation belegt, dass der Test bei fehlendem Fix rot wird.

## Lückenprüfung im Detail

### Lücke 1 (CR-01): geschlossen

| `missing`-Punkt aus der ersten Verifikation | Umsetzung | Beleg |
|---|---|---|
| Vor `resolve()` Segmente prüfen, ablehnen bei führendem `/`, `:`, `.`/`..` | `app.py:174-180` | Code gelesen; Commits `fef7e53`, `cc1c223` vorhanden |
| Tests für `/static///host/share/x.css`, `/static//x.css`, `/static/C:/Windows/win.ini` | `tests/test_design.py:91-108` | im 10er-Parametersatz enthalten, grün; mit alter `app.py` rot |

### Lücke 2 (Altbestand): geschlossen

| `missing`-Punkt | Beleg (frisch, nur lesend) |
|---|---|
| Trockenlauf meldet 11, Import, Trockenlauf meldet 0 | aktueller Trockenlauf `inserted 0, skipped 11, read 11`; `legacy`-Zeilen in `lotse.db` = 11; Baseline belegt Stand 0 vor dem Import |

## Erforderliche Artefakte

| Artefakt | Erwartet | Status | Details |
|----------|----------|--------|---------|
| `app.py` `Handler._static` | Segmentprüfung vor jedem Dateisystemzugriff, `Path(*parts)` | ✓ VERIFIZIERT | `Path(*parts)` in Z. 182; `STATIC / rel` kommt nicht mehr vor; Aufruf aus `do_GET` Z. 146 |
| `tests/test_design.py` | `_record_fs_calls`, Kontrolltest, 10er-Parametertest | ✓ VERIFIZIERT | Z. 55-108; Rekorder blockiert Außenpfade, bevor die Originalmethode läuft (kein SMB auch im roten Lauf) |
| `import_memory.py` → `core.import_legacy` | CLI für Trockenlauf/Import | ✓ VERIFIZIERT | unverändert; Trockenlauf frisch ausgeführt |
| `data/lotse.db` | Datenbank mit Altbestand | ✓ VERIFIZIERT | 11 `legacy`-Zeilen, Schema v1 |
| `data/backup/lotse-20261219-133551.db`, `import-baseline.json` | Sicherung und Ausgangswerte | ✓ VORHANDEN | 36864 Bytes bzw. Baseline mit legacy 0; git-ignoriert (`data/`) |
| übrige Artefakte (`core.py`, `db.py`, Vorlagen, `viewer.py`, README) | wie erste Verifikation | ✓ VERIFIZIERT | seit `18db779` unverändert |

## Schlüsselverbindungen

| Von | Nach | Via | Status |
|-----|------|-----|--------|
| `app.py` `/static/` | `web/static` | `do_GET` → `_static`: Segmentprüfung, `STATIC / Path(*parts)`, `resolve()`, `is_relative_to` | ✓ VERDRAHTET und geschützt (vorher ✗) |
| `tests/test_design.py` | `app.py` | `_record_fs_calls` patcht `pathlib.Path.resolve/stat/is_file/read_bytes` um je eine `web.request` | ✓ VERDRAHTET (Kontrolltest grün) |
| `import_memory.py` | `core.Lotse.import_legacy` | `core.Lotse.open(...)` | ✓ VERDRAHTET |
| `core.dashboard()['legacy_corrections']` | `learn.html` | Jinja-Variable `dashboard.legacy_corrections` | ✓ VERDRAHTET |
| `app.py` Routen → `core.*` | `start_letter`, `correct_letter`, `overview`, `dashboard`, `ics_for` | unverändert | ✓ VERDRAHTET (Regression ok) |

## Datenfluss (Stufe 4)

| Artefakt | Datenvariable | Quelle | Echte Daten | Status |
|----------|---------------|--------|-------------|--------|
| `learn.html` | `dashboard.legacy_corrections` | `SELECT COUNT(*) FROM corrections WHERE origin = 'legacy'` | ja, 11 in der echten DB | ✓ FLIESST |
| `overview.html` | `letters` | `Lotse.overview()` auf `letter` mit `consent_store = 1` | ja (derzeit 0 Briefe) | ✓ FLIESST |
| `_result.html` | Ergebnis | `start_letter` aus `pipeline.analyze` | ja | ✓ FLIESST |

## Verhaltens-Stichproben

| Verhalten | Befehl | Ergebnis | Status |
|-----------|--------|----------|--------|
| Gesamte Testsuite (einmal) | `python -m pytest -q` | 154 passed in 55.78s | ✓ PASS |
| Mutation CR-01 | Temp-Kopie per `git archive HEAD`, `app.py` von `18db779`, `pytest tests/test_design.py -k "before_filesystem_access or recorder_sees_inside_calls or traversal_is_blocked"` | 10 failed, 5 passed (alle 10 Ablehnungsfälle rot) | ✓ PASS (Test wirksam) |
| Gegenprobe HEAD in Temp-Kopie | `pytest tests/test_design.py` | 27 passed | ✓ PASS |
| Import idempotent auf echten Daten | `python import_memory.py --dry-run` | `{"read": 11, "inserted": 0, "skipped": 11, "dry_run": true}` | ✓ PASS |
| DB-Inhalt lesend | `sqlite3` URI `mode=ro` | corrections 11 (legacy 11), letter 0, usage 0, user_version 1 | ✓ PASS |
| Quelle byte-gleich | `sha256sum data/memory.db` | `bb29ddb8…8e44` | ✓ PASS |
| WR-10 lexikalisch | `ntpath.abspath(join(STATIC, 'NUL'))` | `\\.\NUL`; `NUL.css`, `COM1.css` bleiben in STATIC | ⚠️ bestätigt Warnung, kein Ausbruch |

Schritt 7c (Probes): `scripts/*/tests/probe-*.sh` gibt es nicht; nicht anwendbar.

## Anforderungsabdeckung

Alle zehn Phasen-IDs stehen in Plan-Frontmattern (01-10: FUND-05, FUND-06; 01-11: FUND-03, FUND-02) und in REQUIREMENTS.md; keine verwaisten Anforderungen.

| Anforderung | Quellpläne | Status | Beleg |
|-------------|-----------|--------|-------|
| FUND-01 | 01-01 | ✓ ERFÜLLT | Pilot entfernt, Branch `pilot/residence` erhalten, Suite grün |
| FUND-02 | 01-02, 01-03, 01-04, 01-07, 01-11 | ✓ ERFÜLLT | Eine SQLite-Datei; Korrektur-Gedächtnis jetzt vollständig in `data/lotse.db` (11 legacy) |
| FUND-03 | 01-02, 01-04, 01-11 | ✓ ERFÜLLT | Migrationen über `user_version`; einmaliger Import auf echten Daten erfolgt, zweiter Lauf `inserted 0` |
| FUND-04 | 01-02, 01-03, 01-04, 01-08 | ✓ ERFÜLLT | Rollback-Tests grün, `db.tx` nur im Kern |
| FUND-05 | 01-02, 01-05, 01-06, 01-07, 01-08, 01-10 | ✓ ERFÜLLT | Vorlagen außerhalb `app.py`, Autoescape; statische Auslieferung sicher |
| FUND-06 | 01-05, 01-07, 01-09, 01-10 | ✓ ERFÜLLT (Sichtprüfung offen) | Drei deutsche Reiter; Oberfläche wird weiter ausgeliefert (`test_css_served`, `test_font_served_with_type` grün) |
| FUND-07 | 01-02, 01-07, 01-08 | ✓ ERFÜLLT | Architekturwächter grün, Kern ohne Server |
| DATA-01 | 01-03, 01-06 | ✓ ERFÜLLT | Regressionstest wirksam (Mutation in erster Verifikation) |
| DATA-02 | 01-03, 01-06 | ✓ ERFÜLLT | Matrix 8/8, Schema-CHECKs |
| DATA-03 | 01-03, 01-06 | ✓ ERFÜLLT | Nur `masked_text`; Byte-Test |

**Buchhaltung (kein Codebefund):** In REQUIREMENTS.md sind alle zehn IDs noch `[ ]`, und die Traceability-Tabelle (Z. 112-121) steht auf „Gaps Found“. Das ist der Stand nach dem Zurücksetzen in `18db779`; die Lückenschluss-Executors haben nicht nachgetragen. Der Orchestrator sollte die zehn IDs nach Abschluss der Mensch-Prüfungen abhaken.

## Gefundene Anti-Muster

| Datei | Zeile | Muster | Schwere | Auswirkung |
|-------|-------|--------|---------|------------|
| `app.py`, `tests/test_design.py` | – | Debt-Marker `TBD`/`FIXME`/`XXX` | ✓ keine | – |
| `app.py` | 174-182 | WR-10: Gerätenamen (`NUL`, `COM1` ohne Endung) und Punkt/Leerzeichen am Segmentende erreichen `resolve()` | ⚠️ Warnung | Lokales Gerät wird geöffnet (`\\.\NUL`), Antwort 404; kein Ausbruch aus `web/static`, kein Netz. Im Plan als T-01-44 akzeptiert. Docstring „rejected before any file system access“ gilt nur für die geprüften Muster. |
| `tests/test_design.py` | 55-77 | IN-13/IN-14: Rekorder nur lexikalisch und nur vier `Path`-Methoden; `is_relative_to` nicht isoliert getestet | ℹ️ Info | Testqualität |

Weiter offen und unverändert gegenüber der ersten Verifikation: WR-01 bis WR-09, IN-01 bis IN-12 (Disposition `open`). WR-01/WR-02 (Fristen, `.ics` nach Korrektur) sind für Phase 2 fachlich relevant, WR-04/WR-05/WR-07 können die Demo unter Windows stören. Keiner dieser Befunde widerlegt eine Roadmap-Wahrheit.

### Hinweise (neuer Umfang, ohne roten Test)

| # | Befund | Kategorie | Warum nur Hinweis |
|---|--------|-----------|-------------------|
| 1 | WR-10 Gerätenamen/Namensnormalisierung | security | lokal, kein Ausbruch, im Plan akzeptiert; kein Test rot |
| 2 | IN-13/IN-14 Testabdeckung des Rekorders | other | Testqualität, keine Funktionslücke |
| 3 | Roadmap `Mode: mvp`, Ziel keine User Story | other | Etikett passt nicht zu Ziel und Plänen; Verifikation im Standardverfahren |

## Mensch-Verifikation erforderlich

### 1. Altbestand im Lern-Dashboard
**Test:** `python app.py` starten, Reiter „Lern-Dashboard“ öffnen, danach „Behördenübersicht“.
**Erwartet:** „Altbestand (importiert): 11“; in der Behördenübersicht keine Zeile durch den Import.
**Warum Mensch:** Sichtprüfung im Browser. Die Daten selbst sind lesend belegt.

### 2. Gestaltung gegen die Präsentation (Plan 01-05)
**Test:** `python app.py --offline`, http://127.0.0.1:8000.
**Erwartet:** Public Sans, Farben wie im Folienentwurf, Tab-Fokus immer sichtbar, bei Handybreite einspaltig, nichts abgeschnitten.
**Warum Mensch:** visueller Eindruck.

### 3. Einwilligungsdialog und Kamera (Plan 01-06)
**Test:** Ohne Häkchen „Brief prüfen“; Lernen ohne Speichern; Beispielbrief mit drei Häkchen, Frist korrigieren; auf dem Handy „Foto aufnehmen“.
**Erwartet:** Meldung zum Senden; Lernen gesperrt bis Speichern; „Gespeichert“; Kamera öffnet sich.
**Warum Mensch:** Browser- und Geräteverhalten.

### 4. Drei Reiter durchklicken (Plan 01-07)
**Test:** Einen Brief mit allen Einwilligungen und einen nur mit Senden prüfen, dann alle Reiter öffnen.
**Erwartet:** Behördenübersicht zeigt nur den gespeicherten Brief; Lern-Dashboard zeigt Zahlen, Altbestand und Baseline v0.
**Warum Mensch:** Ende-zu-Ende-Bedienung.

### 5. `sweep.py`, `viewer.py`, README (Plan 01-09)
**Test:** README lesen, Schnellstart ausführen, `python sweep.py` und `python viewer.py`.
**Erwartet:** Deutsche Baseline-Seite im Lern-Dashboard; README verständlich.
**Warum Mensch:** Modellaufruf mit Kosten; Verständlichkeit ist Urteilssache.

## Lückenzusammenfassung

Keine Lücken mehr. Beide Lücken der ersten Verifikation sind geschlossen und unabhängig belegt: CR-01 durch Codelektüre, grüne Tests und eine Mutationsprüfung, den Altbestand durch Lesezugriff auf die echte Datenbank und einen frischen Trockenlauf. Keine Regression bei den bisher bestandenen Wahrheiten.

Vor dem Phasenabschluss empfohlen: die fünf Sichtprüfungen abarbeiten, über WR-10 (und die übrigen offenen Review-Befunde) in `01-REVIEW-DISPOSITION.md` entscheiden, die zehn Anforderungen in REQUIREMENTS.md abhaken und den Modus `mvp` in der Roadmap klären.

---

_Verifiziert: 2026-12-19T23:30:00Z_
_Verifizierer: Claude (gsd-verifier)_
