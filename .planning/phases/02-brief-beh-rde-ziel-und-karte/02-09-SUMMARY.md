---
phase: 02-brief-beh-rde-ziel-und-karte
plan: "09"
status: complete
subsystem: ui
tags: [altbestand, pruefung, konflikt, hidden-attribut, fristverweis, fehlerseite, gap-closure]
requires: ["02-08"]
provides: [Lotse._review_tx, Handler._page, Handler._response_started, web/templates/error.html]
affects: [gsd-verify-work 2]
tech-stack:
  added: []
  patterns: [Browserwert im Test aus der ausgelieferten app.js ableiten, Fehlerbehandlung um alle GET-Routen]
key-files:
  created: [web/templates/error.html]
  modified: [web/templates/_review_form.html, web/static/app.js, web/static/app.css, core.py, evidence.py, app.py, tests/test_web.py, tests/test_design.py, tests/test_evidence.py]
key-decisions:
  - "Die Annahmeregel für draft_id im Server bleibt (null oder 10 Hexzeichen). Korrigiert wird nur, was der Browser sendet."
  - "Eine abgelehnte Bestätigung eines Altbestand-Briefs legt keinen Entwurf an; die Konfliktantwort nennt deshalb keine Entwurfs-ID."
  - "Ein Fristverweis mit Monat außerhalb 1 bis 12 wird verworfen, die Frist bleibt offen. Es wird kein Ersatzmonat geraten."
  - "Fehler in GET-Routen ergeben eine feste deutsche HTML-Seite; do_POST bleibt unverändert."
requirements-completed: [BRIEF-02, BRIEF-03, ZUORD-03]
coverage:
  - id: D1
    description: "Ein Altbestand-Brief lässt sich mit den Werten des gerenderten Formulars prüfen und bestätigen; Lernereignisse folgen der gespeicherten Freigabe."
    requirement: "BRIEF-02"
    verification:
      - kind: integration
        ref: "tests/test_web.py#test_old_letter_is_checked_and_confirmed_with_the_values_of_the_rendered_form"
        status: pass
      - kind: integration
        ref: "tests/test_web.py#test_old_letter_without_goal_names_the_area_and_stores_nothing"
        status: pass
      - kind: integration
        ref: "tests/test_web.py#test_server_still_refuses_empty_or_textual_draft_ids"
        status: pass
    human_judgment: true
    rationale: "JavaScript wird in den Tests nicht ausgeführt; der echte Klick im Browser ist offen (auf einer Kopie oder temporären Datenbank)."
  - id: D2
    description: "Nach einem 409 lässt sich ein Altbestand-Brief aus dem zurückgelieferten Formular heraus bestätigen."
    requirement: "ZUORD-03"
    verification:
      - kind: integration
        ref: "tests/test_web.py#test_name_clash_of_a_second_old_letter_can_be_solved_in_the_returned_form"
        status: pass
      - kind: integration
        ref: "tests/test_web.py#test_version_conflict_of_an_old_letter_returns_a_usable_form"
        status: pass
    human_judgment: false
  - id: D3
    description: "app.css blendet Elemente mit hidden-Attribut wirklich aus („Ändern“/„Änderung übernehmen“, „Name des neuen Antrags“)."
    verification:
      - kind: unit
        ref: "tests/test_design.py#test_hidden_attribute_beats_the_display_rules"
        status: pass
    human_judgment: true
    rationale: "Der Test belegt die CSS-Regel, nicht das Bild im Browser. Die sichtbare Wirkung ist nicht geprüft."
  - id: D4
    description: "Ein unplausibler Monat im Brieftext bringt Upload, Prüfansicht und Übersicht nicht mehr zum Absturz."
    requirement: "BRIEF-03"
    verification:
      - kind: unit
        ref: "tests/test_evidence.py#test_reference_with_an_impossible_month_is_dropped"
        status: pass
      - kind: unit
        ref: "tests/test_evidence.py#test_impossible_month_leaves_the_deadline_open_without_a_reference"
        status: pass
      - kind: integration
        ref: "tests/test_web.py#test_letter_with_an_impossible_month_is_stored_and_can_be_checked"
        status: pass
    human_judgment: false
  - id: D5
    description: "Ein unerwarteter Fehler in einer GET-Route ergibt eine deutsche Seite mit Status 500 und einen Konsoleneintrag, nie zwei Antworten."
    verification:
      - kind: integration
        ref: "tests/test_web.py#test_failing_page_answers_in_german_without_internals_and_logs_the_error"
        status: pass
      - kind: integration
        ref: "tests/test_web.py#test_error_after_the_answer_started_sends_no_second_answer"
        status: pass
    human_judgment: false
duration: 14min
completed: 2026-12-30
plan_head_before: f1d3712427b5d32f018a905b4100769543edeeb3
plan_head_after: 535b1918febc131a6e931e1771290ead52ebd6f5
commits: 12
actuals:
  tokens: 59000
  basis: touched
  tasks: 3
  commits: 12
---

