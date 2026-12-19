---
phase: 01-fundament
plan: 05
subsystem: ui
tags: [jinja2, static-files, public-sans, css, wcag, http-server]

requires:
  - phase: 01-fundament
    provides: "Plan 01-02: app.py mit Handler, render(), SECURITY_HEADERS, Fixture web"
provides:
  - "GET /static/<datei>: sichere Auslieferung aus web/static (resolve + is_relative_to, nur freigegebene Endungen)"
  - "GET /: deutsche Startseite Brief hochladen aus web/templates/upload.html (erweitert base.html)"
  - "web/static/app.css mit den Farben aus D-07, Public Sans lokal, sichtbarem Fokus, einspaltig"
  - "base.html mit den Blöcken title, content und scripts als Grundgerüst für Plan 01-06"
affects: [01-06, 01-08]

actuals:
  tokens: 11000
  tasks: 2
  commits: 2
plan_head_before: 3ee90b975b4d943982322a8ee4f18b2df15f79a9
plan_head_after: 16247ac6e8fd2061f3394bf2b0b537679486b7c4
commits: 2

tech-stack:
  added: [Public Sans 400/700 (woff2, SIL OFL 1.1, statische Dateien, kein Paket)]
  patterns:
    - "Statische Dateien: Pfad dekodieren, Backslash als Trenner, resolve() und is_relative_to(STATIC.resolve()), Typ nur aus STATIC_TYPES"
    - "Gestaltung nur über eigene Dateien, keine Inline-Stile oder -Skripte, keine fremden URLs (CSP default-src 'self')"
    - "Kontrast als Test: WCAG-Formel im Test, Rot nie als Text auf Rosa"

key-files:
  created:
    - web/static/app.css
    - web/static/fonts/PublicSans-Regular.woff2
    - web/static/fonts/PublicSans-Bold.woff2
    - web/static/fonts/OFL.txt
    - web/templates/base.html
    - web/templates/upload.html
    - tests/test_design.py
  modified:
    - app.py

key-decisions:
  - "app.STATIC wird zur Laufzeit gelesen (nicht beim Import gebunden), damit der Test es per monkeypatch umlenken kann"
  - "Rosa ist nur Fläche mit dunkler Schrift (.hinweis, .fehler, .ki-hinweis); Rot als Textfarbe nur auf Hell"
  - "Ein universelles :focus-visible mit outline 3px in Rot; in der Kopfzeile hell, weil Rot auf Dunkel zu wenig Kontrast hätte"

patterns-established:
  - "Seiten erweitern base.html und füllen content; seitenbezogene Skripte kommen in den Block scripts"

requirements-completed: [FUND-05, FUND-06]

duration: 12min
completed: 2026-12-19
status: complete
---

# Phase 01 Plan 05: Startseite und Gestaltung Summary

**Sichere statische Auslieferung (Pfadausbruch liefert 404) plus deutsche Startseite „Brief hochladen“ mit lokal ausgelieferter Public Sans und den Farben der Präsentation, Kontraste per WCAG-Test belegt.**

## Performance

- **Duration:** 12 min
- **Started:** 2026-12-19T09:52:00Z (ungefähr)
- **Completed:** 2026-12-19T10:04:00Z
- **Tasks:** 2
- **Files:** 8 neu oder geändert (plus die drei Schriftdateien)

## Accomplishments

- `GET /static/<datei>` liefert nur Dateien unterhalb von `web/static` mit Endung aus `STATIC_TYPES`; `..`, `%2e%2e`, `..%5c` und Verschachtelungen liefern 404 und nie den Dateiinhalt (T-01-17).
- Public Sans 400 und 700 liegen lokal (`wOF2`-Signatur geprüft, 33 KB je Schnitt) samt Lizenz, Auslieferung als `font/woff2` mit `nosniff` (T-01-18).
- `GET /` rendert `upload.html` über `base.html` (`lang="de"`, Viewport, Stylesheet, Blöcke `content` und `scripts`), mit `aria-live`-Bereich `#ergebnis` für Plan 01-06.
- `app.css`: Variablen `--dunkel`, `--hell`, `--rot`, `--rosa`, `--fokus`, sichtbarer Fokus, Bedienelemente mindestens 44 px, einspaltig mit `max-width: 48rem` und ohne Mindestbreite.

## Task Commits

1. **Aufgabe 1: Statische Dateien sicher ausliefern, Public Sans lokal** - `eacc310` (feat)
2. **Aufgabe 2: Startseite und Gestaltung** - `16247ac` (feat)

**Plan metadata:** folgt als `docs(01-05)`-Commit.

## Rot vor Grün (Superpowers TDD)

**Aufgabe 1, rot** (`python -m pytest -q tests/test_design.py`, vor jeder Umsetzung):

```
FAILED tests/test_design.py::test_fonts_are_woff2 - FileNotFoundError: [Errno ...
FAILED tests/test_design.py::test_font_served_with_type - assert 404 == 200
FAILED tests/test_design.py::test_static_unknown_suffix_is_404 - AttributeError: <module 'app' ...> has no attribute 'STATIC'
3 failed, 5 passed
```

Die fünf grünen Fälle (vier Pfadausbruch-Fälle, fehlende Datei) sind im roten Stand nur trivial grün, weil `do_GET` noch jede Anfrage mit 404 beantwortete. Ihre Aussagekraft entsteht erst, weil die Schrift-Tests im selben Lauf beweisen, dass die Auslieferung nach Umsetzung funktioniert: Der Traversal-Test prüft dann echte Dateien (`app.py`) hinter einer funktionierenden Route.

