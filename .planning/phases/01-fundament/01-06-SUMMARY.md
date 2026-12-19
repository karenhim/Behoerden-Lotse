---
phase: 01-fundament
plan: 06
subsystem: ui
tags: [http-server, consent, csrf, dns-rebinding, upload, vanilla-js, jinja2]

requires:
  - phase: 01-fundament
    provides: "Plan 01-02/01-03: core.Lotse.start_letter/correct_letter, normalize_consent, Fixtures web/lotse/letter_file"
  - phase: 01-fundament
    provides: "Plan 01-05: base.html mit Block scripts, app.css (.hinweis, .fehler, .ki-hinweis, .knopf), GET /static"
  - phase: 01-fundament
    provides: "Plan 01-08: Architekturtests (app.py bleibt reine Routenschicht)"
provides:
  - "Handler._guard(is_post): Host-, Origin- und X-Lotse-Prüfung (403) für jede Anfrage"
  - "Feste Prüfreihenfolge in POST /api/letters: Guard, Einwilligung, X-Sample, Endung, Länge (411/400/413), erst dann Temp-Datei"
  - "X-Sample: Beispielbriefe aus gold/samples ohne Körper und ohne Temp-Datei"
  - "POST /api/letters/<id>/korrektur (ruft nur core.Lotse.correct_letter)"
  - "Einwilligungsdialog mit drei getrennten, nicht angekreuzten Kästchen; Lernen gesperrt ohne Speichern"
  - "web/static/app.js: Upload und Korrektur per fetch, Meldungen nur per textContent"
affects: [01-07]

actuals:
  tokens: 30000
  tasks: 2
  commits: 2
plan_head_before: 41ee1a9a4f2e1a1079e2fa25f977fb0cbd925399
plan_head_after: 0e16f7053e3974f493ce99a479e90a20ec12f61a
commits: 2

tech-stack:
  added: []
  patterns:
    - "Jeder Prüfschritt in do_POST antwortet sofort und liest den Körper nicht; Temp-Datei erst nach allen Prüfungen, Löschen in finally"
    - "Browser setzt nur das vom Server escapte Fragment per innerHTML ein, alle Meldungen per textContent"
    - "Korrekturformular wird per Ereignisdelegation auf #ergebnis bedient, weil es erst mit dem Ergebnis entsteht"

key-files:
  created:
    - web/static/app.js
  modified:
    - app.py
    - tests/test_web.py
    - web/templates/upload.html
    - web/templates/_result.html

key-decisions:
  - "_body(limit=None): ein Parameter für die 10-000-Byte-Grenze der Korrektur statt einer zweiten Lesefunktion; Meldungen (413, leer) unterscheiden Upload und kleine Anfrage"
  - "Beispielbrief-Optionen tragen den Dateinamen mit .txt als value (passt zu X-Sample), die Beschriftung ist der Name ohne Endung"
  - "core.NotFound wird in do_POST zu 404 (vor dem allgemeinen CoreError-400), damit unbekannte Brief-IDs 404 liefern"
  - "Ohne Auswahl und ohne Senden schickt app.js trotzdem einen Aufruf, damit die Meldung zur Einwilligung vom Server kommt (eine Quelle für den Text)"

patterns-established:
  - "Tests prüfen HTML mit html.parser (Attribute, Optionen) statt mit Zeichenketten-Suche, wo die Struktur zählt"

requirements-completed: [DATA-02, DATA-03, DATA-01, FUND-05]

duration: 25min
completed: 2026-12-19
status: complete
---

# Phase 01 Plan 06: Einwilligungsdialog und Absicherung des lokalen Servers Summary

**Lokaler Server weist fremde Hosts, fremde Origins und Anfragen ohne X-Lotse mit 403 ab und beantwortet kaputte Uploads mit 411/400/413 ohne Spuren; die Oberfläche bietet drei getrennte, nicht angekreuzte Einwilligungen (Lernen nur mit Speichern), Kamera und Datei als zwei Knöpfe, Sprachwahl, Beispielbriefe und ein Korrekturformular nur bei Lern-Einwilligung.**

## Performance