# Phase 2, Plan 09: Lückenschluss für Altbestand, [hidden] und Abstürze

**Altbestand-Briefe lassen sich mit den Werten des gerenderten Formulars bis zur Karte bestätigen (auch nach einem 409), `[hidden]` hat eine wirksame CSS-Regel, und ein unplausibler Monat oder ein Fehler in einer GET-Route reißt keine Ansicht mehr ab.**

Nicht geprüft ist alles, was einen echten Browser braucht (siehe „Offene UAT-Punkte“).

## Performance

- **Dauer:** etwa 14 min
- **Beginn:** 2026-12-30T09:58:26Z
- **Aufgaben:** 3 von 3
- **Dateien:** 10 (1 neu, 9 geändert)

## Accomplishments

- **CR-01:** Das Template gibt ohne Entwurf eine leere ID aus, `app.js` sendet sie als `null`. Die Konfliktantwort nennt keinen zurückgerollten Entwurf mehr (`Lotse._review_tx`).
- **`[hidden]`:** Regel mit `display: none !important` direkt nach dem `*`-Block in `app.css`.
- **WR-01:** `find_references` verwirft Verweise mit Monat außerhalb 1 bis 12.
- **WR-02:** `do_GET` fängt unerwartete Fehler, schreibt den Traceback in die Konsole und zeigt `error.html`. Hat die Antwort schon begonnen, folgt keine zweite.

## Task Commits

1. **Aufgabe 1 (Tracer), Altbestand:** `c1c9aa4` (test), `6ebaaff` (fix), `15f3a39` (test), `f8a6e20` (fix)
2. **Aufgabe 2, `[hidden]`:** `dbd9d11` (test), `7f2f8ca` (fix)
3. **Aufgabe 3, Monat und GET-Fehler:** `753f692` (test), `b3e13cc` (fix), `555c0aa` (test), `52c203a` (fix), `c331e6d` (test), `535b191` (fix)

Tracer-Prüfung nach Aufgabe 1: `<verify>` ist rein automatisch, `human_verify_mode` steht auf `end-of-phase`; der Lauf war grün, deshalb ohne Checkpoint weiter.

## Rot- und Grün-Belege

Alle Läufe im Worktree mit `PY=C:/Users/karen/.vscode/BriefBuddy/.venv/Scripts/python.exe` und `$PY -m pytest -q -p no:cacheprovider …`.

| Zyklus | Kommando | Rot | Grün |
|---|---|---|---|
| 1A | `tests/test_web.py -k old_letter` | 5 failed: vier Fälle 400 `{"error": "Ungültige Anfrage."}`; Test ohne Ziel: `area` fehlt (`None == 'summary'`) | `-k "old_letter or server_still_refuses"`: 9 passed; `tests/test_web.py tests/test_review.py`: 192 passed |
| 1B | `tests/test_web.py -k "name_clash_of_a_second or version_conflict_of_an_old"` | 3 failed: 400 `"Diese Prüfung gehört nicht zu diesem Brief."` statt 200 | `tests/test_web.py tests/test_review.py`: 195 passed |
| 2 | `tests/test_design.py -k hidden` | 1 failed: `keine [hidden]-Regel auf oberster Ebene` | `tests/test_design.py`: 28 passed |
| 3A | `tests/test_evidence.py tests/test_web.py -k "impossible_month or months_one_and_twelve"` | 6 failed, 2 passed: `IndexError` (13, 99), Treffer mit Monat 0 und Label „8. Dezember“, Upload 500 | `tests/test_evidence.py tests/test_web.py`: 92 passed |
| 3B | `tests/test_web.py -k failing_page` | 5 failed: `http.client.RemoteDisconnected` in allen fünf Routen | `tests/test_web.py tests/test_design.py tests/test_evidence.py`: 125 passed |
| 3C | `tests/test_web.py -k answer_started` | 1 failed: `[b'200', b'500'] == [b'200']` | `tests/test_evidence.py tests/test_web.py`: 98 passed |

- **Schon vor der Änderung grün, so geplant:** `test_server_still_refuses_empty_or_textual_draft_ids` (4 Fälle) ist eine Sperre gegen das Aufweichen der Serverregel. `test_reference_months_one_and_twelve_stay_valid` (2 Fälle) sind Grenzwerte.
- **Bei der Planung nie ausgeführt** (leeres Ziel, Altbestand ohne Lernfreigabe, CSS-Regel): Rot und Grün verhielten sich wie im Plan beschrieben.
- **Gegenprobe Zyklus 1A:** Nur das Template geändert, blieben alle 5 Tests rot. „Nur app.js“ wurde hier nicht erneut gemessen (Messung aus der Planung: rot).
- **Gegenprobe CSS-Test** (temporäre CSS-Dateien): Regel nur im Kommentar, nur in `@media` und ohne `!important` werden abgelehnt, die echte Regel besteht.

## Gesamtlauf nach dem letzten Code-Commit (`535b191`)

Gruppenkommando aus Aufgabe 3, nur `PY=` ersetzt:

