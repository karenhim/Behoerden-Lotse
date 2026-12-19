---
phase: 01-fundament
verified: 2026-12-19T13:00:00Z
status: gaps_found
score: 5/7 must-haves verified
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
  - viewer.py
  - web/static/app.css
  - web/static/app.js
  - web/templates/_result.html
  - web/templates/base.html
  - web/templates/learn.html
  - web/templates/overview.html
  - web/templates/upload.html
covered_digest: "v4:sha256:4019da6f277ecd396af28c259be0a0b751c55c81d3dde40f78a99f7e48a5a186"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "Statische Dateien werden sicher ausgeliefert (Plan 01-05, D-22): kein Zugriff außerhalb von web/static, kein Dateisystemzugriff auf fremde Pfade"
    status: failed
    reason: "CR-01 (Critical, bestätigt): Pfade wie /static///host/share/x.css werden in app.py:_static zu einem UNC-Pfad, bevor die Enthaltenseins-Prüfung greift. Path.resolve() greift dann auf den Fremdrechner zu (SMB/NTLM). Inhalte werden nicht ausgeliefert (die Prüfung is_relative_to antwortet 404), aber der Zugriff erfolgt davor. Von einer fremden Seite per <img>/<link> auslösbar, weil GET weder Origin noch X-Lotse braucht und der Host stimmt."
    artifacts:
      - path: "app.py"
        issue: "Zeile 169-172: (STATIC / rel).resolve() vor jeder Prüfung auf absolute oder UNC-Pfade; rel mit führendem // oder \\\\ ersetzt das Basisverzeichnis"
      - path: "tests/test_design.py"
        issue: "test_static_traversal_is_blocked deckt keine Fälle mit führendem // oder Laufwerksbuchstaben ab"
    missing:
      - "Vor resolve(): rel in Segmente zerlegen und ablehnen, wenn es mit / beginnt, ':' enthält oder ein Segment '.' oder '..' ist (Fix-Vorschlag steht in 01-REVIEW.md CR-01)"
      - "Tests für /static///host/share/x.css, /static//x.css und /static/C:/Windows/win.ini (alle 404, ohne Dateisystemzugriff außerhalb von STATIC)"
  - truth: "Der Bestand aus data/memory.db ist in data/lotse.db importiert; ein zweiter Lauf ändert nichts (Roadmap-Erfolgskriterium 3, Plan 01-04 Wahrheit 43)"
    status: partial
    reason: "Der Mechanismus ist belegt (siehe Tabelle), aber der echte Import wurde absichtlich nicht ausgeführt (Datensicherheit). Stand: data/lotse.db hat user_version 1 und 0 Zeilen in letter, corrections und usage; data/memory.db hat 11 Korrekturen. Das ist eine Handlung der Nutzerin, kein Codefehler."
    artifacts:
      - path: "data/lotse.db"
        issue: "enthält noch keine importierten Altbestandszeilen (0 von 11)"
    missing:
      - "python import_memory.py --dry-run (meldet 11 einzufügen), dann python import_memory.py, danach --dry-run erneut (muss inserted=0 melden)"
