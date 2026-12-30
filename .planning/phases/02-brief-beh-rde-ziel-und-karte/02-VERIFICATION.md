---
phase: 02-brief-beh-rde-ziel-und-karte
verified: 2026-12-30T10:21:43Z
status: human_needed
score: "12/14 must-haves verified (Roadmap 4/5, Plan 02-09 8/9); offen: Zweitprüfung und Sichtprüfung im Browser"
covered_files:
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-01-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-01-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-02-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-02-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-03-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-03-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-04-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-04-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-05-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-05-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-06-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-06-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-07-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-07-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-08-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-08-SUMMARY.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-09-PLAN.md"
  - ".planning/phases/02-brief-beh-rde-ziel-und-karte/02-09-SUMMARY.md"
  - "app.py"
  - "core.py"
  - "evidence.py"
  - "tests/test_design.py"
  - "tests/test_evidence.py"
  - "tests/test_web.py"
  - "web/static/app.css"
  - "web/static/app.js"
  - "web/templates/_review_form.html"
  - "web/templates/error.html"
covered_digest: "v5:sha256:996bb8a8115b955ab8d5a6bb590818c67b3a0b912d1ee2225648b85615661d9e"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: "4/5"
  gaps_closed:
    - "Altbestand-Briefe lassen sich prüfen und bestätigen (CR-01)"
    - "hidden-Attribut: die wirksame CSS-Regel ist vorhanden (sichtbare Wirkung im Browser bleibt menschliche Prüfung)"
    - "Monatsangaben 0 oder über 12 und Fehler in GET-Routen führen nicht mehr zum Absturz (WR-01, WR-02)"
  gaps_remaining: []
  regressions: []
deferred:
  - truth: "Meilenstein als vierter Prüfpunkt wird als Lernereignis gespeichert (LERN-01, vierter Teil)"
    addressed_in: "Phase 3"
    evidence: "ROADMAP Phase 3, Erfolgskriterium 4: „diese Bestätigung wird als vierter Prüfpunkt mit demselben Lernmechanismus wie in Phase 2 als Lernereignis gespeichert“. Phase 2 Erfolgskriterium 4 nennt nur Zusammenfassung, Behörde und Ziel."
