---
phase: 02-brief-beh-rde-ziel-und-karte
plan: "06"
status: complete
subsystem: uebersicht-zuordnung-kalender
tags: [zwei-schreiben, offene-nachweise, fristbezug, behoerdenuebersicht, kalenderexport, meilensteine]
requires: ["02-03", "02-05"]
provides: [evidence.py, Lotse.application_status, Lotse.case_overview, core.bafoeg_steps, Route /ics/{brief}/{frist}, Route /pruefung/{id}, gezieltes Hinzufügen per /?antrag=&verweis=]
affects: [02-07, 02-08]
tech-stack:
  added: []
  patterns: [Zuordnung zur Lesezeit ableiten statt speichern, Freigabe über SHA-256 bei jedem Laden prüfen, Kontext des gezielten Uploads im unveränderlichen Original des Entwurfs]
key-files:
  created: [evidence.py, web/templates/review.html]
  modified: [core.py, app.py, web/static/app.js, web/templates/overview.html, web/templates/upload.html, web/templates/_review_form.html, tests/test_evidence.py, tests/test_web.py, tests/test_core.py, tests/test_review.py]
key-decisions:
  - "Offene Nachweise, Eingangsmeldungen und die Herkunft einer Frist werden bei jedem Lesen aus den bestätigten Karten abgeleitet (evidence.build_status) und nicht gespeichert. Es gibt keine neue Migration, user_version bleibt 2."
  - "Ein Nachweis gilt nur als erledigt, wenn ein späteres Schreiben desselben Antrags ihn in einem nicht verneinten Satz als eingegangen meldet und genau eine offene Aufgabe fachlich dazu passt. Bei zwei möglichen Treffern bleibt alles offen."
  - "Eine Frist aus einem früheren Schreiben gilt nur bei ausdrücklichem Bezug („Frist aus unserem Schreiben vom 8. April“) auf genau ein Schreiben desselben Antrags, in dem genau eine passende Aufgabe eine belegte Frist trägt. Das Bezugsdatum selbst wird nie zur Frist; in der gespeicherten Karte des Folgeschreibens bleibt die Frist leer."
  - "Wurde der Erstbrief erst nach dem Folgeschreiben bestätigt, bleibt die Frist ein Vorschlag („Frist noch zu klären“, ohne Kalenderlink). Er gilt als bestätigt, wenn der Erstbrief gezielt über „Brief vom … hinzufügen“ für genau dieses Datum zum Antrag hinzugefügt und geprüft wurde."
  - "Der Kalenderexport kennt nur noch bestätigte Fristen mit Belegstelle (deadline_basis = evidence), je Frist eine Datei. Der alte Link /ics/{brief} liefert nur bei genau einer solchen Frist."
requirements-completed: [BRIEF-03, BRIEF-04, BRIEF-05, ZUORD-04, MEIL-01, DATA-05]
duration: 3 h
completed: 2026-12-25
plan_head_before: ad4a6963734b6f6f968b0aaa16ac943386118522
plan_head_after: aa19e8dec74b93831abbf6ec03baa266591a64b3
actuals:
  tokens: 24100
  tasks: 3
  commits: 3
---

# Phase 2, Plan 06 – Zwei Schreiben, ein Antrag: Übersicht, Quellen und Kalender

Nach dem zweiten Schreiben zeigt die Behördenübersicht die offene Aufgabe zuerst, die belegte Frist mit dem Zitat aus dem ersten Brief und das Handlungszitat aus dem zweiten, jeweils mit Briefdatum und ohne Aufklappen. Der Nachweis, den das Amt als eingegangen meldet, steht unter „Erledigte Nachweise“. Fehlt der Erstbrief, steht dort „Keine Frist gefunden“, das Verweiszitat und der Link „Brief vom 8. April hinzufügen“, der den Antrag in den Upload mitnimmt. Jede bestätigte, belegte Frist hat eine eigene Kalenderdatei.

## Was gebaut wurde