human_verification:
  - test: "Echten Altbestand importieren"
    expected: "python import_memory.py meldet inserted=11 (read=11); ein anschließendes python import_memory.py --dry-run meldet inserted=0; Lern-Dashboard zeigt Altbestand 11 und die Behördenübersicht zeigt keine Altbestandszeile"
    why_human: "Schreibt in die echte Nutzerdatenbank data/lotse.db; wurde bewusst nicht automatisch ausgeführt"
  - test: "Gestaltung gegen die Präsentation prüfen (Plan 01-05)"
    expected: "python app.py --offline, http://127.0.0.1:8000: Schrift (Public Sans), Farben, Tab-Fokus immer sichtbar, bei Handybreite einspaltig und nichts abgeschnitten"
    why_human: "Visueller Eindruck und Vergleich mit dem Folienentwurf lassen sich nicht per grep prüfen"
  - test: "Einwilligungsdialog und Kamera bedienen (Plan 01-06)"
    expected: "Ohne Häkchen erscheint die Meldung zum Senden; Lernen ist gesperrt, bis Speichern angekreuzt ist; Beispielbrief mit allen drei Häkchen, Frist korrigieren zeigt 'Gespeichert'; Foto-aufnehmen-Knopf öffnet auf dem Handy die Kamera"
    why_human: "Browserverhalten und Kamerazugriff (capture) sind ohne Gerät nicht testbar"
  - test: "Drei Reiter durchklicken (Plan 01-07)"
    expected: "Brief mit allen Einwilligungen und einer nur mit Senden prüfen; Behördenübersicht zeigt nur den gespeicherten Brief; Lern-Dashboard zeigt Zahlen, Altbestand und Baseline v0"
    why_human: "Ende-zu-Ende-Bedienung im Browser"
  - test: "python sweep.py, python viewer.py, README lesen (Plan 01-09)"
    expected: "Deutsche Baseline-Seite erscheint im Lern-Dashboard; README ist verständlich und die Schnellstart-Befehle laufen"
    why_human: "sweep.py ruft das Modell auf (Kosten, API-Schlüssel); Verständlichkeit der README ist Urteilssache"
---

# Phase 1: Fundament, Verifikationsbericht

**Phasenziel:** Die App läuft ohne Pilot auf einer einzigen SQLite-Datenbank und einer deutschen Oberfläche mit drei Reitern, der Einwilligungs-Fehler ist behoben, und alle Fachfunktionen liegen in einem gemeinsamen Kern, den Web-App und spätere Zugänge aufrufen.
**Verifiziert:** 2026-12-19
**Status:** gaps_found
**Re-Verifikation:** Nein, erste Verifikation

## Zusammenfassung

Die fünf Roadmap-Erfolgskriterien sind im Code und in den Tests im Kern erfüllt. Zwei Punkte verhindern ein sauberes "bestanden":

1. **CR-01 (Critical, offen, bestätigt):** Die statische Route lässt UNC-Pfade durch. Ich habe die Pfadbildung selbst nachvollzogen (`PureWindowsPath('C:/x/web/static') / '//evil/share/x.css'` ergibt `\\evil\share\x.css`, unter Python 3.14.6; ich habe keinen Netzzugriff ausgelöst). Der Befund trifft keines der fünf Erfolgskriterien wörtlich, aber die Plan-Zusage "statische Dateien sicher ausliefern" (01-05, D-22) und die Windows-Zielplattform. Die Behebung ist klein und im Review fertig beschrieben. Ich werte ihn als Blocker für den Phasenabschluss, nicht für den Fortschritt der Demo-Arbeit: Er sollte vor dem Weitergehen geschlossen werden, kostet aber wenig.
2. **Echter Altbestand-Import steht aus** (bewusst, Datensicherheit). Der Mechanismus ist auf einer Wegwerfkopie belegt; auf `data/` ist es ein Handlungspunkt für die Nutzerin.

Alle 21 weiteren Review-Befunde (WR-01 bis WR-09, IN-01 bis IN-12) stehen auf `open`. Keiner davon widerlegt eine Roadmap-Wahrheit; sie sind unten als Warnungen eingeordnet.

## Beobachtbare Wahrheiten

