---
phase: 02-brief-beh-rde-ziel-und-karte
plan: "05"
status: complete
subsystem: zuordnung-und-pruefschritt
tags: [behoerdenliste, antragsvorschlag, semester, datumspruefung, aendern-je-bereich]
requires: ["02-04"]
provides: [resources/bafoeg/authorities.json, Behördenvorschlag mit Beleg, Antragsvorschlag mit Semestergrund, Datum-gegen-Zitat-Prüfung, Ändern je Bereich, Amtswechsel im selben Formular]
affects: [02-06, 02-07, 02-08]
tech-stack:
  added: []
  patterns: [Vorschlag zur Lesezeit berechnen statt speichern, Server rendert nur den abhängigen Bereich neu, Fehler tragen den Bereich]
key-files:
  created: [resources/bafoeg/authorities.json, web/templates/_goal_area.html, web/templates/_area_buttons.html]
  modified: [core.py, app.py, web/static/app.js, web/static/app.css, web/templates/_review_form.html, web/templates/_confirmed.html, tests/test_review.py]
key-decisions:
  - "Der Behördenvorschlag kommt aus der festen Liste und wird nie still zugeordnet. Eine Behörde mit festem Namen (BAföG-Amt des studierendenWERKs BERLIN, BVA Köln) trägt den kanonischen Namen. Hochschule, Sonstige und Nicht in der Liste behalten den belegten Absendernamen als freien Text."
  - "Ein Semester wird nur genannt, wenn der Brief genau eines eindeutig nennt. Mehrere Semester oder ein ungültiges Winterpaar (2026/28) ergeben kein Semester und den Namen BAföG-Antrag."
  - "Der Antragsvorschlag mit vorhandenen Anträgen wird bei jedem Lesen aus der Datenbank berechnet. Gespeichert bleibt nur der Namensvorschlag aus dem Brief (unveränderlicher Ausgangswert)."
  - "Ein Datum, das dem belegten Zitat widerspricht, wird nicht mehr als unbelegt gespeichert, sondern abgewiesen. Ausweg: Datum zurücksetzen, eigene wörtliche und eindeutige Belegstelle mit genau diesem Datum angeben oder die Frist löschen. Ohne jeden belegten Fristtext (Altbestand, Modell ohne Frist) bleibt ein von Hand eingetragenes Datum unbelegt möglich."
  - "Bearbeitet gilt ein Bereich nur nach einer serverseitig beobachteten Abweichung vom KI-Wert und vom gezeigten Vorschlag. Ein angenommener Vorschlag (auch ein vorgeschlagener vorhandener Antrag) zählt nicht als Änderung."
requirements-completed: [BRIEF-02, BRIEF-03, ZUORD-01, ZUORD-02, ZUORD-03, DATA-05, LERN-02]
duration: 1 h 30 min
completed: 2026-12-25
plan_head_before: 5009421880bacb2567951703dbe606716297a63e
plan_head_after: 65d5775f575bf937445539c4cbd1f5d820a5e05d
actuals:
  tokens: 19500
  tasks: 2
  commits: 2
---

# Phase 2, Plan 05 – Behörde, Antrag und gemeinsamer Prüfschritt

Die Studentin sieht im Prüfschritt eine Behörde aus der festen Liste mit der Belegstelle des Absenders und einen Antragsvorschlag mit seinem Grund. Jeder der drei Bereiche hat „Ändern“, geändertes Datum und Zitat stehen vor dem aufklappbaren KI-Ursprung, ein Widerspruch zwischen Datum und Zitat blockiert die Bestätigung mit einer konkreten Korrektur, und ein Behördenwechsel fragt nur den Antrag neu ab.

## Was gebaut wurde

