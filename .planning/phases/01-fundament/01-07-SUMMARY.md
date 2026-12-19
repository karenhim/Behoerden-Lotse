---
phase: 01-fundament
plan: 07
subsystem: ui
tags: [http-server, jinja2, navigation, dashboard, ics, iframe-sandbox, csp]

requires:
  - phase: 01-fundament
    provides: "Plan 01-04: Tabelle corrections mit origin user/legacy, import_legacy, Kostenprotokoll"
  - phase: 01-fundament
    provides: "Plan 01-05/01-06: base.html, upload.html, _result.html, app.css, Handler mit _guard und _send, LETTER_ID"
  - phase: 01-fundament
    provides: "Plan 01-03: core.Lotse.pilot_stats, ics_for"
provides:
  - "core.Lotse.overview(): gespeicherte Briefe (consent_store = 1), neueste zuerst, ohne Altbestand"
  - "core.Lotse.dashboard(): Briefe je Einwilligungskombination, Nutzerkorrekturen, Altbestand als Zahl, stats"
  - "Navigation mit drei Reitern in base.html (Variable active, aria-current am aktiven Reiter)"
  - "Routen GET /uebersicht, /lernen, /baseline, /ics/<id>"
  - "BASELINE_PATH, BASELINE_CSP; _send lässt Zusatzheader gleichnamige Sicherheitsheader ersetzen"
  - "Kalender-Link im Ergebnis nur bei gespeichertem Brief mit Frist"
affects: [01-09, phase-verification]

actuals:
  tokens: 9000
  tasks: 2
  commits: 2
plan_head_before: d3f3280a665f0fcda2dcb279161cb6740f027638
plan_head_after: cff28a6696f7458412b8ac890202ca81a70b6d0f
commits: 2

tech-stack:
  added: []
  patterns:
    - "Zusatzheader in _send ersetzen gleichnamige Standardheader (Vergleich ohne Groß-/Kleinschreibung), es wird nie ein Header doppelt gesendet"
    - "Baseline-Seite mit Inline-Skript nur im Sandbox-iframe, abgesichert durch eigene CSP auf GET /baseline"
    - "Seiten lesen Daten nur über core (overview/dashboard/ics_for); app.py enthält kein SQL"

key-files:
  created:
    - web/templates/overview.html
    - web/templates/learn.html
  modified:
    - core.py
    - app.py
    - web/templates/base.html
    - web/templates/_result.html
    - web/static/app.css
    - tests/test_web.py

key-decisions:
  - "Altbestand erscheint im Lern-Dashboard nur als Zahl (Altbestand (importiert): N), nie als Liste und nie in der Behördenübersicht (D-10)"
  - "Frist wird in Übersicht und Ergebnis im gespeicherten ISO-Format gezeigt (2027-01-15), wie schon im Ergebnis-Fragment"
  - "_send behält den Parameternamen extra (so im Code seit Plan 01-05); nur die Überschreiblogik kam dazu"
  - "GET /baseline liest die Datei bei jedem Abruf (kein Zwischenspeicher), damit ein neues python viewer.py sofort sichtbar ist"

patterns-established:
  - "Leerzustände als <p class=\"hinweis\"> mit Satz und Link oder Befehlen statt leerer Tabellen"

requirements-completed: [FUND-06, FUND-05, FUND-07, FUND-02]

duration: 20min
completed: 2026-12-19
status: complete
---

# Phase 01 Plan 07: Reiter Behördenübersicht und Lern-Dashboard Summary

**Drei deutsche Reiter mit aria-current, Behördenübersicht nur mit gespeicherten Briefen (Altbestand nie), Lern-Dashboard mit Einwilligungszahlen, Nutzerkorrekturen und getrennt gezähltem Altbestand, Baseline v0 im abgeschotteten Sandbox-iframe sowie .ics-Download bei Abruf, alles aus `core.Lotse.overview()` und `dashboard()`.**

## Performance

- **Duration:** ca. 20 min
- **Completed:** 2026-12-19
- **Tasks:** 2
- **Files:** 8 (2 neu, 6 geändert)