human_verification:
  - test: "Offline-App mit neuer, leerer Datenbank starten (`python app.py --offline --db <neuer Pfad außerhalb des Projekts>`, Netz aus, ohne API-Schlüssel) und beide Fälle (April, Mai) getrennt im Browser durchgehen. Deckt auch den human-check aus 02-08 ab; Ergebnis in der Phasen-UAT festhalten."
    expected: "Upload zeigt Prüfansicht mit KI-Kennzeichnung und beiden Zitaten; ein bewusster Klick auf „Zusammenfassung und Zuordnung bestätigen“ erzeugt genau eine Karte; Übersicht zeigt Behörde, Ziel, Meilenstein, Karte mit Aufgabe, Frist und Belegen; Kalenderlink liefert eine .ics. Ohne --db würde in data/lotse.db geschrieben (IN-02)."
    why_human: "Der Ende-zu-Ende-Test ist ein reiner HTTP-Client und deckt keine DOM-Interaktion ab."
  - test: "„Ändern“ und „Änderung übernehmen“ je Bereich, einmal mit Maus und einmal mit Tastatur (human-check aus 02-09, Aufgabe 2)"
    expected: "In `/gsd-verify-work 2` mit einer leeren temporären Datenbank: Vor „Ändern“ ist in jedem Bereich nur „Ändern“ sichtbar, danach nur „Änderung übernehmen“, nach dem Übernehmen wieder nur „Ändern“. „Name des neuen Antrags“ erscheint nur bei „Neuen Antrag anlegen“. Einmal mit Maus, einmal mit Tastatur. Zusätzlich: Fokus springt nach „Ändern“ ins erste Feld; beobachten, wo der Fokus nach „Änderung übernehmen“ bleibt (IN-08)."
    why_human: "insufficient_spec: Der Test belegt die CSS-Regel, nicht das Bild im Browser. Sichtbarkeit und Fokus sind per HTTP nicht beobachtbar."
  - test: "Behörde wechseln im Prüfschritt"
    expected: "Eingaben in den anderen Bereichen bleiben, der Antragsbereich bietet nur Anträge der neuen Behörde an und behält eine noch nicht übernommene Auswahl oder einen neuen Namen; „Name des neuen Antrags“ nur bei „Neuen Antrag anlegen“."
    why_human: "Formularzustand im Browser."
  - test: "Zweiter Browsertab bestätigt abweichend, dann Bestätigung im ersten Tab (409)"
    expected: "Ansicht wird durch den aktuellen Stand ersetzt, Fokus liegt auf der Meldung beziehungsweise auf „Bestätigt“."
    why_human: "Fokusverhalten."
  - test: "Gemeinsamen Bestätigungsknopf wirklich anklicken, auch zweimal schnell"
    expected: "Genau eine Karte, drei Lernereignisse bei gespeicherter Lernfreigabe; Knopf nach dem ersten Klick gesperrt; danach Übersicht und Kalenderlink öffnen."
    why_human: "Echter Klick und Sperrzustand im DOM."
  - test: "Einen Altbestand-Brief im Browser prüfen und bestätigen, auf einer Kopie: App beenden, data/lotse.db (samt lotse.db-wal, falls vorhanden) in einen Ordner außerhalb des Projekts kopieren, mit --db auf die Kopie starten, in der Übersicht „Prüfen“ wählen"
    expected: "Das Formular lässt sich bestätigen. Nennt der Brief kein Ziel, erscheint zuerst eine Meldung und der Bereich Zusammenfassung öffnet sich; nach Eingabe des Ziels entsteht genau eine Karte. Keine Meldung „Ungültige Anfrage.“."
    why_human: "JavaScript läuft in keinem Test; die echten Altbriefe können anders aufgebaut sein als der Testbrief."
  - test: ".ics im Browser herunterladen und in einer Kalender-App öffnen"
    expected: "Ganztägiger Termin am Fristtag (29.04.2027 bzw. 24.05.2027), Erinnerung drei Tage vorher; Beleg-Beschreibung wird nicht abgeschnitten (IN-06: Zeilen sind nicht gefaltet)."
    why_human: "Verhalten der Kalender-Anwendung."
  - test: "<details>-Blöcke („KI-Anteile“, „Ursprünglicher KI-Vorschlag“, „Wofür ist welche Stelle zuständig?“) mit Maus und Tastatur"
    expected: "Auf- und zuklappbar, lesbar."
    why_human: "Darstellung und Tastaturbedienung."
  - test: "Nur den zweiten Brief hochladen, dann den ersten über „Brief vom 8. April hinzufügen“ nachreichen"
    expected: "Hinweis „Du fügst einen Brief zum Antrag … hinzu“, Antrag im Prüfschritt vorgewählt; nach Bestätigung Frist, beide Zitate, Kalenderlink."
    why_human: "Klickweg über den sichtbaren Link."
  - test: "App beenden und mit derselben --db neu starten"
    expected: "Übersicht zeigt Karte, Frist, Zitate und erledigten Nachweis unverändert."
    why_human: "Ergänzt den automatischen Neustart-Test um den echten Browser."
  - test: "Fachliche Zweitprüfung M1 bis M8: ist die prüfende Person („Karen“, 2026-12-25) tatsächlich eine zweite Person gegenüber der Autorin der Vorlage?"
    expected: "Eine vom Autor verschiedene Person hat die Einträge gegen die amtlichen Quellen gelesen; sonst Freigabe auf „pending“ setzen und nachholen."
    why_human: "Unabhängigkeit der Prüfung ist aus dem Repo nicht belegbar (IN-05, Roadmap SC3 verlangt „von einer zweiten Person“)."
  - test: "Die vier Verbote aus 02-09 bestätigen (ohne Prüfstufe, als unverified markiert): data/lotse.db weder öffnen noch beschreiben; Öffnen von /pruefung/<id> bestätigt und wählt nichts und legt keinen Entwurf an; Annahmeregel für draft_id nicht gelockert; Fehlerantwort ohne Brieftext, Typ, Meldung, Pfad und mit Konsoleneintrag"
    expected: "Zustimmung je Verbot. Einschätzung des Verifiers (nicht bindend): alle vier eingehalten; das vierte gilt nur für GET-Routen, do_POST zeigt bei Status 500 weiter Ausnahmetyp und Meldung."
    why_human: "Verbote mit Status unverified dürfen nicht stillschweigend als bestanden gelten."
