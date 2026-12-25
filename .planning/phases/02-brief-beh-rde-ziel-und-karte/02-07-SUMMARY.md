---
phase: 02-brief-beh-rde-ziel-und-karte
plan: "07"
status: complete
subsystem: learning
tags: [lernereignisse, holdout, einwilligung, bestaetigung]
requires: ["02-02", "02-04", "02-05", "02-06"]
provides: [Lernereignisse je Prüfpunkt im Abschlusscommit, Ausschluss des eingefrorenen Testteils an allen Lernzugängen]
affects: [02-08]
tech-stack:
  added: []
  patterns: [Einwilligung aus gespeicherter Zeile, Ereignisse in derselben Transaktion wie die Karte, Inhaltsfilter an Schreib- und Abrufwegen]
key-files:
  created: []
  modified: [core.py, memory.py, seed_memory.py, correct.py, app.py, tests/test_gold_split.py, tests/test_consent.py, tests/test_review.py]
key-decisions:
  - "Keine Migration 003: die Ereignisse nutzen die Tabelle learning_event aus Schema 002."
  - "Reservierte Briefe werden an allen Lernzugängen ausgeschlossen (Memory.add, Memory.all/search, Seed, Legacy-Import, Einzelkorrektur) und erzeugen beim Abschluss keine Ereignisse. Die Karte bleibt möglich."
  - "Ereignistyp je Bereich: Endwert ungleich Original = corrected; gleich, aber im Kern eine Änderung quittiert = confirmed_after_edit; sonst confirmed_unchanged. Beim Antrag zählt nur eine Abweichung vom ursprünglichen Vorschlag und vom angezeigten Vorschlag (wie review_state)."
  - "Der angezeigte Antragsvorschlag wird vor dem Schreiben der Karte berechnet. Danach würde der gerade angelegte Antrag das Semester tragen und einen Gleichstand erzeugen."
duration: 95 min
completed: 2026-12-25
plan_head_before: 817b79d0358a656e2381efcbecf8f834984f9e68
plan_head_after: 6f4b16e86457fd0408729f1e301d32caebf29fe3
actuals:
  tokens: 9600
  tasks: 2
  commits: 5
---

# Phase 2, Plan 07 – Lernereignisse und Schutz des Testteils

Ein gültiger Abschluss mit gespeicherter Lernfreigabe schreibt jetzt genau drei Zeilen in `learning_event` (summary, authority, goal), in derselben Transaktion wie Karte, Aufgaben und Belege. Der eingefrorene BAföG-Testteil bleibt an jedem Zugang zum Lernen ausgeschlossen. Der Freeze-Commit `eeda78d` und das unveränderte Manifest sind aus Git geprüft (`git merge-base --is-ancestor`, Byte-Vergleich von `split.json` und `letters.jsonl` gegen den Commit; als Test `test_freeze_commit_and_manifest_come_before_any_learning_writer` festgehalten).

## Aufgabe 1: Eingefrorene Vorgänge an allen Lernzugängen ausschließen

- `Memory.add` lehnt reservierte Texte per `bafoeg_holdout.is_holdout` ab und meldet `False`.
- `Memory.all` (damit auch `search` und die Regelentwicklung über `reflection`) liefert reservierte Zeilen aus Altbestand nicht aus. Die Zeilen bleiben unverändert in der Datei.
- `seed_memory.seed` zählt nur tatsächlich gespeicherte Zeilen.
- `Lotse.import_legacy` überspringt reservierte Zeilen, auch im Probelauf. Die Rückgabeform bleibt gleich, reservierte Zeilen zählen als `skipped`.
- `Lotse.correct_letter` meldet bei einem reservierten Brief `saved: False` mit `RESERVED_MESSAGE`, setzt weder `corrected_at` noch schreibt es eine Korrektur. CLI (`correct.py`) gibt die Meldung aus und endet mit Code 1. Der Web-Weg antwortet 409.
- Entwicklungsbriefe mit gleichem Anfang (`D1` gegen `E1`, erste 40 Zeichen gleich) bleiben nutzbar.

## Aufgabe 2: Lernereignisse aus quittierter Bearbeitung und gemeinsamer Bestätigung

- `confirm_letter` liest die Einwilligung aus der gespeicherten Briefzeile und prüft den Testteil über den Inhaltsfingerabdruck. Original, quittierte Bearbeitungen und Endwerte stammen aus Entwurf und validierten Endwerten, nie aus dem Browser. Unbekannte Felder (`original`, `event_type`, `consent_learn`, `letter_id`, `learning_events`) lehnt die bestehende Validierung ab. Das ist ergänzend getestet.
- Gespeichert werden je Bereich geschwärzter Text vorher und nachher als kanonisches JSON (Absender, Ziel, Aufgaben mit Handlung und Datum; Behörde mit Listen-ID und Name; Antrag mit Modus und Name). Kein Brieftext, kein Zitat, keine Datei.
- Wiederholung, Doppelklick und identischer Retry laufen über den bestehenden Frühausstieg `already_confirmed` und schreiben nichts. Ein abweichender zweiter Abschluss ist ein `ConflictError` und lässt die drei Ereignisse unverändert.
- Ein Fehler zwischen erstem und zweitem Ereignis (Trigger) rollt Karte, Aufgaben, Belege und Ereignisse gemeinsam zurück, auch aus einer zweiten Verbindung geprüft. Nach Entfernen des Fehlers gelingt derselbe Aufruf.

## Prüfergebnisse

Rot- und Grünläufe liefen mit `C:\Users\karen\.vscode\BriefBuddy\.venv\Scripts\python.exe -m pytest -q ... -p no:cacheprovider` im Worktree.

