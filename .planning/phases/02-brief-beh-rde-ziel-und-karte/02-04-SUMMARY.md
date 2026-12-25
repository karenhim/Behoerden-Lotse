---
phase: 02-brief-beh-rde-ziel-und-karte
plan: "04"
status: complete
subsystem: speicherung-und-bestaetigung
tags: [sqlite, migration, atomarer-abschluss, bestaetigung, bafoeg]
requires: ["02-01", "02-02"]
provides: [Schema 002 (additiv), Lotse.review_state/open_review/review_letter/confirm_letter, Routen /review und /confirm, Abschlussansicht im Upload-Fragment]
affects: [02-05, 02-06, 02-07, 02-08]
tech-stack:
  added: []
  patterns: [ein Transaktionsbesitzer (db.tx), Original und Version serverseitig, Statusableitung statt Rückfüllung]
key-files:
  created: [migrations/002_case_review.sql, tests/test_review.py, web/templates/_review_form.html, web/templates/_confirmed.html]
  modified: [core.py, app.py, web/static/app.js, web/templates/_result.html, web/templates/overview.html, tests/conftest.py, tests/test_db.py, tests/test_web.py]
key-decisions:
  - "Speicherentscheidung (Karen, 25.12.2026, Aufgabe 1): additive Migration mit getrennten Bestätigungsdaten. Rückweg nach der ersten echten Bestätigung nur über eine Sicherung (Sicherung vom 19.12. liegt vor)."
  - "Altbestand wird nicht zurückgefüllt: ein gespeicherter Brief ohne Karte gilt als legacy_unreviewed. Bestehende Lernkorrekturen sind keine Kartenbestätigung."
  - "Drei Prüfpunkte heißen summary, authority, goal; eine bestätigte Änderung am Original wird pro Bereich als touched festgehalten (Grundlage für 02-07)."
  - "Die alte Einzelkorrektur über die Web-Route ist für Briefe mit Entwurf gesperrt (409). Kern und CLI (correct_letter) bleiben unverändert und einwilligungsgeprüft."
requirements-completed: [BRIEF-02, ZUORD-03, ZUORD-04, LERN-02]
duration: 1 h
completed: 2026-12-25
plan_head_before: 0ba816521c7cafb1c843a66753f08568f594f4f6
plan_head_after: 4b12a05e7d65e56e821695d2c172eedb4899ceca
actuals:
  tokens: 20700
  tasks: 2
  commits: 2
---

# Phase 2, Plan 04 – Bestätigte Karte, additives Schema und atomarer Kernabschluss

Ein gespeicherter Brief wird erst durch einen bewussten Klick zur Karte. Das Upload-Fragment zeigt eine Abschlussansicht mit sichtbaren Endwerten und dem Knopf „Zusammenfassung und Zuordnung bestätigen“. Der Kern schreibt Antrag, Karte, Aufgaben und Belege in genau einer `db.tx`, oder gar nichts. Altbestand und abgebrochene Entwürfe behalten ihren tatsächlichen Status.

## Speicherentscheidung (Aufgabe 1, bereits entschieden)

Karen wählte am 25.12.2026 **„additiv“**: Migration 002 legt nur neue Tabellen an und verändert keine Zeile aus Schema 001. Der Rückweg zur alten App nach den ersten echten Bestätigungen führt nur über die Sicherung (vom 19.12. vorhanden), weil Schema 001 Anträge, Karten und Belege nicht darstellen kann. Der Rückweg ist in `test_backup_restore_roundtrip_with_wal` an einer Kopie belegt. Gegen `data/` des Hauptverzeichnisses wurde nichts ausgeführt; `data/backup/` blieb unberührt.

## Was gebaut wurde

- **Schema 002** (`migrations/002_case_review.sql`): `review_draft` (unveränderliche Originalanalyse per Trigger, Bearbeitungsstand, Version, Status, Herkunft), `application` (eindeutig je Behörde nach normalisiertem Namen), `confirmed_card` (eine je Entwurf und je Brief), `card_task` (mit Empfangsstatus), `card_evidence` (Rolle, Quellbrief, Briefdatum, Textspanne), `learning_event` (eindeutig je Karte und Prüfpunkt, Lernfreigabe und Brief-Karten-Zugehörigkeit per Trigger). Entwürfe gibt es nur mit Speicherfreigabe (Trigger). Keine Fotos oder Originaldateien.
- **Kern** (`core.py`): `review_state`, `open_review` (bietet die Prüfung für Altbriefe aus dem geschwärzten Inhalt an), `review_letter` (quittierte Teiländerung, serverseitig beobachtet), `confirm_letter` (lädt Original, Einwilligung und Version selbst, validiert, schreibt alles in einer Transaktion). Identische Wiederholung liefert dieselbe Karte, abweichender Zweitabschluss, veraltete Version und Namenskollision liefern `ConflictError` mit dem aktuellen Stand. Alle Freitexte laufen vor der Speicherung durch `privacy.mask`.
- **Web** (`app.py`, Vorlagen, `app.js`): `POST /api/letters/{id}/review` und `/confirm` hinter `_guard`, X-Lotse, Body-Limit (50 000 Byte), Prüfung der Entwurfs-ID und Version. Der Browser schickt nur Endwerte, Entwurfs-ID und Versionskennung. Knopf während der Anfrage gesperrt; 409 ersetzt die Ansicht durch den aktuellen Stand. Vor der Bestätigung gibt es keinen Kalenderlink. Nach der Bestätigung führt ein Link zur Behördenübersicht. Ohne Speicherfreigabe bleibt es beim flüchtigen Ergebnis.
- **Übersicht**: neue Spalte „Status“ (Bestätigt mit Behörde und Antrag / Nicht bestätigt / Altbestand, nicht geprüft).