---

# Phase 2: Brief, Behörde, Ziel und Karte – Verifikationsbericht

**Phasenziel:** Eine Studierende lädt einen erfundenen BAföG-Brief hoch, bestätigt die Zusammenfassung, bestätigt oder korrigiert Behörde und Ziel und sieht die Karte in der Behördenübersicht unter Behörde, Ziel und Meilenstein; jede Bestätigung wird ein Lernereignis, und der ganze Ablauf läuft ohne Netz.
**Verifiziert:** 2026-12-30
**Status:** human_needed
**Re-Verifikation:** Ja, nach dem Lückenschluss 02-09

## Gesamturteil

Die drei Lücken der Erstverifikation sind im Code geschlossen. Ich habe keine blockierende Lücke mehr gefunden. Die Phase ist trotzdem noch nicht abgenommen: JavaScript läuft in keinem Test, die sichtbare Wirkung der `[hidden]`-Regel ist ungeprüft, und die Unabhängigkeit der fachlichen Zweitprüfung ist aus dem Repo nicht belegbar.

Ein Restfehler bleibt offen (WR-03, unten selbst über HTTP reproduziert). Ich stufe ihn als Warnung ein, nicht als Blocker.

## Die drei früheren Lücken

| Lücke | Urteil | Eigener Beleg |
|---|---|---|
| 1. Altbestand nicht prüfbar (CR-01) | Geschlossen; echter Klick offen | Temporäre Altbestand-DB: `/pruefung/aaaaaaaaaa` liefert `data-draft-id=""`; die ausgelieferte `app.js`, in Node mit DOM-Attrappe ausgeführt, sendet bei leerem Attribut `draft_id: null`; `/confirm` mit diesem Wert: 200, 1 Karte, 3 Lernereignisse, Karte in der Übersicht. `_review_tx` (`core.py:674-689`) deckt den 409-Folgefehler ab, Tests grün |
| 2. `[hidden]` wirkungslos | Geschlossen auf CSS-Ebene; Sichtbarkeit offen | `app.css:34-37` Regel auf oberster Ebene mit `display: none !important`, wird ausgeliefert; einzige `!important`-Regel, kann also nicht überstimmt werden. Alle vier Stellen, die `hidden` setzen (`_area_buttons.html`, `_goal_area.html`, `app.js:162-163`, `181`, `240`), wollen wirklich ausblenden |
| 3. Absturz bei Monat und in GET (WR-01, WR-02) | Geschlossen für die gemeldeten Fälle | `find_references`: Monat 0, 13, 99 ergeben keinen Verweis, 1 und 12 gelten; `do_GET` (`app.py:169-180`) zeigt `error.html` mit 500 und schreibt den Traceback; keine zweite Antwort (`_response_started`), Tests am rohen Socket grün |

## Frisch ausgeführte Belege

Gesamtlauf mit dem Gruppenkommando aus `02-09-PLAN.md`, Aufgabe 3, auf `1b50874`:

