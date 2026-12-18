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

Wird vom Planer pro Task ergänzt. Ausgangsbasis aus der Recherche:

| Anforderung | Verhalten | Testtyp | Automatisiertes Kommando | Datei vorhanden | Status |
|---------|-----------|-----------|-------------------|-------------|--------|
| FUND-01 | Pilotdateien und -importe weg, Branch `pilot/residence` enthält `services.py` | Unit + Skript | `pytest -q tests/test_pilot_removed.py` | ❌ W0 | ⬜ pending |
| FUND-02 | Nach `start_letter` keine Dateien außer `lotse.db*`, `gold/letters.jsonl` byte-gleich | Integration | `pytest -q tests/test_core.py::test_no_result_files_written` | ❌ W0 | ⬜ pending |
| FUND-03 | Migration idempotent, Rollback inkl. `user_version`, Import idempotent mit `created_at` | Unit | `pytest -q tests/test_db.py` | ❌ W0 | ⬜ pending |
| FUND-04 | Fehler mitten im Speichern hinterlässt keinen Teilzustand | Unit | `pytest -q tests/test_db.py::test_failed_save_is_rolled_back` | ❌ W0 | ⬜ pending |
| FUND-05 | `<script>` aus Brief erscheint escaped, kein `\|safe`, kein Inline-Skript | Integration | `pytest -q tests/test_web.py` | ❌ W0 | ⬜ pending |
| FUND-06 | Drei deutsche Reiter mit Leerzuständen, `lang="de"` | Integration | `pytest -q tests/test_web.py::test_three_tabs_in_german` | ❌ W0 | ⬜ pending |
| FUND-07 | Kern ohne Server = Web-Ergebnis; `app.py` ohne SQL/Fachlogik (AST) | Integration + Architektur | `pytest -q tests/test_core.py::test_core_matches_web tests/test_core.py::test_app_has_no_sql_and_no_domain_imports` | ❌ W0 | ⬜ pending |
| DATA-01 | `learn=0` ⇒ keine Korrektur, kein Gold-Eintrag | Unit | `pytest -q tests/test_consent.py tests/test_offline.py::test_correction_with_and_without_consent` | ❌ W0 | ⬜ pending |
| DATA-02 | Einwilligungsmatrix, `send=0` ⇒ kein Modellaufruf | Unit | `pytest -q tests/test_consent.py` | ❌ W0 | ⬜ pending |
| DATA-03 | Kein Rohmuster in `lotse.db`/`-wal`, keine Foto-Bytes | Integration | `pytest -q tests/test_consent.py::test_no_unmasked_text_in_db_bytes` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave-0-Anforderungen

- [ ] `tests/test_db.py`: Migration, Idempotenz, Rollback, Import (synthetische Alt-DB), Atomarität
- [ ] `tests/test_consent.py`: Matrix, DB-Bytes, Defaulting
- [ ] `tests/test_core.py`: Kern ohne Server, Gleichheit mit Web, keine Dateien, AST-Architekturtest
- [ ] `tests/test_web.py`: Reiter, Escaping, Leerzustände, Eingabeprüfung
- [ ] `tests/test_pilot_removed.py`: Dateien und Referenzen
- [ ] `tests/conftest.py`: Fixtures `lotse`, Alt-DB-Fabrik, `isolated` mit DB-Pfad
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