- **evidence.py** (neu, nur lesend, ohne Datenbank): `find_receipts` (Satz mit „eingegangen“ oder „liegt uns vor“, nicht verneint), `find_references` (Satz mit „Frist“ und „Schreiben vom 8. April“, Jahr aus dem Folgebrief abgeleitet), `same_document` (Kennwörter ohne Art-Zusätze wie „Bescheinigung“, `Formblatt 3` ungleich `Formblatt 4`, gemeinsamer Wortteil ab 8 Zeichen, z. B. „Mitgliedsbescheinigung“ zu „Mitgliedschaft“) und `build_status`. Es sortiert nach Briefdatum, zieht eine spätere Aufgabe über die frühere (nie zwei Aufgaben desselben Briefes), meldet Erledigung nur bei genau einem Treffer und löst den Fristbezug nur auf, wenn Zielbrief und Aufgabe eindeutig sind. D-04: belegte Fristen aufsteigend, danach „Frist noch zu klären“.
- **Kern** (`core.py`): `application_status`, `case_overview` (Behörde → Antrag → Aufgaben → Schritte → Briefkarten, dazu `pending` für Entwürfe und Altbestand), `bafoeg_steps` (liest die acht Schritte und gibt nur Inhalt, Zitat und Portallink aus, wenn die SHA-256 über Schritt und Quelle der Freigabe in `review.json` entspricht; sonst ein Platzhalter „Schritt M3 (noch nicht freigegeben)“ ohne Text), `application_brief`, `start_letter(context=…)`, `ics_for(brief, frist)`, `review_state` mit `context` und `relations`.
- **Gezieltes Hinzufügen**: `/?antrag=<id>&verweis=<datum>` wird serverseitig gegen die Datenbank geprüft (unbekannter Antrag oder falsches Datum wird ignoriert). Das JS hängt `application` und `reference` an den Upload, der Kern prüft beides erneut vor dem Modellaufruf (400 bei unbekanntem Antrag). Der Kontext liegt im unveränderlichen Original des Entwurfs. Der Antrag wird im Prüfschritt vorgewählt, das Formular nennt „Du hast diesen Brief zum Antrag … hinzugefügt, gesucht war das Schreiben vom …“ und warnt bei abweichendem Briefdatum.
- **Übersicht** (`overview.html`): Hierarchie wie oben, „Nächster Schritt“ (M3 Nachweise nachreichen mit Upload-Portal, nur bei offener Aufgabe und freigegebenem Schritt), acht Schritte mit Quell-URL, Abrufdatum und Zitat, „Noch keinem Meilenstein zugeordnet“ mit den Briefkarten, KI-Anteile in `<details>` mit Kennzeichnung. Entwürfe und Altbestand stehen getrennt unter „Noch nicht bestätigte Briefe“ mit „Prüfen“ (neue Seite `/pruefung/{id}`, 404 für Unbekanntes oder Ungespeichertes).
- **Kalender**: `GET /ics/{brief}/{frist}`; Datum, Handlung und Beschreibung (Behörde, Antrag, Belegstelle) kommen aus den bestätigten Endwerten, keine KI-Erklärung. Entwurf, Altbestand, ungespeichert, unbelegtes Datum, fremde Frist-ID und mehrdeutiger Alt-Link ergeben 404.
- **Prüfschritt**: zeigt vor dem Bestätigen, welche Eingangsmeldungen und Fristbezüge das Schreiben enthält („Das Datum des Verweises ist keine Frist“).

## Rot-/Grün-Belege (Kommando `.venv\Scripts\python.exe -m pytest -q …`, ausgeführt im Worktree)

| Schritt | Ergebnis |
|---|---|
| Baseline vor Beginn | 295 bestanden (laut 02-05, gleicher Stand) |
| Rot Aufgabe 1 (`tests/test_evidence.py`) | 11 fehlgeschlagen, 13 bestanden. Gründe: `Lotse.application_status` und `evidence` fehlen. Der Test „Bezugsdatum wird nie Frist in der gespeicherten Karte“ war schon grün (Schutztest gegen Rückfall, der Kern verknüpft nichts). |
| Grün Aufgabe 1 | `tests/test_evidence.py tests/test_review.py`: 131 bestanden; `tests`: 307 bestanden |
| Rot Aufgabe 2 (`tests/test_web.py`) | 8 fehlgeschlagen, 39 bestanden (`core.bafoeg_steps`, `case_overview`, Kontext-Upload, `/pruefung` fehlen, Übersicht ohne Hierarchie) |
| Grün Aufgabe 2 | `tests/test_web.py`: 47 bestanden; `tests/test_web.py tests/test_evidence.py tests/test_bafoeg_sources.py tests/check_bafoeg_approval.py`: 81 bestanden; `tests`: 315 bestanden (ein überholter Test in `test_review.py` auf die neue Hierarchie umgestellt) |
| Rot Aufgabe 3 (`tests/test_core.py tests/test_web.py tests/test_review.py`) | 6 fehlgeschlagen, 157 bestanden. Gründe: `ics_for()` kennt keine Frist-ID, `/ics/{brief}` lieferte aus dem KI-Entwurf (200 statt 404) |
| Grün Aufgabe 3 | dieselben Dateien: 163 bestanden; danach Review-Vorschau (neuer Test, erst rot mit `KeyError: 'relations'`) und `tests`: 320 bestanden |
| Abschluss, frisch | `pytest -q tests`: **320 passed in 69.45s** (Baseline 295, netto plus 25) |
| Freigabe | `pytest -q tests/check_bafoeg_approval.py`: 1 passed |
| JS-Syntax | `node --check web/static/app.js`: ohne Fehler |
| Echter Prozess | `python app.py --offline --no-open --port 8791 --db <Scratch-DB>` im Scratchpad: `/` 200, `/?antrag=0123456789&verweis=…` 200 (ohne Kontext), `/uebersicht` 200, `/pruefung/0123456789` 404, `/ics/0123456789/0123456789` 404. Prozess beendet (kein Listener mehr auf 8791). `data/` des Hauptverzeichnisses blieb unberührt. |