## Rot-/Grün-Belege

| Schritt | Kommando | Ergebnis |
|---|---|---|
| Baseline vor Beginn | `.venv\Scripts\python.exe -m pytest -q tests` | 182 passed in 50.78s |
| Rot Aufgabe 2 (Schema und Kern) | `pytest -q tests/test_db.py tests/test_review.py` | 44 failed, 8 passed. Gründe: `no such table: review_draft/confirmed_card/application`, `'Lotse' object has no attribute 'review_state'`, `assert [1] == [1, 2]` (fehlende Funktion, keine Tippfehler) |
| Grün Aufgabe 2 | dasselbe Kommando | 52 passed in 2.45s |
| Rot Aufgabe 3 (Web) | `pytest -q tests/test_review.py tests/test_web.py` | 13 failed, 75 passed (Fragment ohne Bestätigungsformular, Route fehlt, Kalenderlink noch vorhanden, Einzelkorrektur nicht gesperrt) |
| Grün Aufgabe 3 | dasselbe Kommando | 88 passed in 29.41s |
| Abschluss, frisch | `pytest -q tests` | **237 passed in 55.69s** (Baseline 182, dazu 55 neue Fälle) |
| Gezielt, frisch | `pytest -q tests/test_db.py tests/test_review.py tests/test_web.py` | 103 passed in 29.83s |
| JS-Syntax | `node --check web/static/app.js` | ohne Fehler |
| Echter Prozess | `python app.py --offline --db <Scratch-DB>`: Upload, zweimal identisch bestätigen, Übersicht | 200/200/200, kein ics-Link vor Bestätigung, in der DB genau 1 Karte |

## Vorher-/Nachher-Befund an Altzeilen, user_version und Fremdschlüsseln

Echte temporäre Schema-001-Datenbank (`tests/conftest.py::make_legacy_db`, Aufruf mit Skript im Scratchpad): ein gespeicherter Brief mit Lernkorrektur, ein ungespeicherter Brief, eine Legacy-Korrektur, eine Kostenzeile.

```
VORHER          user_version=1 letter=2 corrections=2 usage=1 foreign_keys=1 foreign_key_check=[]
NACHHER (Lauf 1) user_version=2 letter=2 corrections=2 usage=1 altzeilen_identisch=True foreign_keys=1 foreign_key_check=[]
                 neue Tabellen leer: review_draft 0, application 0, confirmed_card 0, card_task 0, card_evidence 0, learning_event 0
NACHHER (Lauf 2) user_version=2 letter=2 corrections=2 usage=1 altzeilen_identisch=True foreign_keys=1 foreign_key_check=[]
```

- Zweiter Lauf ändert weder Zeilen noch `sqlite_master` (`test_migration_002_keeps_every_legacy_row_and_is_idempotent`).
- Eine injizierte fehlerhafte 002 (echter Inhalt plus fehlerhafte letzte Anweisung) lässt Zeilen, Tabellen und `user_version` auf dem Stand 1 (`test_failing_002_leaves_legacy_data_and_version_untouched`). Ein fehlerhaftes 003 auf der echten Folge 001, 002 lässt `user_version` bei 2.
- Backup mit SQLite-Backup-API bei ungecheckpointeter WAL-Datei (`-wal` > 0 Byte), anschließende Migration mit neuen Daten, Restore aus der Sicherung: Zeilen und `user_version` wie vorher, keine Phase-2-Tabellen; erneute Migration der Kopie ergibt wieder Version 2 (`test_backup_restore_roundtrip_with_wal`).
- Altbestand erscheint nicht als bestätigt: Status `legacy_unreviewed`, keine Karte, keine Lernereignisse; die vorhandene Lernkorrektur bleibt unberührt (`test_legacy_letter_stays_unreviewed_until_the_review_is_confirmed`, `test_legacy_correction_is_not_a_card_confirmation`).

## Nachweis der Verhaltensanforderungen