```
web: exit 0, 98 passed in 44.49s
review: exit 0, 163 passed in 29.59s
rest: exit 0, 158 passed in 29.10s
freigabe: exit 0, 1 passed in 0.05s
datenbank: gleich
```

Zusammen 419 Tests unter `tests/` (392 vorher, 27 neu) und die Freigabeprüfung. `git status --short` danach leer.

## Akzeptanzkriterien

| Kriterium | Ergebnis |
|---|---|
| `review.draft_id or ''` im Template | 1 |
| `draftId \|\| null` in app.js | 1 |
| `with self._review_tx(letter_id)` in core.py | 2 |
| `diff` von `Handler._review` gegen `d760aeb` | Exit 0, keine Ausgabe |
| `^\[hidden\]` in app.css | 1; `test_contrast_pairs` und `test_no_external_urls` grün |
| `1 <= month <= 12` in evidence.py | 1 |
| `_response_started` in app.py | 4 |

## Prüfungen zu den Verboten

| Verbot | Ergebnis |
|---|---|
| `data/lotse.db` nicht beschreiben oder als Datenbank öffnen | Gesamtlauf: „datenbank: gleich“. Alle neuen Tests arbeiten in `tmp_path`; `app.py` wurde nicht gestartet. |
| Öffnen von `/pruefung/<id>` bestätigt nichts und legt keinen Entwurf an | `test_old_letter_is_checked_…` prüft nach dem Öffnen, dass `review_draft`, `confirmed_card`, `learning_event` und `application` leer sind. Gleichstand ohne Vorauswahl: vorhandener Test in `tests/test_review.py`, grün. |
| Annahmeregel für `draft_id` nicht gelockert | `test_server_still_refuses_…` grün, `diff` leer. |
| Fehlerantwort ohne Brieftext, Typ, Meldung, Pfad; Eintrag in der Konsole | `test_failing_page_…` und `test_error_after_the_answer_started_…` grün. |

## Decisions Made

- Neue Docstrings und Kommentare folgen der jeweiligen Datei: Englisch in `core.py` und `app.py`, Deutsch in `evidence.py`, Tests und CSS.
- Sonst wie im Plan.

## Deviations from Plan

**1. [Rule 2 - fehlende Absicherung] Zusätzlicher Test für den `/review`-Weg von `_review_tx`**
- **Gefunden bei:** Aufgabe 1, Zyklus B
- **Problem:** Der geplante 409-Test erreicht nur `confirm_letter`. Die Änderung an `review_letter` wäre ohne roten Test geblieben.
- **Lösung:** `test_version_conflict_of_an_old_letter_returns_a_usable_form` (Routen `review` und `confirm`, veraltete Version), vorher in beiden Fällen rot. Der Fall ist im normalen Browserablauf kaum erreichbar (Version ungleich 1 ohne Entwurf); er sichert die Regel ab.
- **Commit:** `15f3a39`

**Umfang:** ein Test mit zwei Fällen mehr, kein zusätzlicher Produktionscode.

## Issues Encountered

Die 12 Task-Commits tragen als Co-Autor „Claude Opus 5.6“ (Vorgabe aus dem Auftrag). Ausgeführt hat Claude Sonnet 5.6. Die Historie wurde nicht umgeschrieben.

## Offene UAT-Punkte (`/gsd-verify-work 2`)

Nichts davon ist geprüft.

1. Leere temporäre Datenbank: Vor „Ändern“ ist in jedem Bereich nur „Ändern“ sichtbar, danach nur „Änderung übernehmen“, nach dem Übernehmen wieder nur „Ändern“. „Name des neuen Antrags“ erscheint nur bei „Neuen Antrag anlegen“. Einmal mit Maus, einmal mit Tastatur.
2. Einen Altbestand-Brief im Browser bestätigen, auf einer Kopie oder temporären Datenbank, nicht zuerst am echten Bestand.
3. Die übrigen Browserpunkte aus `02-VERIFICATION.md` (`human_verification`).

## Known Stubs

Keine.

## User Setup Required

Keine.

## Next Phase Readiness

- Die drei Lücken aus `02-VERIFICATION.md` sind im Code geschlossen; die erneute Verifikation und die Browserprüfung stehen aus.
- Unverändert und bewusst außerhalb des Plans: `do_POST` zeigt bei 500 weiter Ausnahmetyp und Meldung; `--offline` ohne `--db` nutzt weiter `data/lotse.db`.
- `STATE.md` und `ROADMAP.md` wurden nicht geändert (Aufgabe des Orchestrators).

## Self-Check: PASSED

- `web/templates/error.html` vorhanden, alle 12 Task-Commits sind Vorfahren von `HEAD`.
- `uat.classify-coverage`: 5 Einträge, keine Fehler (D1 und D3 gehen an den Menschen).
- `requirements.ready-ids` meldet bei `gap_closure: true` keine fertige ID; `REQUIREMENTS.md` bleibt deshalb unverändert. `requirements-completed` oben ist die vorgeschriebene Kopie aus dem Plan.