| # | Wahrheit | Status | Beleg |
|---|----------|--------|-------|
| 1 | SC1: App startet, alle Tests grün; Pilot ist aus main entfernt und auf eigenem Branch erhalten | ✓ VERIFIZIERT | `python -m pytest -q` frisch ausgeführt: **143 passed in 36.62s**. `import app` gelingt. `services.py`, `mcp_server.py`, `requirements-mcp.txt` fehlen im Arbeitsbaum; `git ls-tree pilot/residence` enthält alle drei; `pilot/residence` und `origin/pilot/residence` zeigen auf `e12b7d66`. Grep nach services/mcp/fastmcp-Importen in `*.py`: keine Treffer. Rest in README nur als Verweis auf den Branch. |
| 2 | SC2: Deutsche Oberfläche mit drei Reitern; HTML/Skript im Brief erscheint als Text | ✓ VERIFIZIERT (visuelle Abnahme offen, siehe Mensch) | `base.html`: `lang="de"`, `nav` mit „Brief hochladen“, „Behördenübersicht“, „Lern-Dashboard“, `aria-current`. `select_autoescape(["html"])` in `app.py:47`; kein `|safe`/`Markup` in `web/` oder Python. `app.js` nutzt `textContent` für Meldungen; `innerHTML` nur für das serverseitig escapte Fragment. Tests grün: `test_three_tabs_in_german`, `test_result_fragment_escapes_letter_content`, `test_overview_escapes_letter_content`, `test_jinja_autoescape_contexts`. |
| 3a | SC3 (Teil 1): Alle Daten in `data/lotse.db`; keine Ergebnis-JSON/JSONL der App; Speichern atomar | ✓ VERIFIZIERT | `migrations/001_init.sql` legt `letter`, `corrections`, `usage` an; `db.connect` setzt WAL, `foreign_keys`, `busy_timeout`; `user_version` 1 auf der echten Datei. In den App-Modulen (`app.py`, `core.py`, `db.py`, `llm.py`, `pipeline.py`, `correct.py`, `import_memory.py`, `memory.py`, `ics.py`) gibt es keinen JSON/JSONL-Schreibpfad (Grep); `analysis.py` und `harness.py` schreiben nur für das Evaluationswerkzeug (D-25). Die Altdateien in `data/results`, `data/ics`, `data/usage.jsonl` sind vom 08.12. und wurden nicht erneuert. Alle Schreibvorgänge laufen über `db.tx` in `core.py`. Tests grün: `test_no_result_files_written`, `test_file_paths_removed`, `test_failed_save_is_rolled_back`, `test_failed_letter_save_is_rolled_back`, `test_model_never_called_inside_transaction`, `test_failed_migration_rolls_back_including_user_version`. |
| 3b | SC3 (Teil 2): Bestand aus `memory.db` ist importiert; zweiter Lauf ändert nichts | ⚠️ OFFEN (Mensch) | Mechanismus belegt: Auf einer Wegwerfkopie in `/tmp` lief `import_memory.py` dreimal: 1. Lauf `inserted 11`, 2. Lauf `inserted 0, skipped 11`, Trockenlauf `inserted 0`. Quelle byte-gleich (SHA-256 der Kopie = Original). Tests grün (`test_second_import_changes_nothing`, `test_import_is_atomic`, `test_import_does_not_modify_source`). **Aber** `data/lotse.db` enthält 0 Korrekturen; der Import auf `data/` wurde nicht ausgeführt. Der Plan-Check `"inserted": 0` auf `data/` schlägt deshalb absichtlich noch fehl. |
| 4 | SC4: Drei getrennte Einwilligungen; Senden abgelehnt ⇒ nichts geht raus; Speichern abgelehnt ⇒ kein Brieftext; Lernen abgelehnt ⇒ keine Korrektur; nie Foto oder Klartext in der DB | ✓ VERIFIZIERT | `core.normalize_consent` wirft vor `pipeline.analyze` (Modell) einen `ConsentError`. `letter`-Schema erzwingt per CHECK: `consent_send=1`, `consent_learn=1` nur mit `consent_store=1`, ohne Speichern alle Inhaltsspalten NULL; Trigger `trg_corrections_need_consent`. `correct_letter` prüft `consent_learn` vor jedem Schreibzugriff. `app.py` wertet Einwilligung nur bei exakt `"1"`. Tests: `test_consent_matrix` (alle 8 Kombinationen), `test_correct_without_learn_consent_stores_nothing`, `test_no_unmasked_text_in_db_bytes` (True/False), `test_missing_consent_defaults_to_refused`. **Mutationsprüfung** in einer Wegwerfkopie (Lern-Prüfung in `correct_letter` entfernt) ⇒ `test_correct_without_learn_consent_stores_nothing` wird rot (`IntegrityError: learning consent missing`); der Regressionstest ist also wirksam. Einschränkung: `test_photo_bytes_never_stored` ist schwach (WR-08); der Code selbst legt nur `masked_text` ab und löscht die Temp-Datei im `finally`. |
| 5 | SC5: Kernfunktion ohne Webserver aufrufbar, gleiches Ergebnis wie Web-App; `app.py` ohne SQL und Fachlogik | ✓ VERIFIZIERT | `app.py` importiert für Fachlogik nur `core` (plus `jinja2`/Standardbibliothek; im Offline-Zweig `conftest`, `sweep`, siehe WR-06). Kein SQL-Schlüsselwort. Tests grün: `test_app_has_no_sql_and_no_domain_imports`, `test_only_core_opens_write_transactions`, `test_letter_data_only_through_core`, `test_core_runs_without_server`, `test_core_matches_web`, `test_core_overview_without_server`, `test_core_dashboard_without_server`. CLI `pipeline.py`, `correct.py`, `import_memory.py` rufen `core.Lotse` auf. |
| 6 | Plan 01-05 / D-22: Statische Dateien werden sicher ausgeliefert | ✗ FEHLGESCHLAGEN (CR-01) | Die vier Traversal-Fälle aus dem Plan liefern 404 (Tests grün), aber `/static///host/share/x.css` wird zu einem UNC-Pfad und `resolve()` greift vor der Containment-Prüfung darauf zu. Nachvollzogen mit `PureWindowsPath`, ohne Netzzugriff. Siehe Lücken. |
| 7 | FUND-03: Nummerierte Migrationen über `PRAGMA user_version` | ✓ VERIFIZIERT | `db.migrate` führt `NNN_*.sql` je in eigener Transaktion mit Versionssprung aus; `test_fresh_db_has_schema_version_1`, `test_migrate_twice_is_noop`, `test_failed_migration_rolls_back_including_user_version` grün. |