- **Liste** (`resources/bafoeg/authorities.json`): fünf Einträge mit stabilen IDs (`stw-berlin-bafoeg`, `bva-koeln`, `hochschule`, `sonstige`, `nicht-in-der-liste`), kanonischem Namen, Aliassen und Zuständigkeit. Aliasse gelten als ganze Wörter, ohne Groß-/Kleinschreibung. `Bundesverwaltungsamtshausen` trifft nicht auf `bva`. Sonstige und Nicht in der Liste werden nie vorgeschlagen, nur gewählt.
- **Behördenvorschlag** (`core.py`): `review_state` liefert `authorities`, `authority_suggestion` (Grund, belegte Absenderzeile, Zuständigkeit) und `proposal.authority` als `{id, name}`. Der Endwert der Behörde braucht eine gültige ID. Fester Name nur mit dem kanonischen Namen. Ein freier Name, der einem festen Eintrag gleicht, wird abgewiesen (gefälschte Kombination). Entwürfe aus 02-04 mit bloßem Namen werden beim Lesen hochgestuft.
- **Antragsvorschlag** (D-05 bis D-08): Semester aus dem geschwärzten Brieftext (`Sommersemester 2027`, `Wintersemester 2026/27`, auch `2026/2027` und `2026`). Genau ein passender vorhandener Antrag wird mit Grund vorgeschlagen, mehrere passende ergeben `mode: "choose"` ohne Vorauswahl, keiner führt zu „BAföG · Sommersemester 2027“. Ohne eindeutiges Semester bleibt „BAföG-Antrag“. Ein Antrag passt, wenn Name oder ein bestätigter Brief das Semester nennt. Alle Anträge der gewählten Behörde stehen mit dem letzten belegten Briefdatum („Briefdatum unbekannt“ ohne) zur Wahl. Namensgleichheit (NFKC, Groß-/Kleinschreibung, Leerzeichen) zeigt `name_clash` schon vor dem Bestätigen.
- **Datum gegen Zitat** (D-10, `_plan_tasks`, vor jedem Schreiben): passt das Datum zum belegten Zitat, bleibt es belegt. Widerspricht es, nennt die Fehlermeldung Datum, Zitat und die drei Auswege. Eine eigene Belegstelle muss wörtlich, eindeutig und mit genau einem Datum im Brief stehen und wird als eigener Beleg (Rolle `deadline`, Textspanne, Briefdatum) gespeichert. Gelöschtes Datum ergibt `deadline_basis = none`.
- **Ursprung und Änderungen** (D-09): `review_state` und die bestätigte Karte tragen `changed` je Bereich, `original_tasks` und pro Aufgabe `original`/`changed` (Vorher und Nachher serverseitig unterscheidbar, Nachher aus `end_values_json`, Vorher aus dem unveränderlichen Entwurf). Beide Ansichten zeigen „Von dir geändert“ vor `<details class="original">` mit dem KI-Hinweis.
- **Ändern je Bereich** (D-11, `app.js`): Bereiche starten gesperrt (`readonly`/`disabled`). „Ändern“ öffnet einen Bereich, „Änderung übernehmen“ sendet nur ihn an `/review` und aktualisiert die Versionskennung. Es gibt genau einen Absenden-Knopf und keine vorgewählte Bestätigung.
- **Amtswechsel** (D-12): `/review` liefert zusätzlich `goal_html`. Nach „Übernehmen“ der Behörde ersetzt das JS nur den Antragsbereich. Eine nicht übernommene Eingabe dort bleibt erhalten, eine Auswahl, die zur neuen Behörde nicht passt, wird zu „Bitte einen Antrag wählen“ mit Hinweis. Zusammenfassung, Aufgabe und Belegansicht werden nicht neu gerendert.
- **Fehler mit Bereich**: `CoreError.area` (und `ConflictError.area`) gehen als `area` in die JSON-Antwort. Das JS öffnet den Bereich und setzt den Fokus dorthin; alle Nachbarwerte bleiben. Bei einer Namenskollision zeigt die 409-Antwort die getippten Werte (`review_state(letter_id, override=cleaned)`), nicht nur den gespeicherten Stand.

## Rot-/Grün-Belege