```
web: exit 0, 98 passed in 44.26s
review: exit 0, 163 passed in 29.79s
rest: exit 0, 158 passed in 30.00s
freigabe: exit 0, 1 passed in 0.03s
datenbank: gleich
rc=0
```

Zusammen 419 Tests unter `tests/` und die Freigabeprüfung. `git status --short` zeigt nach dem Lauf nur die schon vorher vorhandenen Einträge.

### Verhaltensproben (temporäre Datenbanken außerhalb des Projekts)

| Verhalten | Ergebnis | Status |
|---|---|---|
| Altbestand mit Browserwert bestätigen | 200, 1 Karte, 3 Ereignisse, Übersicht 200 | PASS |
| `app.js` sendet leere ID als `null`, vorhandene ID unverändert | `null` und `"0123456789"` | PASS |
| `[hidden]`-Regel wird ausgeliefert | 200, Regel gefunden | PASS (nur Regel) |
| Monat 0, 13, 99 / 1, 12 | keine Verweise / „8. Januar“, „8. Dezember“ | PASS |
| Monatsname „Aprıl“ mit punktlosem i, U+0131 (WR-03) | Upload 500, Brief gespeichert, `/pruefung/<id>` 500, `/uebersicht` 200 | FAIL (Warnung) |

Probe-Skripte (`scripts/**/probe-*.sh`): keine vorhanden. Schritt 7c entfällt.

## Beobachtbare Wahrheiten

### Roadmap-Erfolgskriterien

| # | Wahrheit | Status | Beleg |
|---|---|---|---|
| 1 | Zusammenfassungskarte mit wörtlichen Belegen, „keine Frist gefunden“, KI-Kennzeichnung | VERIFIED | `KI_LABEL` (`core.py:37`); `test_evidence`, E2E; Regression: Gruppen grün |
| 2 | Bewusste Bestätigung, Korrektur, .ics aus bestätigten Werten, Portalweg, nie E-Mail | VERIFIED (Daten- und Serverebene) | E2E `test_pair_reaches_confirmed_card_overview_and_calendar`; Browserklick offen |
| 3 | Behörde und Ziel wählen, Übersicht, Meilensteine M1 bis M8 mit Quelle, von zweiter Person gegengelesen | UNCERTAIN | Fachlogik, Übersicht und 8 Schritte belegt, Altbestand jetzt prüfbar. Offen: Unabhängigkeit der Zweitprüfung. Alle Commits dazu stammen von `karenhim`, `review.json` nennt „Karen“ |
| 4 | Lernereignisse nur mit Einwilligung, Vorschläge serverseitig, Testteil vorher eingefroren | VERIFIED | Typen- und Einwilligungsmatrix in `test_review`/`test_consent`; 10 Briefe in `gold/bafoeg/letters.jsonl`; seit dem letzten Bericht keine Änderung an Goldset, Sperre oder Migrationen |
| 5 | Ablauf ohne Netz, automatischer E2E-Test | VERIFIED | `offline_replay.py`, `tests/netguard.py`, `tests/test_bafoeg_e2e.py`, im Lauf grün |

### Zusätzliche Wahrheiten aus 02-09

| # | Wahrheit | Status | Beleg |
|---|---|---|---|
| 1 | Altbestand mit Formular- und `app.js`-Werten prüfbar, mit und ohne „Änderung übernehmen“ | VERIFIED | `test_old_letter_is_checked_…` (4 Fälle), eigene Probe |
| 2 | Drei Ereignisse mit Lernfreigabe, keines ohne | VERIFIED | derselbe Test |
| 3 | Fehlendes Ziel: 400 mit Bereich summary, nichts gespeichert | VERIFIED | `test_old_letter_without_goal_…` |
| 4 | Nach 409 aus dem zurückgelieferten Formular bestätigbar | VERIFIED | `test_name_clash_of_a_second_old_letter_…` |
| 5 | `[hidden]`-Regel auf oberster Ebene | VERIFIED | `test_hidden_attribute_beats_the_display_rules`, Datei gelesen |
| 6 | Im Browser ist je nur der gültige Knopf sichtbar (backstop) | UNCERTAIN (`insufficient_spec`) | Kein Browserbeleg; Human-Item 2 |
| 7 | Monat 0 oder über 12 verworfen, Ansichten funktionieren, 1 und 12 gelten | VERIFIED | Tests in `test_evidence`/`test_web`, eigene Probe |
| 8 | GET-Fehler: deutsche Seite ohne Interna, Traceback, Server läuft weiter | VERIFIED | `test_failing_page_…` (5 Routen) |
| 9 | Nach begonnener Antwort keine zweite | VERIFIED | `test_error_after_the_answer_started_…` |