**Punktestand:** 5/7 Wahrheiten verifiziert (Wahrheit 3b offen als Mensch-Handlung, Wahrheit 6 fehlgeschlagen). `behavior_unverified: 0`: Die verhaltensabhängigen Wahrheiten (Einwilligungs-Ablehnung, Rollback bei Fehler, Modellaufruf nie in einer Transaktion) haben je einen bestehenden, ausgeführten Test.

## Erforderliche Artefakte

| Artefakt | Erwartet | Status | Details |
|----------|----------|--------|---------|
| `core.py` | gemeinsamer Kern, einziger Schreibzugriff | ✓ VERIFIZIERT | 262 Zeilen, `start_letter`, `correct_letter`, `ics_for`, `overview`, `dashboard`, `import_legacy`, `record_usage`; von `app.py` und CLIs aufgerufen |
| `db.py` | Verbindung, `tx`, Migrationen | ✓ VERIFIZIERT | WAL, FK, `busy_timeout`, `BEGIN IMMEDIATE`, Rollback bei jeder Ausnahme |
| `migrations/001_init.sql` | Schema mit CHECK und Trigger | ✓ VERIFIZIERT | Alle Einwilligungsregeln im Schema |
| `web/templates/*.html` (5) | Vorlagen mit Autoescape | ✓ VERIFIZIERT | `base`, `upload`, `_result`, `overview`, `learn`; von `app.py` gerendert |
| `web/static/app.js`, `app.css`, `fonts/` | Oberfläche | ✓ VERIFIZIERT | Existenz und Verdrahtung; Optik nur durch Mensch prüfbar |
| `import_memory.py` | dünnes CLI | ✓ VERIFIZIERT | ruft nur `core.Lotse.open(...).import_legacy` |
| `viewer.py`, `README.md` | deutsche Baseline und Doku | ✓ VERIFIZIERT | `test_viewer_page_is_german`, `test_viewer_escapes_script_end_in_data` grün; README deutsch |
| `data/lotse.db` | Datenbank mit Altbestand | ⚠️ TEILWEISE | Schema vorhanden, Altbestand noch nicht importiert |