- **Duration:** ca. 25 min
- **Completed:** 2026-12-19
- **Tasks:** 2
- **Files:** 5 (1 neu, 4 geändert)

## Accomplishments

- Aufgabe 1: `Handler._guard` (Host gegen DNS-Rebinding, Origin gegen fremde Seiten, `X-Lotse: 1` bei POST), `_body` mit 411/400/413/400-leer ohne den Körper zu lesen, feste Prüfreihenfolge in `_create_letter`, `LETTER_ID`.
- Aufgabe 2: `upload.html` (Formular `brief-form`, drei Kästchen, Foto/Datei/Beispielbrief, Sprachwahl), `_result.html` (Korrekturformular nur bei `consent.learn`), `app.js` (Sperre Lernen ohne Speichern, Upload und Korrektur per `fetch`), `app.py` (`X-Sample`, Korrektur-Route, Beispielbriefe auf `GET /`).
- `app.py` bleibt reine Routenschicht: `test_app_has_no_sql_and_no_domain_imports` grün.

## Task Commits

1. **Aufgabe 1: Server absichern** - `0af844b` (fix)
2. **Aufgabe 2: Einwilligungsdialog, Kamera, Sprachwahl, Korrektur** - `0e16f70` (feat)

## Belege (verification-before-completion)

### Rot vor Grün, Aufgabe 1 (Tests geschrieben, App-Code noch unverändert)

Befehl: `python -m pytest -q tests/test_web.py`

```
FAILED tests/test_web.py::test_post_without_lotse_header_is_rejected - assert...
FAILED tests/test_web.py::test_foreign_origin_is_rejected - assert 200 == 403
FAILED tests/test_web.py::test_foreign_host_is_rejected - assert 200 == 403
FAILED tests/test_web.py::test_missing_content_length_is_411 - AssertionError...
FAILED tests/test_web.py::test_empty_upload_is_rejected - assert 500 == 400
FAILED tests/test_web.py::test_security_headers_on_every_response - assert [2...
6 failed, 11 passed in 9.62s
```

Die 11 sofort grünen Tests (413, Dateiendung, ungültige Einwilligungswerte, Temp-Datei) sichern bereits vorhandenes Verhalten aus Plan 01-02 ab, wie der Plan es vorsieht ("bestehend; durch die neuen Tests belegt").

### Rot vor Grün, Aufgabe 2 (Tests geschrieben, Oberfläche und Route fehlen)

Befehl: `python -m pytest -q tests/test_web.py`

```
FAILED tests/test_web.py::test_consent_checkboxes_start_unticked - AssertionE...
FAILED tests/test_web.py::test_send_notice_visible - assert 'Ohne Senden kann...
FAILED tests/test_web.py::test_camera_and_file_inputs - assert ('Foto aufnehm...
FAILED tests/test_web.py::test_language_choice - assert '<select name="lang"'...
FAILED tests/test_web.py::test_sample_letter_by_header - assert (400 == 200)
FAILED tests/test_web.py::test_correction_form_only_with_learning_consent - a...
FAILED tests/test_web.py::test_correction_route - assert 404 == 200
FAILED tests/test_web.py::test_correction_route_refuses_without_learning_consent
FAILED tests/test_web.py::test_app_js_wires_consent - assert (404 == 200)
9 failed, 20 passed in 15.95s
```

Sofort grün (erwartet, siehe Plan): `test_learn_without_store_via_web`, `test_sample_with_refused_send_is_checked_first`, `test_result_fragment_escapes_letter_content`.

### Mutationslauf für `test_result_fragment_escapes_letter_content`

In `app.ENV` vorübergehend `autoescape=False` gesetzt (`app.py` Zeile 42), dann `python -m pytest -q tests/test_web.py::test_result_fragment_escapes_letter_content`:

```
E           AssertionError: send=1&store=1&learn=1
E           assert '&lt;script&gt;alert(1)&lt;/script&gt;' in '<section class="result">\n  <h2>Ergebnis</h2>\n  <dl>\n    <dt>Absender</dt>\n    <dd><script>alert(1)</script></dd>\...
1 failed in 0.83s
```