Kalender, getrennt nach vor und nach der Bestätigung: Der Entwurf liefert keine Datei (Kern: `test_ics_for_needs_a_confirmed_evidenced_deadline`, Web: `test_ics_download`). Nach der Bestätigung gibt es je belegter Frist eine Datei mit dem Endwert, auch nach Korrektur (Datum 2. Mai statt KI-Datum 29. April, geänderter Aufgabentext im SUMMARY).

## Abdeckung der Verhaltensanforderungen

- **Teamfälle** (`testfaelle/bafoeg/01-` und `02-nachforderung`, beide Reihenfolgen der Bestätigung): April zeigt nur Formblatt 3 offen bis 29. April 2027, die Immatrikulationsbescheinigung erledigt. Mai zeigt die Lohnabrechnung für März bis 24. Mai 2027, die Mitgliedsbescheinigung der Krankenkasse erledigt. Aufgabenzitat und Briefdatum stammen aus dem Folgeschreiben, Fristzitat und Briefdatum aus dem Erstbrief.
- **Ohne Erstbrief**: Frist unbekannt, Verweiszitat sichtbar, Link zum gezielten Upload. **Fremder Antrag** mit Brief gleichen Datums: keine Frist, kein Beleg. **Bezugsdatum ohne Brief** (Erstbrief vom 9. statt 8. April): nicht aufgelöst.
- **Reine Regeln** (`tests/test_evidence.py`): Sortierung D-04, Eingangsmeldung mit zwei möglichen Treffern ändert nichts, verneinter Satz ist keine Meldung, doppelter Verweissatz löst einmal auf, Formblatt 4 verdrängt Formblatt 3 nicht.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Neue Datei `web/templates/review.html` und Anpassung `app.js`**
- **Issue:** Ungeprüfte alte Briefe sollen „zum Prüfen angeboten“ werden. Dafür gab es keine Seite, und `app.js` brach ohne `#brief-form` ab.
- **Fix:** `/pruefung/{id}` mit der vorhandenen Prüfansicht; `app.js` verlangt nur noch `#ergebnis`, der Upload wird nur bei vorhandenem Formular eingerichtet.
- **Commit:** 5f4ee87

**2. [Rule 1 - Plan-Anpassung] Bestehende Tests auf den neuen Vertrag umgestellt**
- `test_ics_for_stored_letter` und `test_ics_download` verlangten Export aus dem KI-Vorschlag; das schließt der Plan ausdrücklich aus (Kern- und Webtest ersetzt). `test_overview_shows_the_review_status` erwartete „Bestätigt“ in der alten Tabelle, nun die Hierarchie. Die Prüfschärfe ist gestiegen, nicht gesunken.
- **Commits:** 5f4ee87, aa19e8d

**3. [Rule 3 - Hinweis zum Ablauf] `evidence.py` entstand vor den Tests**
- Ein erster Entwurf von `evidence.py` wurde vor den Tests geschrieben. Ich habe ihn aus dem Arbeitsbaum entfernt, die Tests geschrieben und den roten Lauf gegen den Stand ohne `evidence.py` aufgenommen (siehe Tabelle). Danach habe ich denselben Entwurf zurückgelegt und anhand der roten Tests nachgebessert (Aufgaben eines Briefes werden nie zusammengeführt, „Lohnabrechnung“ nicht als Art-Zusatz gestrichen). Das ist kein sauberes Rot-Grün im Sinn von „Test zuerst, Code danach neu“, und so ist es hier festgehalten.

## Offene Punkte und Grenzen (bitte lesen)