**Score:** 12 von 14 (Roadmap 4 von 5, Plan 02-09 8 von 9). Kein Eintrag FAILED; 0 Wahrheiten als „vorhanden, Verhalten ungeprüft“.

## Bewertung WR-03

**Stelle:** `evidence.py:46-48` und `115-116`. Unter `re.I` passt das „i“ im Muster auch auf „ı“ (U+0131) und „İ“ (U+0130); der Treffer steht dann nicht in `_MONTH_NUMBER`, und `int()` wirft `ValueError`.

**Wirkung (ausgeführt):** Upload antwortet mit 500 und zeigt im JSON `ValueError: invalid literal for int() …`. Der Brief ist trotzdem gespeichert, seine Prüfansicht zeigt die Fehlerseite, er lässt sich nicht bestätigen. Übersicht und andere Briefe funktionieren.

**Einstufung: Warnung.** Betroffen ist nur ein Satz mit „Frist“, einem Bezug wie „Schreiben vom“ und April, Juni oder Juli mit einem türkischen i-Zeichen. In einem deutschen Brief ist das praktisch nur durch defekte OCR oder PDF-Zeichenkodierung denkbar, und die erfundenen Demobriefe laufen nachweislich durch. Das Phasenziel wird dadurch nicht verhindert.

**Einschränkung dieses Urteils:** Die frühere Lücke hieß „Unplausible Monatsangaben führen nicht zum Absturz“. Wer das als „keine Monatsangabe irgendeiner Art“ liest, sieht sie nicht ganz geschlossen. Ich messe an den damals belegten Fällen und den `missing`-Punkten, die beide erfüllt sind. Der Fehler bestand schon vor 02-09, er ist keine Regression. Die Korrektur ist klein (Zahl am Punkt erkennen, unbekannte Namen als Monat 0 behandeln, ein Testfall) und vor dem Demo-Freeze am 02.01.2027 empfehlenswert.

## Anforderungsabdeckung

Die Vereinigung der `requirements:`-Felder aus 02-01 bis 02-09 ergibt genau die 16 IDs der Phase. Keine verwaiste und keine zusätzliche ID. `REQUIREMENTS.md` führt alle 16 noch als „Pending“; das ist Buchhaltung nach der Abnahme.