## Schlüsselverbindungen

| Von | Nach | Via | Status |
|-----|------|-----|--------|
| `app.py` `_create_letter` | `core.Lotse.start_letter` | `normalize_consent` zuerst, dann Analyse, dann `db.tx` | ✓ VERDRAHTET |
| `app.py` `_correct_letter` | `core.Lotse.correct_letter` | Route `/api/letters/<id>/korrektur` | ✓ VERDRAHTET |
| `app.py` GET-Routen | `core.overview`/`dashboard`/`ics_for` | `/uebersicht`, `/lernen`, `/ics/<id>` | ✓ VERDRAHTET |
| `llm.LLM.on_usage` | `core.Lotse.record_usage` | Rückruf in `Lotse.__init__` | ✓ VERDRAHTET |
| `import_memory.py` | `core.import_legacy` | `core.Lotse.open(...)` | ✓ VERDRAHTET |
| `app.py` `/static/` | `web/static` | `_static` | ✗ UNVOLLSTÄNDIG GESCHÜTZT (CR-01) |

## Datenfluss (Stufe 4)

| Artefakt | Datenvariable | Quelle | Echte Daten | Status |
|----------|---------------|--------|-------------|--------|
| `overview.html` | `letters` | `Lotse.overview()` SELECT auf `letter` mit `consent_store = 1` | ja | ✓ FLIESST |
| `learn.html` | `dashboard` | `Lotse.dashboard()` COUNT/SELECT auf `letter`, `corrections` | ja | ✓ FLIESST |
| `_result.html` | Ergebnis | `start_letter`-Rückgabe aus `pipeline.analyze` | ja | ✓ FLIESST |

## Verhaltens-Stichproben

| Verhalten | Befehl | Ergebnis | Status |
|-----------|--------|----------|--------|
| Gesamte Testsuite | `python -m pytest -q` | 143 passed in 36.62s | ✓ PASS |
| App importierbar | `python -c "import app"` | `import ok` | ✓ PASS |
| Import idempotent (Wegwerfkopie) | `import_memory.py` 3x auf Kopie | 11 / 0 / 0 (Trockenlauf) | ✓ PASS |
| Wächter-Mutation | Lern-Prüfung in Kopie entfernt, `pytest tests/test_consent.py -x` | 1 failed (rot wie erwartet) | ✓ PASS |
| UNC-Pfadbildung | `PureWindowsPath(...) / '//evil/share/x.css'` | `\\evil\share\x.css` | ✗ bestätigt CR-01 |

Schritt 7c (Probes): `scripts/*/tests/probe-*.sh` gibt es nicht; nicht anwendbar.

## Anforderungsabdeckung

Alle zehn Phasen-IDs stehen in den Plan-Frontmatter-Feldern und in REQUIREMENTS.md; es gibt keine verwaisten Anforderungen für Phase 1.

| Anforderung | Quellplan | Status | Beleg |
|-------------|-----------|--------|-------|
| FUND-01 | 01-01 | ✓ ERFÜLLT | Pilot entfernt, Branch erhalten, Tests grün |
| FUND-02 | 01-02, 01-03, 01-04, 01-07 | ✓ ERFÜLLT | Eine SQLite-Datei, keine App-JSON/JSONL (Ausnahme D-25 dokumentiert) |
| FUND-03 | 01-02, 01-04 | ✓ ERFÜLLT (Import auf `data/` offen) | Migrationen und Import-Skript belegt; echter Lauf ausstehend (Mensch) |
| FUND-04 | 01-02, 01-03, 01-04, 01-08 | ✓ ERFÜLLT | Rollback-Tests, `db.tx` nur im Kern |
| FUND-05 | 01-02, 01-05, 01-06, 01-07, 01-08 | ✓ ERFÜLLT | Vorlagen außerhalb von `app.py`, Autoescape |
| FUND-06 | 01-05, 01-07, 01-09 | ✓ ERFÜLLT (visuelle Abnahme offen) | Drei deutsche Reiter |
| FUND-07 | 01-02, 01-07, 01-08 | ✓ ERFÜLLT | Architekturwächter grün, Kern ohne Server |
| DATA-01 | 01-03, 01-06 | ✓ ERFÜLLT | Regressionstest wirksam (Mutationsprüfung) |
| DATA-02 | 01-03, 01-06 | ✓ ERFÜLLT | Matrix 8/8, Schema-CHECKs |
| DATA-03 | 01-03, 01-06 | ✓ ERFÜLLT | Nur `masked_text`; Byte-Test; Altbestand der echten `memory.db` enthält nach `privacy.mask` keine Abweichung (WR-03 ist hier nur latent) |