| Schritt | Kommando | Ergebnis |
|---|---|---|
| Baseline | `.venv\Scripts\python.exe -m pytest -q tests` | 237 passed in 56.70s |
| Rot Aufgabe 1 | `pytest -q tests/test_review.py` | 39 failed. Gründe: `proposal.authority` ohne `id`, Name „BAföG-Antrag“ statt Semester, `authority_suggestion`/`applications`/`goal_suggestion`/`name_clash` fehlen, `CoreError.area` fehlt, kein `authority_id`-Feld im Formular, JS ohne `authority_id`. Vorab nur die Konstante `core.NOT_LISTED_ID` ergänzt, damit die Parametrisierung nicht schon beim Sammeln scheitert. |
| Grün Aufgabe 1 | `pytest -q tests` | 275 passed in 63.00s |
| Rot Aufgabe 2 | `pytest -q tests/test_review.py` | 18 failed, 89 passed. Gründe: Widerspruch wurde als `unevidenced` gespeichert, `deadline_quote` unbekannt, `card.changed`/`original`, `state.evidence`/`original_tasks`/`changed` fehlen, kein `data-edit`/`data-apply`, kein `goal_html`, JS ohne `/review`. |
| Grün Aufgabe 2 | `pytest -q tests/test_review.py` | 107 passed in 16.64s |
| Abschluss, frisch | `pytest -q tests` | **295 passed in 63.72s** (Baseline 237, netto plus 58 Fälle, ein überholter Test ersetzt) |
| JS-Syntax | `node --check web/static/app.js` | ohne Fehler |
| Echter Prozess | `python app.py --offline --db <Scratch-DB> --port 8766` mit Beispielbrief: Upload, Bestätigung, identische Wiederholung, Übersicht | 200/200/200, Formular mit Behördenliste, „Nicht in der Liste“ vorgewählt, Wiederholung liefert dieselbe Karte. Prozess danach beendet, `data/` des Hauptverzeichnisses blieb unberührt. |

## Geprüfte Verhaltensanforderungen

- Behörden: Berliner BAföG-Amt (auch über „Amt für Ausbildungsförderung“ und „Studierendenwerk Berlin, BAföG-Amt“), BVA Köln (auch „BVA Köln“), Hochschule (auch „Technische Universität …“), unbekannter Absender (Nicht in der Liste, mit Beleg des Absenders). Wechsel auf einen anderen Eintrag und eine unbekannte Behörde sind bestätigbar.
- Semester: nur ein belegtes; Gleichstand ohne Vorauswahl (Kern und HTTP) und beim Bestätigen mit `mode: choose` abgewiesen, `area = goal`; Antrag eines anderen Semesters bleibt wählbar, wird aber nicht vorgeschlagen; Zuordnung über den Semestertext bestätigter Briefe.
- Namenskollision pro Amt (nach Normalisierung) wird vor und beim Bestätigen erkannt; derselbe Name bei einer anderen Behörde ist keine Kollision. Parallele Neuanlage: ein Trigger legt unmittelbar vor dem Insert denselben Namen an, der Abschluss endet in `ConflictError`, Zeilen und Entwurf bleiben unverändert.
- Datum: Widerspruch, eigene Belegstelle gültig, nicht wörtlich, mehrdeutig, Datum passt nicht, überlang, Quote ohne Datum, Frist gelöscht, Datum eingetragen ohne belegten Fristtext.
- Original und Änderungen, Maskierung eingetragener Freitexte (`privacy.mask`), Escaping (`<script>` erscheint als `&lt;script&gt;`), Teiländerung bestätigt nur bei echter Abweichung.
- Amtswechsel: Zusammenfassung, Aufgabe und Belegansicht bleiben erhalten (Kern und `goal_html` über HTTP), nur der Antrag wird neu verlangt, alter Antrag mit neuer Behörde wird beim Abschluss abgewiesen.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical] Neue Teilvorlagen und Stil statt nur `_result.html`**
- **Issue:** Das Formular steckt seit 02-04 in `_review_form.html`. Der Antragsbereich muss einzeln neu gerendert werden können, sonst überschreibt der Amtswechsel die übrigen Eingaben.
- **Fix:** `_goal_area.html`, `_area_buttons.html`, Änderungen an `_review_form.html`, `_confirmed.html`, `app.css`. `_result.html` blieb unverändert.
- **Commit:** 65d5775

