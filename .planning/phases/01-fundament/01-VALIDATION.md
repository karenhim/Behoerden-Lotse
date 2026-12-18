---
phase: "01"
slug: "fundament"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-18"
---

# Phase 01 — Validierungsstrategie

> Validierungsvertrag pro Phase für Rückmeldungen während der Ausführung. Quelle: `01-RESEARCH.md` § Validation Architecture.

---

## Testinfrastruktur

| Eigenschaft | Wert |
|----------|-------|
| **Framework** | pytest 9.2.0, Python 3.14.6 |
| **Konfigurationsdatei** | keine (Pfad-Setup in `tests/conftest.py`) |
| **Schnelllauf** | `.venv\Scripts\python.exe -m pytest -q tests/test_db.py tests/test_consent.py tests/test_core.py -x` |
| **Volllauf** | `.venv\Scripts\python.exe -m pytest -q` |
| **Geschätzte Laufzeit** | ca. 20 Sekunden (Ist: 15 passed in ca. 18 s) |

---

## Abtastrate

- **Nach jedem Task-Commit:** Schnelllauf der berührten Testdateien
- **Nach jeder Welle:** Volllauf
- **Vor `/gsd-verify-work`:** Volllauf grün, `git show pilot/residence:services.py` erfolgreich
- **Maximale Rückmeldezeit:** 30 Sekunden

Arbeitsweise (siehe `.claude/CLAUDE.md`): Der Executor arbeitet mit `superpowers:test-driven-development` (Test zuerst rot) und meldet eine Aufgabe erst nach `superpowers:verification-before-completion` (frisch ausgeführtes Kommando samt Ausgabe in der SUMMARY) als fertig.

---

## Prüfkarte pro Aufgabe

Vom Planer am 18.12.2026 ergänzt (7 Pläne, 17 Aufgaben). Alle Kommandos laufen aus dem Repo-Wurzelverzeichnis mit dem `python` des Projekt-venv.

| Aufgabe | Plan | Welle | Anforderung | Verhalten | Testtyp | Automatisiertes Kommando | Datei vorhanden | Status |
|---------|------|-------|-------------|-----------|---------|--------------------------|-----------------|--------|
| 01-01-01 | 01 | 1 | FUND-01 | Pilot weg aus main, auf `pilot/residence` erhalten, `MCP.md`, Umbenennung | Unit + Skript | `python -m pytest -q tests/test_pilot_removed.py` | ❌ W0 (in der Aufgabe) | ⬜ pending |
| 01-01-02 | 01 | 1 | FUND-01 | Paketprüfung jinja2/markupsafe/pypdf (blockierend, menschlich) | Checkpoint | — (Freigabe „freigegeben“) | — | ⬜ pending |
| 01-01-03 | 01 | 1 | FUND-01 | jinja2 installiert, pypdf-Spanne nach D-16, PDF-Textebene ohne Modell | Unit | `python -m pytest -q` | ✅ | ⬜ pending |
| 01-02-01 | 02 | 2 | FUND-02, FUND-03, FUND-04, FUND-05, FUND-07 | Tracer: Upload → Kern → `lotse.db` → deutsches Fragment; Ablehnung ohne Senden | Ende-zu-Ende | `python -m pytest -q tests/test_web.py -x` | ❌ W0 (in der Aufgabe) | ⬜ pending |
| 01-02-02 | 02 | 2 | FUND-07, FUND-04, FUND-05 | AST-Architektur, Kern = Web, kein Modellaufruf in Transaktion, Escaping, D-12 | Architektur | `python -m pytest -q tests/test_core.py tests/test_web.py` | ❌ W0 (in der Aufgabe) | ⬜ pending |
| 01-03-01 | 03 | 3 | DATA-02, DATA-03 | Einwilligungsmatrix, D-23, Schema-CHECKs, Byte-Test `lotse.db`/`-wal`, Foto-Bytes | Unit + Integration | `python -m pytest -q tests/test_consent.py` | ❌ W0 (in der Aufgabe) | ⬜ pending |
| 01-03-02 | 03 | 3 | DATA-01, FUND-04 | Korrektur nur mit Lern-Einwilligung, atomar, kein Gold-Schreiben | Unit | `python -m pytest -q tests/test_consent.py tests/test_offline.py::test_correction_with_and_without_consent` | ❌ W0 (in der Aufgabe) | ⬜ pending |
| 01-03-03 | 03 | 3 | FUND-02 | Keine Ergebnisdateien, CLI über Kern, `pilot_stats` aus DB, `.ics` bei Abruf, ICS-Injection | Integration | `python -m pytest -q tests/test_core.py tests/test_offline.py` | ❌ W0 (in der Aufgabe) | ⬜ pending |
| 01-04-01 | 04 | 3 | FUND-03, FUND-04 | Migration idempotent, Rollback inkl. `user_version`, Pragmas, `db.tx`, Trigger | Unit | `python -m pytest -q tests/test_db.py` | ❌ W0 (in der Aufgabe) | ⬜ pending |
| 01-04-02 | 04 | 3 | FUND-03 | Import idempotent, `origin='legacy'`, Quelle nur lesend, atomar; echter Import zweimal | Unit + Skript | `python -m pytest -q tests/test_import.py`; zweiter echter Lauf meldet `"inserted": 0` | ❌ W0 (in der Aufgabe) | ⬜ pending |
| 01-05-01 | 05 | 3 | FUND-05 | Statische Dateien nur aus `web/static`, Pfadschutz, Public Sans lokal | Integration | `python -m pytest -q tests/test_design.py` | ❌ W0 (in der Aufgabe) | ⬜ pending |
| 01-05-02 | 05 | 3 | FUND-06 | Farben D-07, Kontrast ≥ 4,5:1, `:focus-visible`, keine fremden URLs | Unit + Integration | `python -m pytest -q tests/test_design.py` | ❌ W0 (in der Aufgabe) | ⬜ pending |
| 01-06-01 | 06 | 4 | DATA-03, DATA-02 | Host/Origin/`X-Lotse`, 411/400/413, ungültige Einwilligung = nein, Temp-Datei immer gelöscht | Integration | `python -m pytest -q tests/test_web.py` | ✅ | ⬜ pending |
| 01-06-02 | 06 | 4 | DATA-02, DATA-01 | Drei unangekreuzte Kästchen, Lernen gesperrt ohne Speichern, Kamera, Sprache, Korrektur-Route | Integration | `python -m pytest -q tests/test_web.py tests/test_core.py` | ✅ | ⬜ pending |
| 01-07-01 | 07 | 5 | FUND-06, FUND-05 | Drei Reiter, Behördenübersicht nur gespeicherte Briefe, Leerzustand, Escaping | Integration | `python -m pytest -q tests/test_web.py -k "tabs or overview"` | ✅ | ⬜ pending |
| 01-07-02 | 07 | 5 | FUND-06, FUND-07, FUND-02 | Lern-Dashboard, Altbestand getrennt, Baseline v0 im Sandbox-iframe, `.ics`-Download | Integration | `python -m pytest -q tests/test_web.py -k "learn_tab or dashboard or baseline or ics_download"` | ✅ | ⬜ pending |
| 01-07-03 | 07 | 5 | FUND-06 | Deutsche Baseline-Seite, deutsche README | Unit + Skript | `python -m pytest -q tests/test_viewer.py` | ❌ W0 (in der Aufgabe) | ⬜ pending |