- Vor dem Bestätigen existiert keine Karte (Kern und HTTP).
- Zwei Verbindungen: vor der Bestätigung 0 Zeilen, danach Antrag, Karte, Aufgabe und alle 5 Belege vollständig. Ein per Trigger injizierter Fehler beim Belegschreiben (nach Antrag, Karte, Aufgabe) hinterlässt in beiden Verbindungen nichts, Entwurf bleibt offen und unverändert; nach Entfernen des Defekts gelingt derselbe Aufruf.
- Doppelklick und verlorene Antwort: identische Wiederholung liefert dieselbe Karte, 1 Karte. Abweichender Zweitabschluss (auch aus zweiter Sitzung) ergibt 409 mit aktuellem Stand.
- Gefälschte Eingaben (unbekannte Bereiche, Original, Ereignistyp, Einwilligung, fremde Entwurfs-ID, fremder oder behördenfremder Antrag, ungültiges Datum, überlange Texte, falsche Typen) werden vor jedem Schreiben abgewiesen. Vorauswahl genügt nicht: ohne POST bleibt der Entwurf offen; das Formular enthält kein vorangekreuztes Feld.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Zwei neue Teilvorlagen statt nur `_result.html`**
- **Found during:** Aufgabe 3
- **Issue:** Der 409-Pfad muss die Abschlussansicht ohne den gesamten Ergebniskontext neu rendern; der bestätigte Zustand braucht eine eigene Ansicht.
- **Fix:** `web/templates/_review_form.html` (vom Ergebnis-Fragment eingebunden) und `web/templates/_confirmed.html`.
- **Files modified:** web/templates/_review_form.html, web/templates/_confirmed.html
- **Commit:** 4b12a05

**2. [Rule 2 - Missing critical] Statusanzeige in der Übersicht**
- **Found during:** Aufgabe 3
- **Issue:** „Als ungeprüfter Altbestand erkennbar“ und unterscheidbare Statuswerte brauchen eine sichtbare Stelle, sonst bliebe die Unterscheidung unsichtbar. `overview.html` stand nicht in `files_modified`.
- **Fix:** Spalte „Status“; `Lotse.overview()` liefert `status`, `authority`, `application`. Die gruppierte Übersicht bleibt Plan 02-06.
- **Files modified:** web/templates/overview.html, core.py
- **Commit:** 4b12a05

**3. [Rule 3 - Blocking] Testhilfen in `tests/conftest.py`**
- **Issue:** Die echte Schema-001-Datenbank mit Altzeilen wird in `test_db` und `test_review` gebraucht.
- **Fix:** `make_legacy_db`, `snapshot_rows` und Fixture `legacy_db` in `tests/conftest.py`.
- **Commit:** 0642077

Die im Plan vorgesehenen Anpassungen bestehender Erwartungen (Version 1 auf 2, fehlerhafte Folgemigration als 003, Kalenderlink im Fragment, altes Korrekturformular) sind umgesetzt und keine ungeplanten Abweichungen.

## Offene Punkte für Folgepläne

- **02-05:** Behördenliste, semesterbasierter Antragsvorschlag und „Ändern“ je Bereich. Bis dahin ist der Behördenvorschlag der geschwärzte Absender und der Antragsname „BAföG-Antrag“. Bei Briefen ohne Beleg (z. B. Alt-Stand oder Modell ohne Karte) ist das Ziel leer und muss eingegeben werden. Die Datumsprüfung gegen das Zitat bei geändertem Datum fehlt noch: ein geändertes Datum wird mit `deadline_basis = 'unevidenced'` gespeichert.
- **02-06:** Der alte Link `/ics/{id}` liefert weiterhin aus dem KI-Vorschlag; er wird mit dem Export aus bestätigten Fristen ersetzt (Plan 02-06 benennt das ausdrücklich). Aus der Vorschau ist der Link entfernt.
- **02-07:** `learning_event` existiert mit Eindeutigkeit und Einwilligungs-Triggern. Das Produkt schreibt noch nicht hinein (`learning_event` bleibt nach jeder Bestätigung leer, getestet).
- Ein DOM-Test im echten Browser (Fokus nach 409, Formularzustand) war ohne Browserwerkzeug nicht möglich. Geprüft sind JS-Syntax, die ausgelieferte Datei, die Server-Fragmente und ein echter HTTP-Lauf. Der Browserdurchlauf gehört zum manuellen Teil von 02-08.

## Known Stubs

Keine Stubs, die das Planziel verhindern. Bekannte Platzhalter-Defaults (Behörde = Absender, Antrag „BAföG-Antrag“) sind oben bei 02-05 dokumentiert.

## Threat Flags

Keine neue Angriffsfläche außerhalb des Plan-Bedrohungsmodells. Die neuen POST-Routen unterliegen T-02-06 und T-02-08 (Guard, X-Lotse, Body-Limit, Entwurfs-ID und Version, serverseitiges Original).

## Self-Check: PASSED

- Gefunden: migrations/002_case_review.sql, tests/test_review.py, web/templates/_review_form.html, web/templates/_confirmed.html
- Commits 0642077 (Schema und Kern) und 4b12a05 (Web) liegen auf dem Zweig; `git status` war nach Aufgabe 3 sauber.
- `pytest -q tests`: 237 passed (frisch, 55.69s). STATE.md und ROADMAP.md wurden nicht verändert.