## Gefundene Anti-Muster

| Datei | Muster | Schwere | Auswirkung |
|-------|--------|---------|------------|
| `app.py:169` | UNC-Pfad vor Containment-Prüfung (CR-01) | 🛑 Blocker | Zugriff auf Fremdrechner, auslösbar durch fremde Seite |
| Debt-Marker `TBD`/`FIXME`/`XXX` | keine in den geänderten Dateien | ✓ | n/a |

Warnungen aus `01-REVIEW.md`, von mir nicht erneut einzeln nachgeprüft, aber nicht im Widerspruch zu meinen Funden; keine widerlegt eine Roadmap-Wahrheit:

- **WR-01** (ungültiges Datum wird als „keine Frist“ gespeichert) und **WR-02** (Korrektur wirkt nicht auf `.ics` und Übersicht) sind **fachlich relevant** für Phase 2, wo Fristen und Kalender zentral werden. Vor Phase 2 beheben oder bewusst verschieben.
- **WR-03** (Import maskiert `right`/`wrong` nicht): für den vorhandenen Bestand ohne Auswirkung (0 Abweichungen nach `privacy.mask`), aber als Härtung sinnvoll.
- **WR-04, WR-05, WR-07**: Bedienbarkeit unter Windows (Verbindungsabbruch bei früher Ablehnung, einfädiger Server ohne Timeout, Browser vor Bind). **Sie können die Demo am 05.01.2027 stören**, auch ohne Sicherheitsfolge.
- **WR-06, WR-08, WR-09**: Testqualität und Offline-Modus hängen an `tests/conftest.py` und pytest.
- IN-01 bis IN-12: Hinweise, kein Handlungsdruck.

## Mensch-Verifikation erforderlich

Die fünf Punkte stehen im Frontmatter unter `human_verification` (Import auf `data/`, Gestaltung, Einwilligungsdialog mit Kamera, Reiter durchklicken, `sweep.py`/`viewer.py`/README). Sie sind aus den `<human-check>`-Blöcken der Pläne 01-05, 01-06, 01-07 und 01-09 sowie dem aufgeschobenen Import aus Plan 01-04 zusammengestellt.

## Lückenzusammenfassung

**Lücke 1, Blocker (CR-01):** `_static` in `app.py` muss absolute, UNC- und Laufwerkspfade ablehnen, bevor `resolve()` aufgerufen wird, und `tests/test_design.py` braucht drei zusätzliche Fälle. Kleine Änderung, Fix-Entwurf liegt im Review. Danach gilt Wahrheit 6 als erfüllt.

**Lücke 2, Handlung der Nutzerin:** Den echten Altbestand-Import auf `data/lotse.db` ausführen (Trockenlauf, Import, zweiter Trockenlauf). Das ist kein Codefehler, aber Erfolgskriterium 3 verlangt den importierten Bestand.

Empfehlung: Lücke 1 per `/gsd-plan-phase --gaps` oder als kleiner Schnellauf schließen und dabei WR-01 und WR-02 mitnehmen, dann die Mensch-Prüfpunkte abarbeiten. Die Disposition der 22 Review-Befunde steht noch komplett auf `open` und sollte vor Phasenende entschieden werden.

---

_Verifiziert: 2026-12-19_
_Verifizierer: Claude (gsd-verifier)_