Abdeckung je Anforderung: FUND-01 (01-01-01..03), FUND-02 (01-02-01, 01-03-03, 01-07-02), FUND-03 (01-02-01, 01-04-01, 01-04-02), FUND-04 (01-02-01, 01-03-02, 01-04-01), FUND-05 (01-02-01, 01-02-02, 01-05-01, 01-07-01), FUND-06 (01-05-02, 01-07-01..03), FUND-07 (01-02-01, 01-02-02, 01-07-02), DATA-01 (01-03-02, 01-06-02), DATA-02 (01-03-01, 01-06-01, 01-06-02), DATA-03 (01-03-01, 01-06-01).

Hinweis: „❌ W0 (in der Aufgabe)“ heißt, die Testdatei entsteht als erster Schritt derselben Aufgabe (Test zuerst rot). Der Rollback-Test für FUND-04 heißt `tests/test_consent.py::test_failed_save_is_rolled_back` (nicht in `test_db.py`).

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave-0-Anforderungen

- [ ] `tests/test_db.py` (01-04-01): Migration, Idempotenz, Rollback, Pragmas, Trigger
- [ ] `tests/test_import.py` (01-04-02): Import mit synthetischer Alt-DB, Idempotenz, Atomarität
- [ ] `tests/test_consent.py`: Matrix, DB-Bytes, Defaulting
- [ ] `tests/test_core.py`: Kern ohne Server, Gleichheit mit Web, keine Dateien, AST-Architekturtest
- [ ] `tests/test_web.py` (ab 01-02-01): Tracer, Escaping, Eingabeprüfung, Einwilligungsdialog, Reiter, Leerzustände
- [ ] `tests/test_design.py` (01-05-01): statische Dateien, Kontrast, Fokus
- [ ] `tests/test_viewer.py` (01-07-03): deutsche Baseline-Seite
- [ ] `tests/test_pilot_removed.py`: Dateien und Referenzen
- [ ] `tests/conftest.py`: Fixtures `lotse`, `web` (01-02-01), `letter_file` (01-03-01); Alt-DB-Fixture `legacy_db` liegt in `tests/test_import.py`
- [ ] `tests/test_offline.py`: Einwilligungstest umschreiben, ICS-Injection- und PDF-Test ergänzen
- [ ] `pip install -r requirements.txt` (jinja2) nach `checkpoint:human-verify`

---

## Nur manuell

| Verhalten | Anforderung | Warum manuell | Prüfschritte |
|----------|-------------|------------|-------------------|
| Optik wie Präsentation (Public Sans, #B3131B) | FUND-06 | visuell | Drei Reiter öffnen, mit Foliensatz vergleichen |
| Tastaturbedienung, sichtbarer Fokus, Kontrast | FUND-06 | Wahrnehmung | Mit Tab durch alle Reiter navigieren |
| Handy-Ansicht und Kamera-Upload | FUND-06 | Gerät nötig | Auf dem Handy öffnen, Foto hochladen |
| Echt-Lauf mit API-Schlüssel | FUND-07 | kostet Geld, nicht reproduzierbar | Einen erfundenen Brief mit echtem Modell analysieren |

---

## Freigabe

- [ ] Alle Aufgaben haben `<automated>`-Prüfung oder Wave-0-Abhängigkeit
- [ ] Keine 3 aufeinanderfolgenden Aufgaben ohne automatische Prüfung
- [ ] Wave 0 deckt alle MISSING-Verweise ab
- [ ] Keine Watch-Modus-Flags
- [ ] Rückmeldezeit < 30 s
- [ ] `nyquist_compliant: true` im Frontmatter gesetzt

**Freigabe:** ausstehend