**2. [Rule 1 - Bug/Plan-Anpassung] Test aus 02-04 umgekehrt**
- **Issue:** `test_changed_deadline_is_stored_as_not_evidenced` verlangte, dass ein dem Zitat widersprechendes Datum als `unevidenced` gespeichert wird. Das ist genau der Zustand, den 02-05 ausschließt („widersprüchliches Datum als belegte Frist“, offener Punkt der Vorwelle).
- **Fix:** Test ersetzt durch den Widerspruchsfall mit konkreter Korrektur. Der unbelegte Zustand bleibt nur dort, wo kein belegter Fristtext existiert (Altbestand, Modell ohne Frist, je ein Test).
- **Commit:** 65d5775

**3. [Rule 3 - Blocking] Erwartungen aus 02-04 an Antragsname und Behörde**
- **Issue:** Der Standardname ist nun „BAföG · Sommersemester 2027“, die Behörde der kanonische Eintrag mit ID. Erwartungen wie `{"name": ev.SENDER}` und „BAföG-Antrag“ in `tests/test_review.py` galten nicht mehr.
- **Fix:** Erwartungen angepasst (Konstanten `STW_NAME`, `SEMESTER_NAME`), keine Prüfschärfe verloren.
- **Commit:** 56cb819

Der Kern-API-Vertrag aus 02-04 (`review_letter`, `confirm_letter`, Routen, Vorlagen) ist erweitert, nicht ersetzt. Eine neue Datenbankmigration war nicht nötig.

## Für Folgepläne

- **02-06:** Die Übersicht und der Kalenderexport können `card.tasks[].deadline_basis` nutzen: `evidence` (Briefzitat oder eigene Belegstelle), `unevidenced` (nur ohne belegten Fristtext, mit Hinweis „ohne Belegstelle bestätigt“), `none`. Der alte `/ics/{id}`-Link bleibt wie in 02-04 beschrieben.
- **02-07:** `review_state().touched` und `changed` liefern die Operationalisierung für „nach Bearbeitung bestätigt“. Beim Antrag gilt als Abweichung nur, was weder dem gespeicherten Ausgangsvorschlag noch dem angezeigten Vorschlag entspricht. `learning_event` bleibt weiterhin leer (erster Schreiber ist 02-07).
- **02-08 (manuell):** Der Browserablauf ist weiter nicht getestet. Mit `node --check`, Server-Fragmenten und echtem HTTP-Lauf ist die Logik belegt, nicht aber Fokusführung, Sperrzustand (`readonly`/`disabled`), das Ersetzen des Antragsbereichs und die Anzeige von `<details>` im echten Browser. Das gehört in den manuellen Teil.

## Known Stubs

Keine. Bewusst nicht ergänzt: ein Standardziel „BAföG-Förderung erhalten“, wenn der Brief kein Ziel belegt. Für Altbestand (z. B. Finanzamt) wäre es falsch, deshalb bleibt das Ziel leer und muss eingegeben werden. Die Zuständigkeitstexte in `authorities.json` sind kurze Orientierungstexte ohne die zweite Fachprüfung, die für M1 bis M8 vorliegt. Das ist in der Datei selbst vermerkt.

## Threat Flags

| Flag | File | Description |
|------|------|-------------|
| threat_flag: user_quote_input | core.py (`_own_quote`) | Neues Eingabefeld „Eigene Belegstelle zur Frist“. Es wird auf Typ, Länge (500), wörtliches und eindeutiges Vorkommen im gespeicherten geschwärzten Brief und genau ein passendes Datum geprüft, bevor etwas geschrieben wird. Der Text wird nie als Freitext gespeichert, sondern nur als Textspanne aus dem Brief (T-02-09). |

T-02-10: Freitexte werden vor Speicherung maskiert (`_text`), Ansichten laufen über Jinja-Autoescaping, Statusmeldungen im JS über `textContent`.

## Self-Check: PASSED

- Gefunden: resources/bafoeg/authorities.json, web/templates/_goal_area.html, web/templates/_area_buttons.html, tests/test_review.py (107 Fälle).
- Commits 56cb819 (Aufgabe 1) und 65d5775 (Aufgabe 2) liegen auf dem Zweig `worktree-agent-a75e6cdbfa1178a06`, `git status` war danach sauber.
- `pytest -q tests`: 295 passed (frisch). STATE.md und ROADMAP.md wurden nicht verändert.