- **Bestätigung der nachträglichen Aktualisierung ist nicht gespeichert.** Wird der Erstbrief nicht über „Brief vom … hinzufügen“, sondern auf anderem Weg nach dem Folgeschreiben bestätigt, zeigt die Übersicht die Frist nur als „Vorschlag, noch nicht bestätigt“ mit beiden Zitaten, ohne Kalenderlink (der Kalenderlink an der Karte des Erstbriefs bleibt). Einen Knopf „Aktualisierung bestätigen“ gibt es nicht, weil er eine Speicherung bräuchte (neue Spalte oder Tabelle, Migration 003). Das ist eine Schemaentscheidung (Regel 4) und wurde nicht ohne Rückfrage getroffen. Der gezielte Upload deckt den im Plan beschriebenen Ablauf ab. Entscheidung für 02-07 oder 02-08: Migration 003 mit einem Verweis `card_task → card_task` und Bestätigungszeitpunkt, oder es bei diesem Stand belassen.
- **Zuordnung der Dokumente ist eine Heuristik** (Kennwörter, Wortteil ab 8 Zeichen). Sie ist bewusst vorsichtig: bei mehr als einem Treffer bleibt die Aufgabe offen und die Frist unbekannt. Sie ist an den zwei erfundenen Teamfällen und synthetischen Fällen geprüft, nicht an echten Briefen. Gleiche Dokumentnamen mit verschiedenen Zeiträumen („Lohnabrechnung Januar“ und „… Februar“) kann sie nur über getrennte Briefe oder die Mehrdeutigkeitsregel auseinanderhalten.
- **Erledigung nicht an der Karte gespeichert**: `card_task.receipt_status` bleibt `open`. Der Stand „erledigt“ wird zur Lesezeit abgeleitet. Falls 02-07/02-08 das Feld brauchen, muss es dort geschrieben werden.
- **Browserablauf nicht getestet** (Link „Brief hinzufügen“ mit gesetztem Kontext im echten Browser, Prüfseite `/pruefung/{id}`, `<details>`, Fokus). Belegt sind Server-Fragmente, `node --check`, echter HTTP-Lauf und Offline-Tests. Gehört zum manuellen Teil von 02-08.
- Das Meilenstein-Gerüst „Noch keinem Meilenstein zugeordnet“ zeigt alle Briefkarten, weil es in Phase 2 keine Zuordnung zu Schritten gibt (laut Roadmap Phase 3).
- `resources/bafoeg/milestones.json`, `source_excerpts.json` und `review.json` sind unverändert; `tests/check_bafoeg_approval.py` besteht weiter.

## Known Stubs

Keine. Die Behördentexte in `authorities.json` bleiben Orientierungstexte ohne Zweitprüfung (wie in 02-05); sie erscheinen unter dem Behördennamen.

## Threat Flags

| Flag | File | Description |
|------|------|-------------|
| threat_flag: query_context | app.py (`_upload_target`, `_create_letter`), core.py (`_checked_context`) | Neue Eingaben `antrag`/`verweis` und `application`/`reference` aus Adresszeile und Upload. Antrag-ID wird gegen das Muster und die Datenbank geprüft, das Datum gegen ISO, beides im Kern vor dem Modellaufruf erneut. Gespeichert wird nur eine geprüfte ID und ein Datum im Original des Entwurfs (T-02-11). |

T-02-11 (Vorgangsbezug): Verweise werden nur innerhalb desselben Antrags aufgelöst, mehrdeutige Bezüge bleiben offen. T-02-12 (Kalenderexport): nur gespeicherte, bestätigte, belegte Frist des angefragten Briefes, auch unter dem alten Link. T-02-13 (Portalhinweis): Portallinks und Texte erscheinen nur, wenn die SHA-256 der Freigabe zum aktuellen Inhalt passt (`test_unreleased_step_content_never_reaches_the_page`).

## Self-Check: PASSED

- Gefunden: evidence.py, web/templates/review.html, tests/test_evidence.py, tests/test_web.py, tests/test_core.py, tests/test_review.py.
- Commits 4ff4197, 5f4ee87 und aa19e8d liegen auf `worktree-agent-a66961d4a04f0e316` (`git rev-list --count ad4a696..HEAD` = 3 vor dieser Zusammenfassung).
- `pytest -q tests`: 320 passed (frisch). `tests/check_bafoeg_approval.py`: 1 passed. STATE.md, ROADMAP.md, milestones.json, source_excerpts.json und review.json wurden nicht verändert (`git diff --name-only ad4a696 HEAD` ohne Treffer).