## Accomplishments

- Aufgabe 1: `core.Lotse.overview`, Navigation in `base.html` (`active`), `overview.html` mit Leerzustand und Tabelle (Datum, Absender, Brieftyp, Frist, Zu tun, Korrigiert), `GET /uebersicht`, `GET /` übergibt `active="upload"`.
- Aufgabe 2: `core.Lotse.dashboard`, `learn.html` (Einwilligungen, Korrekturen, Korrekturquote, Altbestand, Baseline v0), `GET /lernen`, `GET /baseline` mit eigener CSP, `GET /ics/<id>`, Kalender-Link in `_result.html`.
- `app.py` bleibt reine Routenschicht: `test_app_has_no_sql_and_no_domain_imports` grün.
- `viewer.py` unverändert (Plan 01-09 liefert die deutsche Baseline-Seite und die README).

## Task Commits

1. **Aufgabe 1: Navigation mit drei Reitern und Behördenübersicht** - `b1a63fd` (feat)
2. **Aufgabe 2: Lern-Dashboard mit Baseline v0 und Kalender-Download** - `cff28a6` (feat)

## Belege (verification-before-completion)

### Rot vor Grün, Aufgabe 1 (Tests geschrieben, kein Produktionscode)

Befehl: `python -m pytest -q tests/test_web.py -k "tabs or overview"`

```
FAILED tests/test_web.py::test_three_tabs_in_german - AssertionError: assert ...
FAILED tests/test_web.py::test_overview_empty_state - assert (404 == 200)
FAILED tests/test_web.py::test_overview_lists_only_stored_letters - assert ('...
FAILED tests/test_web.py::test_overview_escapes_letter_content - assert '&lt;...
FAILED tests/test_web.py::test_core_overview_without_server - AttributeError: 'Lotse' object has no attribute 'overview'
5 failed, 29 deselected in 3.04s
```

Grund jeweils: Route (404) bzw. Methode fehlt, kein Tippfehler im Test.

### Rot vor Grün, Aufgabe 2

Befehl: `python -m pytest -q tests/test_web.py -k "learn_tab or dashboard or baseline or ics_download"`

```
FAILED tests/test_web.py::test_learn_tab_empty_states - AttributeError: <modu...   (app.BASELINE_PATH fehlt)
FAILED tests/test_web.py::test_learn_tab_counts - AssertionError: Nur senden       (Route /lernen liefert 404)
FAILED tests/test_web.py::test_core_dashboard_without_server - AttributeError...   (Lotse.dashboard fehlt)
FAILED tests/test_web.py::test_baseline_iframe_sandboxed - AttributeError: <m...   (app.BASELINE_PATH fehlt)
FAILED tests/test_web.py::test_ics_download - assert 404 == 200                    (Route /ics fehlt)
5 failed, 34 deselected in 2.77s
```

### Mutationsläufe (Wegwerfkopie aus `git archive HEAD`, Arbeitsbaum und `data/` unberührt)

- `autoescape=False` in `app.ENV`: `test_overview_escapes_letter_content` meldet `FAILED ... 1 failed, 38 deselected in 1.13s`.
- Filter `WHERE origin = 'user'` aus `Lotse.dashboard` entfernt: `test_core_dashboard_without_server` meldet `FAILED ... 1 failed, 1 passed, 37 deselected in 1.43s`.

Kopien danach gelöscht; `git status --short` zeigt nur die drei schon vorher ungetrackten Pfade.

### Frisch ausgeführte `<automated>`-Kommandos (Stand HEAD `cff28a6`, nach dem letzten Code-Commit)

| Kommando | Ausgabe |
|---|---|
| `python -m pytest -q tests/test_web.py -k "tabs or overview"` | `5 passed, 29 deselected in 2.68s` (Ausgabe der Wiederholung nach Aufgabe 2: `5 passed, 34 deselected`) |
| `python -m pytest -q tests/test_web.py -k "learn_tab or dashboard or baseline or ics_download"` | `5 passed, 34 deselected in 2.62s` |
| `python -m pytest -q` | `141 passed in 35.31s` (Ausgangsstand 131, plus 10 neue Tests) |
| `python -m pytest -q tests/test_architecture.py::test_app_has_no_sql_and_no_domain_imports` | `1 passed in 0.04s` |