| ID | Pläne | Status | Anmerkung |
|---|---|---|---|
| BRIEF-01 | 02-01, 02-08 | SATISFIED | Offline-Replays nur für Text (dokumentierte Grenze) |
| BRIEF-02 | 02-04, 02-05, 02-07, 02-08, 02-09 | SATISFIED; Browser offen | Altbestand-Weg jetzt geschlossen |
| BRIEF-03 | 02-01, 02-05, 02-06, 02-08, 02-09 | SATISFIED | Restfall WR-03 |
| BRIEF-04 | 02-06, 02-08 | SATISFIED; Kalender-App offen | IN-06 Zeilenfaltung |
| BRIEF-05 | 02-03, 02-06, 02-08 | SATISFIED | Portalwege, kein `mailto` |
| ZUORD-01 | 02-05 | SATISFIED | feste Berliner Liste |
| ZUORD-02 | 02-05 | SATISFIED | Wahl und „Nicht in der Liste“ |
| ZUORD-03 | 02-04, 02-05, 02-09 | SATISFIED | 409-Weg beim Altbestand ergänzt |
| ZUORD-04 | 02-04, 02-06, 02-08 | SATISFIED | Behörde, Antrag, Karte, Meilensteinvorlage |
| MEIL-01 | 02-03, 02-06, 02-08 | SATISFIED; Unabhängigkeit offen | Human-Item 11 |
| DATA-05 | 02-01, 02-05, 02-06, 02-08 | SATISFIED | Kennzeichnung in Formular, Karte, Übersicht |
| LERN-01 | 02-07, 02-08 | SATISFIED für 3 von 4 Prüfpunkten | Meilenstein laut Roadmap in Phase 3; erst dann vollständig abhaken |
| LERN-02 | 02-04, 02-05, 02-07, 02-08 | SATISFIED | Serverregel unverändert |
| LERN-04 | 02-02, 02-07, 02-08 | SATISFIED | eingefrorener Testteil |
| DEMO-01 | 02-08 | SATISFIED (automatisch); Browser offen | |
| DEMO-02 | 02-08 | SATISFIED | E2E über HTTP |

## Artefakte, Verdrahtung, Datenfluss

- `verify.artifacts`: alle Pläne 02-01 bis 02-09 bestehen (02-09: 8 von 8).
- `verify.key-links` meldet in mehreren Plänen „Target not referenced in source“. Das Werkzeug sucht den Zielpfad wörtlich. Von Hand geprüft: die Importe (`evidence`, `ics`, `bafoeg_holdout`, `offline_replay`, `extractor`), `render("error.html")`, die `fetch`-Wege `/review` und `/confirm` und das Lesen von `app.js` im Test sind vorhanden. Kein echter Bruch gefunden.
- Datenfluss Formular, Server, Karte, Übersicht: durch Probe und E2E mit echter SQLite-Datei belegt.

## Prüfung der Tests

| Testdatei | Bezug | Zirkulär | Stärke | Einschränkung |
|---|---|---|---|---|
| `tests/test_web.py` (02-09) | BRIEF-02, BRIEF-03, ZUORD-03 | nein | Verhalten | `browser_draft_id` liest `app.js` per Regex, führt sie nicht aus |
| `tests/test_design.py` (`hidden`) | Sichtbarkeit | nein | Quelltext | belegt die Regel, nicht das Bild |
| `tests/test_evidence.py` | BRIEF-03 | nein | Werte | keine Fälle mit U+0130/U+0131 |

Abgeschaltete Tests zu Anforderungen: keine. Der einzige `skip` (`test_gold_split.py:149`) greift nur ohne Git; im Lauf wurde nichts übersprungen.

## Anti-Muster und offene Befunde

Keine `TBD`-, `FIXME`-, `XXX`- oder `TODO`-Marker in den seit dem letzten Bericht geänderten Code- und Testdateien.

| Befund | Schwere | Wirkung |
|---|---|---|
| WR-03 `ValueError` bei „ı“/„İ“ | Warnung | siehe oben |
| `do_POST` zeigt bei 500 Ausnahmetyp und Meldung und schreibt keinen Traceback (IN-07) | Warnung | Meldung kann Brieftext enthalten; lokal auf 127.0.0.1 |
| IN-02 `--offline` ohne `--db` schreibt in `data/lotse.db` | Hinweis | vor der Demo immer `--db` angeben |
| IN-08 Fokus nach „Änderung übernehmen“ | Hinweis | beim Tastaturdurchlauf mitprüfen |
| IN-01, IN-03, IN-04, IN-05, IN-06 | Hinweis | nicht blockierend |
| UI-Review: kein Lade-Feedback, Tabelle mobil | Warnung | nicht blockierend |