Mutation danach zurückgenommen (`autoescape=select_autoescape(["html"])`, `git diff` zeigt keine Änderung an dieser Zeile); `python -m pytest -q tests/test_web.py::test_result_fragment_escapes_letter_content` meldet danach `1 passed in 0.86s`.

### Frisch ausgeführte `<automated>`-Kommandos (Stand nach dem letzten Code-Commit)

| Kommando | Ausgabe |
|---|---|
| `python -m pytest -q tests/test_web.py` | `29 passed in 16.22s` |
| `python -m pytest -q tests/test_web.py tests/test_architecture.py` | `39 passed in 17.02s` |
| `python -m pytest -q` | `131 passed in 30.16s` |

Akzeptanzkriterien (frisch):

- Aufgabe 1, `-k "lotse_header or origin or host or 411 or empty or 413 or suffix or invalid_consent or temp_file or security_headers"`: `14 passed, 3 deselected`
- Aufgabe 2, `-k "consent_checkboxes or send_notice or camera or language or sample_letter or learn_without_store or correction or app_js or result_fragment_escapes"`: `11 passed, 18 deselected`
- `tests/test_web.py::test_camera_and_file_inputs` und `tests/test_architecture.py::test_app_has_no_sql_and_no_domain_imports`: `2 passed`
- `grep -c` auf `app.py`: `X-Lotse` 2, `411` 3, `_guard` 3; auf `upload.html`: `capture="environment"` 1, `accept="image/*,application/pdf"` 1, „Ohne Senden kann der Lotse den Brief nicht lesen.“ 1; auf `app.js`: `textContent` 4
- `node --check web/static/app.js`: ohne Ausgabe (Syntax in Ordnung)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Testfehler] Option-Prüfung der Beispielbriefe zu eng formuliert**
- **Found during:** Aufgabe 2, erster Grün-Lauf
- **Issue:** Mein Test erwartete den Dateinamen ohne Endung als `value` der Option; der Plan nennt aber nur „GET / listet finanzamt_01 als Option“, und `X-Sample` verlangt `finanzamt_01.txt`
- **Fix:** `value="finanzamt_01.txt"`, Beschriftung `finanzamt_01`; Test prüft genau diese Option
- **Files modified:** tests/test_web.py
- **Commit:** 0e16f70

**2. [Rule 2 - Fehlende Kernfunktion] Meldungen für die kleine Korrektur-Anfrage**
- **Found during:** Aufgabe 2
- **Issue:** `_body` meldete bei zu großer oder leerer Korrektur-Anfrage „Datei zu groß (höchstens 15 MB)“ bzw. „Leere Datei“, was für ein JSON-Formular falsch ist
- **Fix:** `_body(limit=None)` unterscheidet Upload und kleine Anfrage (`Anfrage zu groß.`, `Leere Anfrage.`)
- **Files modified:** app.py
- **Commit:** 0e16f70

Sonst: Plan wie geschrieben ausgeführt.

## Bekannte Lücken (laut Plan bewusst akzeptiert)

- Das Umschalten nach D-23 im Browser (`learn` gesperrt, solange `store` aus ist; Häkchen weg beim Abwählen) prüft in Phase 1 kein Browser-Test; `test_app_js_wires_consent` ist nur eine Präsenzprüfung. Abgesichert: Serverseite durch `test_learn_without_store_via_web`; Oberfläche durch den `<human-check>` am Phasenende (siehe unten).
- Der `<human-check>` aus Aufgabe 2 (`python app.py --offline` bedienen, Kamera auf dem Handy) ist nicht ausgeführt; er ist für das Phasenende vorgesehen (`human_verify_mode` end-of-phase).

## Known Stubs

Keine.

## Threat Flags

Keine neue Angriffsfläche über das Bedrohungsmodell des Plans hinaus (T-01-20 bis T-01-24 durch die genannten Tests abgedeckt).

## Self-Check: PASSED

- Dateien vorhanden: `web/static/app.js`, `web/templates/upload.html`, `web/templates/_result.html`, `app.py`, `tests/test_web.py`
- Commits `0af844b` und `0e16f70` sind in `HEAD` enthalten
- `commits: 2` gemessen aus `git rev-list --count 41ee1a9..HEAD`