Akzeptanzkriterien (frisch): `grep -c 'aria-label="Hauptnavigation"' web/templates/base.html` = 1; `grep -c "Noch keine gespeicherten Briefe." web/templates/overview.html` = 1; `grep -c 'sandbox="allow-scripts"' web/templates/learn.html` = 1; `grep -c "def dashboard" core.py` = 1; `grep -c "Altbestand" web/templates/learn.html` = 1.

Nicht ausgeführt: der `<human-check>` (App starten, drei Reiter durchklicken, Baseline nach `python sweep.py` und `python viewer.py`). Er ist für das Phasenende vorgesehen (`human_verify_mode` end-of-phase).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Fehlende Funktion] Gestaltung für Reiter, Tabelle und iframe**
- **Found during:** Aufgabe 1 und 2
- **Issue:** `app.css` hatte keine Regeln für `nav`, `table` und `iframe`; ohne sie wären die Reiter als Fließtext-Links und die Tabellen ungestaltet erschienen (Erfolgskriterium: Team klickt alle Reiter durch). `web/static/app.css` steht nicht in `files_modified` des Plans.
- **Fix:** Regeln nur mit den vorhandenen Farbvariablen ergänzt (Text Dunkel auf Hell, aktiver Reiter mit rotem Balken, kein Rot auf Rosa); `test_design.py` bleibt grün.
- **Files modified:** web/static/app.css
- **Commit:** b1a63fd (nav), cff28a6 nicht betroffen: Tabelle und iframe sind bereits in b1a63fd mit enthalten

**2. [Rule 1 - Testfehler] Schwache Assertion in meinem eigenen Test**
- **Found during:** Aufgabe 1, vor dem Grün-Lauf
- **Issue:** `test_overview_lists_only_stored_letters` enthielt `A and B or C` und eine Spaltenkopf-Prüfung mit `"<th" in html and head in html`, beides zu locker.
- **Fix:** Prüfung auf `2027-01-15` und genau `<th>Datum</th>` usw.
- **Files modified:** tests/test_web.py
- **Commit:** b1a63fd

Sonst: Plan wie geschrieben ausgeführt. Abweichung ohne Regel: `_send` heißt im Code `extra`, nicht `extra_headers` wie in der Schnittstellenbeschreibung des Plans; ich habe den Namen nicht geändert, weil kein anderer Code davon abhängt und der Plan nur das Überschreibverhalten verlangt.

## Known Stubs

Keine. Der Hinweis „Noch keine Auswertung erstellt …“ in `learn.html` ist ein echter Leerzustand (D-06, A10), kein Platzhalter.

## Threat Flags

Keine neue Angriffsfläche über das Bedrohungsmodell des Plans hinaus. T-01-25 (Escaping) durch `test_overview_escapes_letter_content` samt Mutationslauf, T-01-26 (Baseline-Sandbox, CSP ohne doppelten Header) durch `test_baseline_iframe_sandboxed`, T-01-27 (ICS nur für gespeicherte Briefe mit Frist, ID-Prüfung) durch `test_ics_download`, T-01-28 (Altbestand getrennt) durch `test_overview_lists_only_stored_letters`, `test_learn_tab_counts`, `test_core_dashboard_without_server` samt Mutationslauf.

## Self-Check: PASSED

- Dateien vorhanden: `web/templates/overview.html`, `web/templates/learn.html`, `core.py`, `app.py`, `web/templates/base.html`, `web/templates/_result.html`, `web/static/app.css`, `tests/test_web.py`
- Commits `b1a63fd` und `cff28a6` sind in `HEAD` enthalten
- `commits: 2` gemessen aus `git rev-list --count d3f3280..HEAD`