`02-REVIEW-DISPOSITION.md`: CR-01, WR-01, WR-02 `fixed`, die übrigen 9 `open`.

### Advisory (New Scope, Unevidenced)

Keine.

### Verbote aus 02-09

| Verbot | Einschätzung (nicht bindend) | Beleg |
|---|---|---|
| `data/lotse.db` nicht öffnen oder beschreiben | eingehalten | Gesamtlauf „datenbank: gleich“; Fixtures arbeiten in `tmp_path` |
| Öffnen der Prüfung bestätigt und speichert nichts | eingehalten | `nothing_written` nach dem GET |
| Annahmeregel für `draft_id` nicht gelockert | eingehalten | `app.py` Diff gegen `d760aeb` ändert `_review` nicht; 4 Sperrtests |
| Fehlerantwort ohne Interna, mit Konsoleneintrag | eingehalten für GET | `test_failing_page_…`; POST siehe IN-07 |

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts. (12 von 12)

## Human Verification Required

### 1. Beide Fälle offline im Browser
**Test:** Offline-App mit neuer `--db` außerhalb des Projekts, Netz aus, ohne Schlüssel; April und Mai getrennt durchgehen.
**Expected:** Prüfansicht mit KI-Kennzeichnung und Zitaten, ein Klick erzeugt genau eine Karte, Übersicht und Kalenderlink funktionieren.
**Why human:** Keine DOM-Interaktion im E2E.

### 2. „Ändern“ und „Änderung übernehmen“, Maus und Tastatur
**Test:** Jeden Bereich öffnen und übernehmen; Antragswahl auf „Neuen Antrag anlegen“ und zurück.
**Expected:** Immer nur der gültige Knopf sichtbar; „Name des neuen Antrags“ nur beim Anlegen; Fokus nachvollziehbar.
**Why human:** `insufficient_spec`, Sichtbarkeit nur im Browser prüfbar.

### 3. Behörde wechseln
**Expected:** Andere Eingaben bleiben, Antragsliste passt zur neuen Behörde.
**Why human:** Formularzustand.

### 4. Zweiter Tab (409)
**Expected:** Aktueller Stand ersetzt die Ansicht, Fokus auf Meldung oder „Bestätigt“.
**Why human:** Fokus.

### 5. Bestätigungsknopf, auch doppelt schnell
**Expected:** Genau eine Karte, Knopf gesperrt.
**Why human:** Echter Klick.

### 6. Altbestand im Browser, auf einer Kopie
**Test:** `data/lotse.db` (und WAL) bei beendeter App kopieren, mit `--db` auf die Kopie starten, „Prüfen“ wählen.
**Expected:** Bestätigung gelingt, gegebenenfalls nach Eingabe des Ziels.
**Why human:** Echte Altbriefe und JavaScript.

### 7. .ics in einer Kalender-App
**Expected:** Ganztagstermin, Erinnerung drei Tage vorher, Beschreibung vollständig.

### 8. Aufklappbare Blöcke
**Expected:** Mit Maus und Tastatur bedienbar.

### 9. Ersten Brief nachreichen
**Expected:** Antrag vorgewählt, danach Frist, beide Zitate, Kalenderlink.

### 10. Neustart mit derselben Datenbank
**Expected:** Übersicht unverändert.

### 11. Unabhängigkeit der fachlichen Zweitprüfung
**Test:** Klären, wer die Vorlage geschrieben und wer sie geprüft hat.
**Expected:** Zwei verschiedene Personen, sonst Freigabe zurücksetzen und nachholen.

### 12. Verbote aus 02-09 bestätigen
**Expected:** Zustimmung je Zeile der Tabelle oben.

## Nächster Schritt

Die Browserprüfung durchführen: `/gsd-verify-work 2` (Claude Code) oder `$gsd-verify-work 2` (Codex).

---

_Verifiziert: 2026-12-30T10:21:43Z_
_Verifier: Claude (gsd-verifier)_