**Aufgabe 2, rot** (nach Ergänzung der acht Tests, vor Vorlagen und CSS):

```
FAILED test_start_page_is_german - assert 404 == 200
FAILED test_css_served - assert 404 == 200
FAILED test_palette_tokens - FileNotFoundError
FAILED test_contrast_pairs - FileNotFoundError
FAILED test_focus_visible - FileNotFoundError
FAILED test_no_external_urls - FileNotFoundError
FAILED test_base_links_stylesheet - assert '<link rel="stylesheet" href="/static/app.css">' in '{"error": "Nicht gefunden"}'
7 failed, 9 passed
```

`test_no_inline_style_or_script` war im roten Stand grün, weil die einzige vorhandene Vorlage (`_result.html`) sauber ist; er schützt die neuen Vorlagen nach der Umsetzung.

## Prüfung der Schriftsignatur

```
web/static/fonts/PublicSans-Bold.woff2 b'wOF2'
web/static/fonts/PublicSans-Regular.woff2 b'wOF2'
-rw-r--r-- 6709  OFL.txt
-rw-r--r-- 33664 PublicSans-Bold.woff2
-rw-r--r-- 33612 PublicSans-Regular.woff2
```

Quelle: `raw.githubusercontent.com/uswds/public-sans/develop/…` (curl exit 0, keine andere Quelle).

## Verifikation (frisch ausgeführt, 2026-12-19)

| Kommando | Ausgabe |
|---|---|
| `python -m pytest -q tests/test_design.py` | `16 passed in 5.76s` |
| `python -m pytest -q` | `70 passed in 12.76s` (Ausgangslage 54, plus 16 neue) |
| `python -m pytest -q tests/test_design.py::test_start_page_is_german` | `1 passed in 0.76s` |
| `python -c "…d==b'wOF2'…"` auf `PublicSans-Bold.woff2` | `b'wOF2'`, exit 0 |
| `grep -c "is_relative_to" app.py` | `1` |
| `grep -c "SIL Open Font License" web/static/fonts/OFL.txt` | `6` |
| `grep -c '<html lang="de">' web/templates/base.html` | `1` |
| `grep -c "Brief hochladen" web/templates/upload.html` | `2` |
| `grep -ci -- "--rot: #B3131B" web/static/app.css` | `1` |
| `grep -c ":focus-visible" web/static/app.css` | `2` |
| `grep -c 'href="/static/app.css"' web/templates/base.html` | `1` |

Gemessen: `commits: 2` über `git rev-list --count 3ee90b9..HEAD` (`plan_head_before` 3ee90b9, `plan_head_after` 16247ac).

## Files Created/Modified

- `app.py` - `STATIC`, `STATIC_TYPES`, `do_GET` mit Routen `/` und `/static/…`, `Handler._static`
- `web/static/app.css` - Gestaltung, `@font-face`, Farbvariablen, Fokus
- `web/static/fonts/PublicSans-Regular.woff2`, `PublicSans-Bold.woff2`, `OFL.txt` - Schrift und Lizenz
- `web/templates/base.html`, `web/templates/upload.html` - Grundgerüst und Startseite
- `tests/test_design.py` - 16 Testfälle inklusive WCAG-Funktion `contrast`

## Decisions Made

Siehe `key-decisions` im Kopf. Zusätzlich: Die Seitentitel- und Markentexte der Kopfzeile sind Klassen (`.marke`, `.untertitel`) statt Überschriften, damit `<h1>` pro Seite eindeutig bleibt.

## Deviations from Plan

None - Plan wie geschrieben ausgeführt.

## Auth Gates

Keine.

## Issues Encountered

Keine. Kein Fix-Versuch nötig.

## Known Stubs

Keine. `#ergebnis` ist bewusst leer; Formular und Skript liefert Plan 01-06 (im Plan so vorgesehen).

## Threat Flags

Keine neue Angriffsfläche über den Plan hinaus. Die Mitigationen T-01-17, T-01-18 und T-01-19 sind umgesetzt und durch Tests belegt (`test_static_traversal_is_blocked`, `test_fonts_are_woff2`, `test_no_external_urls`).

## Offene Abnahme (am Phasenende)

`<human-check>` aus dem Plan: `python app.py --offline` starten, http://127.0.0.1:8000 öffnen, Aussehen neben dem Präsentationsentwurf vergleichen (Schrift, Farben), mit Tab durchgehen (Fokus immer sichtbar), Fenster auf Handybreite verkleinern. Nicht automatisch prüfbar, deshalb nicht Teil dieser Ausführung.

## Next Phase Readiness

Plan 01-06 kann `base.html` erweitern, `app.js` über den Block `scripts` einbinden und die Klassen `.hinweis`, `.fehler`, `.ki-hinweis`, `.knopf` verwenden. `_result.html` wurde nicht verändert.

## Self-Check: PASSED

- FOUND: web/static/app.css, web/static/fonts/PublicSans-Regular.woff2, web/static/fonts/PublicSans-Bold.woff2, web/static/fonts/OFL.txt, web/templates/base.html, web/templates/upload.html, tests/test_design.py
- FOUND commits: eacc310, 16247ac