| Schritt | Commit | Befund |
|---|---|---|
| Aufgabe 1, Rot | `1c0ec3d` | 7 fehlgeschlagen, 8 bestanden: reservierter Text wurde über Einzelkorrektur, `Memory.add`, Suche/Liste, Seed und Import übernommen oder ausgeliefert. Das Datum `saved` war `True` statt `False`. |
| Aufgabe 1, Grün | `532289e` | `tests/test_gold_split.py tests/test_consent.py tests/test_import.py`: 49 bestanden (CLI-Test dazu: ohne Änderung an `correct.py` rot, `DID NOT RAISE SystemExit`, mit der Änderung grün). |
| Aufgabe 2, Rot | `262dde7` | `tests/test_review.py tests/test_consent.py tests/test_gold_split.py`: 19 fehlgeschlagen, 163 bestanden. Ursache durchgehend: `learning_event` bleibt leer, `KeyError: 'summary'`, `0 == 3`, Rollback-Test wirft nicht (kein Schreiber). |
| Aufgabe 2, Zwischenrot | (vor Grün) | Nach dem Schreiber ohne Testteil-Sperre: reservierte Briefe erzeugten 3 Ereignisse, 4 Tests rot (`3 == 0`). Danach Sperre ergänzt. Zweiter Befund: der Antragsvorschlag wurde nach dem Kartenschreiben berechnet und lieferte `choose`, danach vor das Schreiben verlegt. |
| Aufgabe 2, Grün | `6f4b16e` | `tests/test_review.py tests/test_consent.py tests/test_gold_split.py tests/test_import.py`: 190 bestanden. |
| Gesamte Offline-Suite | | `.\.venv\Scripts\python.exe -m pytest -q tests`: **363 bestanden** (die Dauer in der Ausgabe, 1:29:33, geht auf einen Standby des Rechners zurück, nicht auf Tests). |
| Freigabeprüfung | | `pytest -q tests/check_bafoeg_approval.py`: 1 bestanden. |

Typenmatrix (Test `test_each_area_gets_its_own_type_...`, echte SQLite-Zeilen): unverändert, nur Zusammenfassung, nur Behörde, nur Ziel, alle drei korrigiert, je Bereich hin und zurück (nach Bearbeitung bestätigt), hin und zurück und dann anders (korrigiert). Einwilligungsmatrix (`send=1`, `store`/`learn` 0 oder 1): 3 Ereignisse nur bei `store=1, learn=1`, sonst keine, ohne Speichern verweigert der Abschluss.

## Abweichungen

### Bewusste Auslegungen, keine Planabweichung

**1. [Auslegung] Alter Test an das neue Verhalten angepasst**
- `test_learning_consent_does_not_yet_write_learning_events` (02-04) bestätigte „noch kein Schreiber“. Ersetzt durch `test_learning_consent_writes_events_but_never_the_old_correction_memory`.
- `test_legacy_letter_stays_unreviewed_until_the_review_is_confirmed` erwartete 0 Ereignisse, weil es keinen Schreiber gab. Die Altzeile hat Lernfreigabe 1, also entstehen nun 3 Ereignisse. Das ist eine Entscheidung dieses Plans: Der Plan schließt Altbriefe nicht aus, die gespeicherte Einwilligung gilt. Bei Bedarf in 02-08 oder später einschränken.

**2. [Auslegung] „Vorher“ beim Antrag**
- Als „Vorher“ gilt der dem Studenten angezeigte Vorschlag für die gewählte Behörde. Entspricht der Endwert dem ursprünglichen Vorschlag, ist das Vorher dieser. So sind „Vorher“ und „Nachher“ bei unverändert bestätigtem Antrag gleich, auch wenn ein bestehender Antrag vorgeschlagen war.

**3. [Rule 2 – fehlende Absicherung] Einzelkorrekturpfad meldet jetzt „nicht gespeichert“**
- Ohne diese Meldung hätte `correct.py` und die Web-Route „Gespeichert“ gezeigt, obwohl nichts geschrieben wurde. Angepasst in `correct.py` und `app.py`, durch einen CLI-Test belegt. Die Web-Route erreicht nur Briefe ohne Prüfentwurf (Altbestand), deshalb dort ohne eigenen HTTP-Test.

Sonst: Plan wie geschrieben ausgeführt. Keine Migration, keine Änderung an `milestones.json`, `source_excerpts.json`, `review.json`, STATE.md oder ROADMAP.md.

## Known Stubs

Keine.

## Threat Flags

Keine neuen Angriffsflächen. T-02-14 bis T-02-16 sind durch Tests an echten SQLite-Zeilen belegt (Typvergleich gegen serverseitiges Original, Einwilligung und Fingerabdruck vor jedem Schreiber, gemeinsamer Rollback).

## Offene Punkte

- `Memory.all` prüft den Fingerabdruck pro Zeile und liest dafür das Manifest jedes Mal. Bei einigen hundert Zeilen unkritisch. Bei großem Bestand könnte `bafoeg_holdout` die Fingerabdrücke einmal laden (nicht in der Dateiliste dieses Plans).
- Die Entscheidung zu Altbriefen mit Lernfreigabe (Abweichung 1) sollte der Verifier bestätigen.

## Self-Check: PASSED

Geänderte Dateien vorhanden, vier Code-Commits (`1c0ec3d`, `532289e`, `262dde7`, `6f4b16e`) im Branch nachgewiesen, `git diff --check` ohne Befund, keine gelöschten Dateien.
